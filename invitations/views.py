import uuid
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.core.mail import send_mail
from django.contrib.auth.decorators import login_required
from .models import Meeting, Participant

# Phase 5: Item 27 - Send Email Invite
@login_required
def send_meeting_invite(request, meeting_id):
    if request.method == "POST":
        meeting = get_object_or_404(Meeting, meeting_id=meeting_id, host=request.user)
        recipient_email = request.POST.get('email')
        
        if not recipient_email:
            return JsonResponse({"status": "error", "message": "Email address required"}, status=400)

        guest_link = request.build_absolute_uri(f"/calls/call/room/{meeting.meeting_id}/guest/")
        

        send_mail(
            subject=f"Invitation: Join {request.user.username}'s Video Call",
            message=f"You have been invited to join a video call.\n\nClick the link below to join:\n{guest_link}",
            from_email=None,
            recipient_list=[recipient_email],
            fail_silently=False,
        )
        return JsonResponse({"status": "success", "message": "Invitation sent successfully!"})
    
    return JsonResponse({"status": "error", "message": "Invalid request method"}, status=405)


# Phase 5: Items 28 & 29 - Guest Opens Link & Enters Name
def guest_join_landing(request, meeting_id):
    meeting = get_object_or_404(Meeting, meeting_id=meeting_id, is_active=True)

    if not request.session.session_key:
        request.session.create()
    session_key = request.session.session_key

    # Pre-fill name if user is logged in
    default_name = request.user.username if request.user.is_authenticated else ""

    if request.method == "POST":
        display_name = request.POST.get("display_name", "").strip() or "Guest"
        
        initial_status = 'APPROVED' if not meeting.enable_waiting_room or request.user == meeting.host else 'WAITING'

        participant, created = Participant.objects.update_or_create(
            meeting=meeting,
            session_id=session_key,
            defaults={
                'display_name': display_name,
                'user': request.user if request.user.is_authenticated else None,
                'is_host': (request.user == meeting.host) if request.user.is_authenticated else False,
                'status': initial_status
            }
        )
        return redirect('pre_call_check', meeting_id=meeting.meeting_id)

    return render(request, 'calls/guest_join.html', {
        'meeting': meeting,
        'default_name': default_name
    })


# Phase 5: Item 30 - Host Approves or Rejects Guest
@login_required
def approve_participant(request, participant_id):
    participant = get_object_or_404(Participant, id=participant_id, meeting__host=request.user)
    action = request.POST.get('action')  # 'approve' or 'reject'

    if action == 'approve':
        participant.status = 'APPROVED'
    elif action == 'reject':
        participant.status = 'REJECTED'
    
    participant.save()
    return JsonResponse({"status": "success", "new_status": participant.status})


# Guest polling endpoint to see if host approved them
def check_participant_status(request, participant_id):
    participant = get_object_or_404(Participant, id=participant_id)
    return JsonResponse({"status": participant.status})


# Phase 6: Items 31 - 37 - Pre-Call Checks View
from accounts.models import Avatar  # Ensure Avatar model is imported

def pre_call_check(request, meeting_id):
    meeting = get_object_or_404(Meeting, meeting_id=meeting_id, is_active=True)

    # 31 & 32. Host Subscription and Minutes Validation
    is_host = request.user.is_authenticated and request.user == meeting.host
    
    if is_host:
        remaining_minutes = getattr(request.user, 'remaining_minutes', 0)
        if remaining_minutes <= 0:
            return render(request, 'calls/error.html', {
                'message': "You do not have enough call minutes left to host this meeting."
            })

    # Participant verification
    session_key = request.session.session_key
    participant = None
    if session_key:
        participant = Participant.objects.filter(meeting=meeting, session_id=session_key).first()

    if not participant:
        return redirect('guest_join_landing', meeting_id=meeting.meeting_id)

    # Fetch avatars ONLY if the user is the host
    host_avatars = []
    if is_host:
        host_avatars = Avatar.objects.filter(user=request.user, status='ready')

    context = {
        'meeting': meeting,
        'participant': participant,
        'is_host': is_host,
        'avatars': host_avatars,  # Available to host for Phase 6 avatar initialization
    }
    return render(request, 'calls/pre_call.html', context)
    meeting = get_object_or_404(Meeting, meeting_id=meeting_id, is_active=True)

    # 31 & 32. Host Subscription and Minutes Validation
    if request.user.is_authenticated and request.user == meeting.host:
        remaining_minutes = getattr(request.user, 'remaining_minutes', 0)
        if remaining_minutes <= 0:
            return render(request, 'calls/error.html', {
                'message': "You do not have enough call minutes left to host this meeting."
            })

    # Participant verification
    session_key = request.session.session_key
    participant = None
    if session_key:
        participant = Participant.objects.filter(meeting=meeting, session_id=session_key).first()

    if not participant:
        return redirect('guest_join_landing', meeting_id=meeting.meeting_id)

    context = {
        'meeting': meeting,
        'participant': participant,
        'is_host': request.user == meeting.host if request.user.is_authenticated else False
    }
    return render(request, 'calls/pre_call.html', context)