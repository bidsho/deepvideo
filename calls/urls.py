# calls/urls.py
from django.urls import path
from . import views

urlpatterns = [
    # Support both 'call_dashboard' and 'dashboard' names
    path('dashboard/', views.dashboard_view, name='call_dashboard'),
   
    
    # Meeting Creation Endpoints
    path('create/', views.create_meeting_view, name='create_meeting'),
    path('call/start/', views.create_meeting_view),
    
    # Joining & Details Endpoints
    path('call/join-id/', views.join_meeting_redirect_view, name='join_meeting_id'),
    path('call/join/<str:meeting_id>/', views.guest_join_landing, name='guest_join_landing'),
    path('call/room/<str:meeting_id>/', views.meeting_detail_view, name='meeting_detail'),
    path('room/<str:meeting_id>/live/', views.live_call_room, name='live_call_room'),
    path('call/pre-call/<str:meeting_id>/', views.pre_call_check, name='pre_call_check'), # <-- Add this route
    
    # Invite API
    path('invite/<str:meeting_id>/', views.send_meeting_invite, name='send_meeting_invite'),
]