
# ==================== apps.py ====================
"""
Analytics App Configuration
"""
from django.apps import AppConfig


class AnalyticsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.analytics'
    verbose_name = 'Analytics & Insights'
    
    def ready(self):
        """
        Import signals and register tasks when app is ready
        """
        # Import any signals here if needed
        # import apps.analytics.signals
        pass