from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from .models import User, UserSession, AuditLog


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Custom User Admin"""
    
    # List display
    list_display = [
        'email', 
        'role', 
        'is_email_verified_display',
        'two_factor_enabled',
        'is_active', 
        'date_joined'
    ]
    
    list_filter = [
        'role', 
        'is_email_verified', 
        'is_active', 
        'two_factor_enabled',
        'date_joined'
    ]
    
    search_fields = ['email', 'first_name', 'last_name']
    
    ordering = ['-date_joined']
    
    # Fieldsets for detail view
    fieldsets = (
        ('Basic Information', {
            'fields': ('email', 'password')
        }),
        ('Personal Info', {
            'fields': ('first_name', 'last_name')
        }),
        ('Role & Permissions', {
            'fields': ('role', 'is_staff', 'is_superuser', 'is_active', 'groups', 'user_permissions')
        }),
        ('Email Verification', {
            'fields': ('is_email_verified', 'email_verification_token', 'email_verification_sent_at'),
            'classes': ('collapse',)
        }),
        ('Password Reset', {
            'fields': ('password_reset_token', 'password_reset_sent_at'),
            'classes': ('collapse',)
        }),
        ('Two-Factor Authentication', {
            'fields': ('two_factor_enabled', 'two_factor_secret'),
            'classes': ('collapse',)
        }),
        ('Important Dates', {
            'fields': ('last_login', 'date_joined')
        }),
        ('Deletion', {
            'fields': ('is_deleted',),
            'classes': ('collapse',)
        }),
    )
    
    # Fieldsets for add user
    add_fieldsets = (
        ('Create New User', {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2', 'role', 'is_staff', 'is_active'),
        }),
    )
    
    # Custom display methods
    @admin.display(description='Email Status')
    def is_email_verified_display(self, obj):
        if obj.is_email_verified:
            return format_html('<span style="color: green;">{}</span>', '✓ Verified')
        return format_html('<span style="color: red;">{}</span>', '✗ Not Verified')
    
    # Read-only fields
    readonly_fields = ['last_login', 'date_joined']


@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    """User Session Admin"""
    
    list_display = [
        'user', 
        'device_info', 
        'ip_address', 
        'is_active',
        'created_at',
        'last_activity'
    ]
    
    list_filter = ['is_active', 'created_at']
    
    search_fields = ['user__email', 'ip_address', 'device_info', 'session_token']
    
    readonly_fields = ['created_at', 'last_activity']
    
    date_hierarchy = 'created_at'
    
    ordering = ['-last_activity']
    
    # Prevent adding sessions manually
    def has_add_permission(self, request):
        return False


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """Audit Log Admin"""
    
    list_display = [
        'user',
        'action',
        'ip_address',
        'timestamp'
    ]
    
    list_filter = ['action', 'timestamp']
    
    search_fields = ['user__email', 'action', 'ip_address']
    
    readonly_fields = ['user', 'action', 'ip_address', 'timestamp', 'details']
    
    date_hierarchy = 'timestamp'
    
    ordering = ['-timestamp']
    
    # Make all fields read-only (audit logs shouldn't be edited)
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        # Only superusers can delete audit logs
        return request.user.is_superuser