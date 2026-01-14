"""
Celery configuration for Astralearn
"""
import os
from celery import Celery
from celery.schedules import crontab
from django.conf import settings

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# Create Celery app
app = Celery('astralearn')

# Configure Celery using Django settings
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks from all installed apps
app.autodiscover_tasks(lambda: settings.INSTALLED_APPS)


# Task routing configuration
app.conf.task_routes = {
    # Analytics tasks - high priority queue
    'apps.analytics.tasks.*': {'queue': 'analytics'},
    'apps.insights.tasks.*': {'queue': 'analytics'},
    
    # Email tasks - medium priority queue
    'apps.accounts.tasks.*': {'queue': 'emails'},
    
    # Content processing tasks - medium priority queue
    'apps.courses.tasks.*': {'queue': 'content'},
    
    # Default queue for other tasks
    '*': {'queue': 'default'},
}

# Task queues configuration
app.conf.task_queues = {
    'default': {
        'exchange': 'astralearn',
        'exchange_type': 'direct',
        'routing_key': 'default',
    },
    'analytics': {
        'exchange': 'astralearn',
        'exchange_type': 'direct',
        'routing_key': 'analytics',
    },
    'emails': {
        'exchange': 'astralearn',
        'exchange_type': 'direct',
        'routing_key': 'emails',
    },
    'content': {
        'exchange': 'astralearn',
        'exchange_type': 'direct',
        'routing_key': 'content',
    },
}

# Task execution limits
app.conf.worker_prefetch_multiplier = 4  # Process 4 tasks at a time per worker
app.conf.worker_max_tasks_per_child = 1000  # Restart worker after 1000 tasks
app.conf.worker_max_memory_per_child = 200000  # 200MB memory limit

# Task time limits
app.conf.task_time_limit = 300  # 5 minutes max per task
app.conf.task_soft_time_limit = 240  # 4 minutes soft limit

# Task retry configuration
app.conf.task_default_retry_delay = 60  # 1 minute
app.conf.task_max_retries = 3

# Result backend configuration
app.conf.result_backend = settings.CELERY_RESULT_BACKEND
app.conf.result_expires = 3600  # Results expire after 1 hour
app.conf.result_serializer = 'json'
app.conf.accept_content = ['json']

# Beat scheduler configuration
app.conf.beat_schedule = {
    # Daily analytics aggregation (2 AM)
    'aggregate-daily-analytics': {
        'task': 'apps.analytics.tasks.aggregate_daily_analytics',
        'schedule': crontab(hour=2, minute=0),
        'options': {'queue': 'analytics'},
    },
    
    # Daily insight generation (3 AM)
    'generate-daily-insights': {
        'task': 'apps.insights.tasks.generate_daily_insights',
        'schedule': crontab(hour=3, minute=0),
        'options': {'queue': 'analytics'},
    },
    
    # Cleanup old insights (4 AM)
    'cleanup-old-insights': {
        'task': 'apps.insights.tasks.cleanup_old_insights',
        'schedule': crontab(hour=4, minute=0),
        'options': {'queue': 'analytics'},
    },
    
    # Update course statistics (Every 6 hours)
    'update-course-statistics': {
        'task': 'apps.courses.tasks.update_course_statistics',
        'schedule': crontab(hour='*/6', minute=0),
        'options': {'queue': 'analytics'},
    },
    
    # Send engagement reports to instructors (Monday 9 AM)
    'send-instructor-reports': {
        'task': 'apps.insights.tasks.send_instructor_reports',
        'schedule': crontab(day_of_week=1, hour=9, minute=0),
        'options': {'queue': 'emails'},
    },
    
    # Send weekly learning digests to students (Sunday 6 PM)
    'send-weekly-digests': {
        'task': 'apps.accounts.tasks.send_weekly_learning_digests',
        'schedule': crontab(day_of_week=0, hour=18, minute=0),
        'options': {'queue': 'emails'},
    },
    
    # Process pending email notifications (Every 5 minutes)
    'process-email-notifications': {
        'task': 'apps.accounts.tasks.process_email_notifications',
        'schedule': crontab(minute='*/5'),
        'options': {'queue': 'emails'},
    },
    
    # Health check (Every 10 minutes)
    'celery-health-check': {
        'task': 'celery_app.tasks.health_check',
        'schedule': crontab(minute='*/10'),
        'options': {'queue': 'default'},
    },
    
    # Cleanup expired sessions and tokens (Daily at 1 AM)
    'cleanup-expired-sessions': {
        'task': 'apps.accounts.tasks.cleanup_expired_sessions',
        'schedule': crontab(hour=1, minute=0),
        'options': {'queue': 'default'},
    },
    
    # Generate content recommendations (Daily at 5 AM)
    'generate-content-recommendations': {
        'task': 'apps.analytics.tasks.generate_content_recommendations',
        'schedule': crontab(hour=5, minute=0),
        'options': {'queue': 'analytics'},
    },
    
    # Backup database (Daily at 6 AM - optional)
    'backup-database': {
        'task': 'celery_app.tasks.backup_database',
        'schedule': crontab(hour=6, minute=0),
        'options': {'queue': 'default'},
        'enabled': False,  # Enable in production
    },
}

# Timezone configuration
app.conf.timezone = settings.TIME_ZONE
app.conf.enable_utc = True


@app.task(bind=True)
def debug_task(self):
    """Debug task to test Celery"""
    print(f'Request: {self.request!r}')


# Custom task classes
class BaseTaskWithRetry(app.Task):
    """Base task with automatic retry on failure"""
    autoretry_for = (Exception,)
    retry_kwargs = {'max_retries': 3}
    retry_backoff = True
    retry_backoff_max = 700
    retry_jitter = True


class AnalyticsTask(BaseTaskWithRetry):
    """Base task for analytics processing"""
    queue = 'analytics'
    priority = 5
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Handle task failure for analytics tasks"""
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Analytics task failed: {exc}")
        
        # You could send alert here
        super().on_failure(exc, task_id, args, kwargs, einfo)


class EmailTask(BaseTaskWithRetry):
    """Base task for email sending"""
    queue = 'emails'
    priority = 3
    max_retries = 5
    retry_backoff = True
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Handle email task failure"""
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Email task failed: {exc}")
        
        # Store failed email for retry
        # You could save to database for manual retry
        super().on_failure(exc, task_id, args, kwargs, einfo)


class ContentTask(BaseTaskWithRetry):
    """Base task for content processing"""
    queue = 'content'
    priority = 4
    
    def on_success(self, retval, task_id, args, kwargs):
        """Handle successful content processing"""
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"Content task completed successfully: {task_id}")


# Register custom task classes
app.register_task(AnalyticsTask)
app.register_task(EmailTask)
app.register_task(ContentTask)