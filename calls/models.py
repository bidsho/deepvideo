# calls/models.py
import uuid
import random
from django.db import models
from django.conf import settings
from django.utils import timezone

class Meeting(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    host = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='hosted_meetings')
    title = models.CharField(max_length=150, default="Video Call Room")
    meeting_id = models.CharField(max_length=50, unique=True, editable=False)
    max_duration_minutes = models.PositiveIntegerField(default=40)
    max_participants = models.PositiveIntegerField(default=4)
    enable_waiting_room = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        if not self.meeting_id:
            p1 = "".join(random.choices("abcdefghijklmnopqrstuvwxyz", k=3))
            p2 = "".join(random.choices("abcdefghijklmnopqrstuvwxyz", k=4))
            p3 = "".join(random.choices("abcdefghijklmnopqrstuvwxyz", k=3))
            self.meeting_id = f"{p1}-{p2}-{p3}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.meeting_id})"


class CallSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    meeting = models.ForeignKey(Meeting, on_delete=models.CASCADE, related_name='sessions')
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    total_minutes_used = models.PositiveIntegerField(default=0)

    def end_session(self):
        self.ended_at = timezone.now()
        duration = self.ended_at - self.started_at
        self.total_minutes_used = int(duration.total_seconds() / 60) or 1
        self.save()

    def __str__(self):
        return f"Session for {self.meeting.meeting_id} at {self.started_at}"


class Participant(models.Model):
    ROLE_CHOICES = [
        ('host', 'Host'),
        ('guest', 'Guest'),
    ]
    STATUS_CHOICES = [
        ('waiting', 'In Waiting Room'),
        ('approved', 'Approved / In Call'),
        ('rejected', 'Rejected'),
        ('disconnected', 'Disconnected'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(CallSession, on_delete=models.CASCADE, related_name='participants')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    guest_display_name = models.CharField(max_length=100, blank=True, help_text="Used if not logged in")
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='guest')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='approved')
    avatar_used = models.ForeignKey('accounts.Avatar', on_delete=models.SET_NULL, null=True, blank=True)
    joined_at = models.DateTimeField(auto_now_add=True)
    left_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        name = self.user.username if self.user else self.guest_display_name
        return f"{name} ({self.role}) in {self.session.meeting.meeting_id}"