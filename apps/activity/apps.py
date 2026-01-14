"""
Activity App Configuration
"""
from django.apps import AppConfig


class ActivityConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.activity'
    verbose_name = 'User Activity Tracking'
    
    def ready(self):
        """
        Import signal handlers and register scheduled tasks
        """
        # Import signals if you create any
        # import apps.activity.signals
        pass
