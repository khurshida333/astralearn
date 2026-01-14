from django.apps import AppConfig


class InsightsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.insights'
    verbose_name = 'Insights Generation'
    
    def ready(self):
        """Register signals when app is ready"""
        import apps.insights.signals  # noqa