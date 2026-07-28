from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Profile, Avatar, PasswordResetCode

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """
    Extends Django's default UserAdmin to support custom fields (remaining_minutes,
    phone_number, profile_pic) and your UUID primary key strategy.
    """
    model = User
    
    # Define fields to display in the main admin table list view
    list_display = ('username', 'email', 'phone_number', 'remaining_minutes', 'is_staff', 'is_active')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'groups')
    search_fields = ('username', 'email', 'phone_number')
    ordering = ('username',)
    
    # Organize layout inside individual user forms
    fieldsets = UserAdmin.fieldsets + (
        ('Custom App Fields', {
            'fields': ('phone_number', 'profile_pic', 'remaining_minutes'),
            'description': 'Core custom fields tied to the application billing and identity configuration.'
        }),
    )
    
    # Fields required when adding a new user through the admin interface
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Custom App Fields', {
            'fields': ('phone_number', 'profile_pic', 'remaining_minutes'),
        }),
    )


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'location', 'created_at', 'updated_at')
    search_fields = ('user__username', 'user__email', 'location')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Avatar)
class AvatarAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('name', 'user__username', 'user__email')
    readonly_fields = ('created_at',)
    
    # Action methods to bulk update avatar processing states directly from the table overview
    actions = ['mark_as_ready', 'mark_as_failed']

    @admin.action(description="Mark selected avatars as Ready")
    def mark_as_ready(self, request, queryset):
        queryset.update(status='ready')

    @admin.action(description="Mark selected avatars as Failed")
    def mark_as_failed(self, request, queryset):
        queryset.update(status='failed')


@admin.register(PasswordResetCode)
class PasswordResetCodeAdmin(admin.ModelAdmin):
    list_display = ('user', 'code', 'is_used', 'created_at', 'is_expired_status')
    list_filter = ('is_used', 'created_at')
    search_fields = ('user__username', 'user__email', 'code')
    readonly_fields = ('created_at',)

    # Calculate token expiration status on the fly inside your row entries
    @admin.display(boolean=True, description="Expired?")
    def is_expired_status(self, obj):
        return obj.is_expired()