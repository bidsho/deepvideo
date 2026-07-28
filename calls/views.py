import uuid
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.core.mail import send_mail
from django.conf import settings

from .models import Meeting, CallSession, Participant
from .forms import CreateMeetingForm
from accounts.models import Avatar


@login_required
def send_meeting_invite(request, meeting_id):
    if request.method == "POST":
        meeting = get_object_or_404(Meeting, meeting_id=meeting_id, host=request.user)
        recipient_email = request.POST.get('email')
        
        if not recipient_email:
            return JsonResponse({"status": "error", "message": "Email address required"}, status=400)

        guest_link = request.build_absolute_uri(f"/calls/call/join/{meeting.meeting_id}/")

        send_mail(
            subject=f"Invitation: Join {request.user.username}'s Video Call",
            message=f"You have been invited to join a video call.\n\nClick the link below to join:\n{guest_link}",
            from_email=None,
            recipient_list=[recipient_email],
            fail_silently=False,
        )
        return JsonResponse({"status": "success", "message": "Invitation sent successfully!"})
    
    return JsonResponse({"status": "error", "message": "Invalid request method"}, status=405)


@login_required
def dashboard_view(request):
    hosted_meetings = Meeting.objects.filter(host=request.user).order_by('-created_at')[:5]
    recent_sessions = CallSession.objects.filter(
        participants__user=request.user
    ).distinct().order_by('-started_at')[:5]

    context = {
        'hosted_meetings': hosted_meetings,
        'recent_sessions': recent_sessions,
    }
    return render(request, 'video_call/dashboard.html', context)


@login_required
def create_meeting_view(request):
    if request.method == 'POST':
        form = CreateMeetingForm(request.POST)
        if form.is_valid():
            meeting = form.save(commit=False)
            meeting.host = request.user
            meeting.save()

            session = CallSession.objects.create(meeting=meeting)

            Participant.objects.create(
                session=session,
                user=request.user,
                role='host',
                status='approved'
            )

            messages.success(request, "Meeting created successfully!")
            return redirect('meeting_detail', meeting_id=meeting.meeting_id)
    else:
        form = CreateMeetingForm()

    return render(request, 'video_call/create_meeting.html', {'form': form})


@login_required
def meeting_detail_view(request, meeting_id):
    meeting = get_object_or_404(Meeting, meeting_id=meeting_id)
    meeting_link = request.build_absolute_uri(f"/calls/call/join/{meeting.meeting_id}/")

    context = {
        'meeting': meeting,
        'meeting_link': meeting_link,
    }
    return render(request, 'video_call/meeting_detail.html', context)


@login_required
def join_meeting_redirect_view(request):
    if request.method == 'POST':
        meeting_id = request.POST.get('meeting_id', '').strip()
        if Meeting.objects.filter(meeting_id=meeting_id, is_active=True).exists():
            return redirect('guest_join_landing', meeting_id=meeting_id)
        else:
            messages.error(request, "Invalid or inactive Meeting ID.")
            return redirect('main_dashboard')
    return redirect('main_dashboard')


def guest_join_landing(request, meeting_id):
    meeting = get_object_or_404(Meeting, meeting_id=meeting_id, is_active=True)
    
    if request.method == 'POST':
        display_name = request.POST.get('display_name', '').strip()
        if not display_name and request.user.is_authenticated:
            display_name = request.user.username

        session = CallSession.objects.filter(meeting=meeting, ended_at__isnull=True).first()
        if not session:
            session = CallSession.objects.create(meeting=meeting)

        role = 'host' if (request.user.is_authenticated and request.user == meeting.host) else 'guest'
        
        waiting_room = getattr(meeting, 'waiting_room_enabled', getattr(meeting, 'is_waiting_room_enabled', False))
        status = 'approved' if not waiting_room or role == 'host' else 'waiting'

        participant, _ = Participant.objects.get_or_create(
            session=session,
            guest_display_name=display_name,
            defaults={
                'user': request.user if request.user.is_authenticated else None,
                'role': role,
                'status': status
            }
        )

        request.session['participant_id'] = str(participant.id)
        return redirect('pre_call_check', meeting_id=meeting.meeting_id)

    return render(request, 'calls/guest_join.html', {'meeting': meeting})


def pre_call_check(request, meeting_id):
    meeting = get_object_or_404(Meeting, meeting_id=meeting_id, is_active=True)
    is_host = request.user.is_authenticated and request.user == meeting.host

    if is_host:
        remaining_minutes = getattr(request.user, 'remaining_minutes', 0)
        if remaining_minutes <= 0:
            return render(request, 'calls/error.html', {
                'message': "You do not have enough call minutes left to host this meeting."
            })

    call_session = CallSession.objects.filter(meeting=meeting, ended_at__isnull=True).first()
    participant_id = request.session.get('participant_id')
    participant = Participant.objects.filter(id=participant_id, session=call_session).first() if (call_session and participant_id) else None

    if not participant and is_host and call_session:
        participant, _ = Participant.objects.get_or_create(
            session=call_session,
            user=request.user,
            defaults={'role': 'host', 'status': 'approved', 'guest_display_name': request.user.username}
        )
        request.session['participant_id'] = str(participant.id)

    if not participant:
        return redirect('guest_join_landing', meeting_id=meeting.meeting_id)

    host_avatars = []
    if is_host:
        host_avatars = Avatar.objects.filter(user=request.user, status='ready')

    context = {
        'meeting': meeting,
        'participant': participant,
        'is_host': is_host,
        'avatars': host_avatars,
    }
    return render(request, 'calls/pre_call.html', context)


def live_call_room(request, meeting_id):
    meeting = get_object_or_404(Meeting, meeting_id=meeting_id, is_active=True)
    
    call_session = CallSession.objects.filter(meeting=meeting, ended_at__isnull=True).first()
    if not call_session:
        return redirect('guest_join_landing', meeting_id=meeting.meeting_id)

    participant_id = request.session.get('participant_id')
    participant = Participant.objects.filter(id=participant_id, session=call_session).first() if participant_id else None

    if not participant and request.user.is_authenticated and request.user == meeting.host:
        participant, _ = Participant.objects.get_or_create(
            session=call_session,
            user=request.user,
            defaults={'role': 'host', 'status': 'approved', 'guest_display_name': request.user.username}
        )

    if not participant or participant.status != 'approved':
        return redirect('guest_join_landing', meeting_id=meeting.meeting_id)

    selected_avatar = None
    if participant.role == 'host':
        avatar_id = request.GET.get('selected_avatar_id')
        if avatar_id:
            selected_avatar = Avatar.objects.filter(id=avatar_id, user=request.user).first()

    # --- RunPod WebSocket Proxy Configuration ---
    # Updated to point to new Pod ID 'zsfl1hkl8rpdq3' and route '/ws/swap'
    pod_id = getattr(settings, 'RUNPOD_POD_ID', 'zsfl1hkl8rpdq3')
    internal_port = getattr(settings, 'RUNPOD_INTERNAL_PORT', '8000')

    # Construct standard RunPod Proxy URL format for direct WebSocket streaming
    # Format: wss://<POD_ID>-<PORT>.proxy.runpod.net/ws/swap
    default_gpu_url = f"wss://{pod_id}-{internal_port}.proxy.runpod.net/ws/swap"
    
    gpu_ws_url = getattr(settings, 'RUNPOD_GPU_WORKER_URL', default_gpu_url)

    return render(request, 'calls/room_live.html', {
        'meeting': meeting,
        'participant': participant,
        'is_host': participant.role == 'host',
        'selected_avatar': selected_avatar,
        'gpu_ws_url': gpu_ws_url,
    })