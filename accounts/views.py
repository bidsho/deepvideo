import uuid
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import timezone
from django.http import HttpResponseForbidden

from django.db.models import Sum  # CRITICAL: Required for calculation

# Local application imports (Accounts)
from .models import User, PasswordResetCode
from .password_forms import ForgotPasswordForm, ResetPasswordForm

# External application imports (Hotel / Rooms)
# ⚠️ If your app folder is named 'rooms' instead of 'hotel', update this line:
# from hotel.models import RoomType, Room

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required




def index(request):
    return render(request, "pages/index.html")


from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib import messages

def login_view(request):
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        
        user = authenticate(request, username=u, password=p)
        
        if user is not None:
            login(request, user)
            messages.success(request, f"Welcome back, {user.username}!")
            
            # Check if there is a 'next' parameter in POST or GET
            next_url = request.POST.get('next') or request.GET.get('next')
            
            # If next_url is invalid, empty, or literally 'dashboard', force 'main_dashboard'
            if next_url and next_url != 'dashboard' and next_url != '/dashboard/':
                return redirect(next_url)
            
            return redirect('main_dashboard')
        else:
            messages.error(request, "Invalid username or password.")
            
    return render(request, 'accounts/login.html')

def signup_view(request):
    if request.method == 'POST':
        u = request.POST.get('username')
        e = request.POST.get('email')
        p = request.POST.get('password')
        
        if User.objects.filter(username=u).exists():
            messages.error(request, "Username already taken.")
            return render(request, 'accounts/signup.html')
        
        if User.objects.filter(email=e).exists():
            messages.error(request, "Email already registered.")
            return render(request, 'accounts/signup.html')
        
        user = User.objects.create_user(username=u, email=e, password=p)
        login(request, user)
        messages.success(request, f"Account created for {user.username}!")
        return redirect('main_dashboard')
    
    return render(request, 'accounts/signup.html')


def logout_user(request):
    logout(request)
    messages.info(request, "You have been logged out. See you soon!")
    return redirect('index')


from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from calls.models import Meeting, CallSession
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import AvatarUploadForm
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from .models import Avatar
from .forms import AvatarUploadForm
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import UserSettingsForm, ProfileSettingsForm
from .models import Profile

@login_required
def profile_settings(request):
    # Ensure a Profile model instance exists for the user
    profile, created = Profile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        user_form = UserSettingsForm(request.POST, request.FILES, instance=request.user)
        profile_form = ProfileSettingsForm(request.POST, instance=profile)
        
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Your profile settings have been updated successfully!")
            return redirect('profile_settings')
    else:
        user_form = UserSettingsForm(instance=request.user)
        profile_form = ProfileSettingsForm(instance=profile)
        
    return render(request, 'accounts/profile_settings.html', {
        'user_form': user_form,
        'profile_form': profile_form
    })

@login_required
def edit_avatar(request, avatar_id):
    avatar = get_object_or_404(Avatar, id=avatar_id, user=request.user)
    
    if request.method == 'POST':
        # passing instance updates the existing row instead of creating a new one
        form = AvatarUploadForm(request.POST, request.FILES, instance=avatar)
        if form.is_valid():
            form.save()
            messages.success(request, f"Avatar '{avatar.name}' updated successfully.")
        else:
            messages.error(request, "Failed to update avatar. Please check your input.")
            
    return redirect('manage_avatars')


@login_required
@require_POST
def delete_avatar(request, avatar_id):
    avatar = get_object_or_404(Avatar, id=avatar_id, user=request.user)
    avatar_name = avatar.name
    avatar.delete()
    
    messages.success(request, f"Avatar '{avatar_name}' has been deleted.")
    return redirect('manage_avatars')
@login_required
def manage_avatars(request):
    # Fetch all avatars belonging to the logged-in user
    avatars = request.user.avatars.all().order_by('-created_at')
    
    if request.method == 'POST':
        form = AvatarUploadForm(request.POST, request.FILES)
        if form.is_valid():
            avatar = form.save(commit=False)
            avatar.user = request.user
            # Optional: Keep as 'preparing' if handling background processing later
            avatar.status = 'ready' 
            avatar.save()
            
            messages.success(request, "Avatar image uploaded successfully!")
            return redirect('manage_avatars')
    else:
        form = AvatarUploadForm()
        
    return render(request, 'accounts/avatars.html', {
        'avatars': avatars, 
        'form': form
    })

@login_required
def dashboard(request):
    # Fetch real user meetings from the database
    meetings = Meeting.objects.filter(host=request.user).order_code_or_id() if hasattr(Meeting.objects, 'order_code_or_id') else Meeting.objects.filter(host=request.user).order_by('-created_at')
    
    # Simple analytics counters
    total_meetings = meetings.count()
    active_avatars = request.user.avatars.count() if hasattr(request.user, 'avatars') else 0
    
    context = {
        'meetings': meetings[:5], # Send the 5 most recent meetings
        'total_meetings': total_meetings,
        'active_avatars': active_avatars,
    }
    return render(request, 'dashboard/dashboard.html', context)

def forgot_password_view(request):
    if request.method == "POST":
        form = ForgotPasswordForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"].lower().strip()

            try:
                user = User.objects.get(email=email)
            except User.DoesNotExist:
                messages.error(request, "No account found with that email.")
                return render(request, "accounts/forgot_password.html", {"form": form})

            # Create new code
            code = PasswordResetCode.generate_code()
            PasswordResetCode.objects.create(user=user, code=code)

            expiry_minutes = 10

            # Plain text fallback
            text_message = (
                f"Your password reset code is: {code}\n"
                f"This code expires in {expiry_minutes} minutes."
            )

            # HTML email
            html_message = render_to_string("emails/password_reset_code.html", {
                "name": user.first_name or user.username,
                "code": code,
                "minutes": expiry_minutes,
                "year": timezone.now().year,
                "reset_url": None,
            })

            msg = EmailMultiAlternatives(
                subject="Password Reset Code",
                body=text_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[email],
            )
            msg.attach_alternative(html_message, "text/html")
            msg.send()

            messages.success(request, "We sent a reset code to your email.")
            return redirect("reset_password")

    else:
        form = ForgotPasswordForm()

    return render(request, "accounts/forgot_password.html", {"form": form})


def reset_password_view(request):
    if request.method == "POST":
        form = ResetPasswordForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"].lower().strip()
            code = form.cleaned_data["code"].strip()
            new_password = form.cleaned_data["new_password1"]

            try:
                user = User.objects.get(email=email)
            except User.DoesNotExist:
                messages.error(request, "Invalid email or code.")
                return render(request, "accounts/reset_password.html", {"form": form})

            reset_obj = PasswordResetCode.objects.filter(
                user=user, code=code, is_used=False
            ).order_by("-created_at").first()

            if not reset_obj:
                messages.error(request, "Invalid code.")
                return render(request, "accounts/reset_password.html", {"form": form})

            if reset_obj.is_expired():
                messages.error(request, "Code expired. Please request a new one.")
                return redirect("forgot_password")

            # Set password securely
            user.set_password(new_password)
            user.save()

            # Mark code used
            reset_obj.is_used = True
            reset_obj.save()

            messages.success(request, "Password updated successfully. Please login.")
            return redirect("login")

    else:
        form = ResetPasswordForm()

    return render(request, "accounts/reset_password.html", {"form": form})