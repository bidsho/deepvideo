from django.urls import path
from . import views

urlpatterns = [
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_user, name='logout'),
    path("forgot-password/", views.forgot_password_view, name="forgot_password"),
    path("reset-password/", views.reset_password_view, name="reset_password"),

    # Avatars & Dashboard
    path('avatars/', views.manage_avatars, name='manage_avatars'),
    path('avatars/<uuid:avatar_id>/edit/', views.edit_avatar, name='edit_avatar'),
    path('avatars/<uuid:avatar_id>/delete/', views.delete_avatar, name='delete_avatar'),
    path('dashboard/', views.dashboard, name='main_dashboard'),  # Named main_dashboard
    path('settings/', views.profile_settings, name='profile_settings'),
]