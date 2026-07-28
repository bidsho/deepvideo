from django.urls import path
from . import views

urlpatterns = [
    # Phase 5: Invitations & Guest Flow
    path('call/room/<str:meeting_id>/invite/', views.send_meeting_invite, name='send_meeting_invite'),
    path('call/room/<str:meeting_id>/guest/', views.guest_join_landing, name='guest_join_landing'),
    path('call/participant/<uuid:participant_id>/approve/', views.approve_participant, name='approve_participant'),
    path('call/participant/<uuid:participant_id>/status/', views.check_participant_status, name='check_participant_status'),

    # Phase 6: Pre-Call Verification
    path('call/room/<str:meeting_id>/precall/', views.pre_call_check, name='pre_call_check'),
]