"""
Celery tasks for system operations
"""
import os
import sys
import logging
import subprocess
from datetime import datetime, timedelta
from celery import shared_task
from django.conf import settings
from django.utils import timezone
from django.db import connection
import psutil
import redis

logger = logging.getLogger(__name__)


@shared_task(bind=True, base=BaseTaskWithRetry)
def health_check(self):
    """
    System health check task
    Returns system status and metrics
    """
    health_data = {
        'timestamp': timezone.now().isoformat(),
        'status': 'healthy',
        'checks': {},
        'metrics': {},
    }
    
    try:
        # Database health check
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                health_data['checks']['database'] = {
                    'status': 'healthy',
                    'response_time': 'OK',
                }
        except Exception as e:
            health_data['checks']['database'] = {
                'status': 'unhealthy',
                'error': str(e),
            }
            health_data['status'] = 'degraded'
        
        # Redis health check
        try:
            redis_client = redis.from_url(settings.CELERY_BROKER_URL)
            redis_client.ping()
            health_data['checks']['redis'] = {
                'status': 'healthy',
                'response_time': 'OK',
            }
        except Exception as e:
            health_data['checks']['redis'] = {
                'status': 'unhealthy',
                'error': str(e),
            }
            health_data['status'] = 'degraded'
        
        # Storage health check
        try:
            # Check disk space
            disk_usage = psutil.disk_usage('/')
            health_data['checks']['storage'] = {
                'status': 'healthy',
                'total_gb': round(disk_usage.total / (1024**3), 2),
                'used_gb': round(disk_usage.used / (1024**3), 2),
                'free_gb': round(disk_usage.free / (1024**3), 2),
                'percent_used': disk_usage.percent,
            }
            
            if disk_usage.percent > 90:
                health_data['checks']['storage']['status'] = 'warning'
                health_data['checks']['storage']['warning'] = 'Disk space running low'
                if health_data['status'] == 'healthy':
                    health_data['status'] = 'warning'
                    
        except Exception as e:
            health_data['checks']['storage'] = {
                'status': 'unhealthy',
                'error': str(e),
            }
            health_data['status'] = 'degraded'
        
        # Memory health check
        try:
            memory = psutil.virtual_memory()
            health_data['checks']['memory'] = {
                'status': 'healthy',
                'total_gb': round(memory.total / (1024**3), 2),
                'available_gb': round(memory.available / (1024**3), 2),
                'percent_used': memory.percent,
            }
            
            if memory.percent > 90:
                health_data['checks']['memory']['status'] = 'warning'
                health_data['checks']['memory']['warning'] = 'Memory usage high'
                if health_data['status'] == 'healthy':
                    health_data['status'] = 'warning'
                    
        except Exception as e:
            health_data['checks']['memory'] = {
                'status': 'unhealthy',
                'error': str(e),
            }
            health_data['status'] = 'degraded'
        
        # CPU health check
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            health_data['checks']['cpu'] = {
                'status': 'healthy',
                'percent_used': cpu_percent,
            }
            
            if cpu_percent > 90:
                health_data['checks']['cpu']['status'] = 'warning'
                health_data['checks']['cpu']['warning'] = 'CPU usage high'
                if health_data['status'] == 'healthy':
                    health_data['status'] = 'warning'
                    
        except Exception as e:
            health_data['checks']['cpu'] = {
                'status': 'unhealthy',
                'error': str(e),
            }
            health_data['status'] = 'degraded'
        
        # Queue metrics
        try:
            from celery_app.celery import app
            inspector = app.control.inspect()
            
            # Get active tasks
            active = inspector.active()
            scheduled = inspector.scheduled()
            reserved = inspector.reserved()
            
            total_active = sum(len(tasks) for tasks in (active or {}).values())
            total_scheduled = sum(len(tasks) for tasks in (scheduled or {}).values())
            total_reserved = sum(len(tasks) for tasks in (reserved or {}).values())
            
            health_data['metrics']['queues'] = {
                'active_tasks': total_active,
                'scheduled_tasks': total_scheduled,
                'reserved_tasks': total_reserved,
                'total_tasks': total_active + total_scheduled + total_reserved,
            }
            
        except Exception as e:
            logger.warning(f"Could not get queue metrics: {e}")
            health_data['metrics']['queues'] = {'error': str(e)}
        
        # Application metrics
        from django.apps import apps
        from django.db.models import Count
        
        try:
            # Count models
            model_counts = {}
            for app_config in apps.get_app_configs():
                for model in app_config.get_models():
                    try:
                        count = model.objects.count()
                        model_counts[model.__name__] = count
                    except:
                        pass
            
            health_data['metrics']['database'] = {
                'model_counts': model_counts,
                'total_records': sum(model_counts.values()),
            }
            
        except Exception as e:
            logger.warning(f"Could not get database metrics: {e}")
        
        logger.info(f"Health check completed: {health_data['status']}")
        return health_data
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            'timestamp': timezone.now().isoformat(),
            'status': 'unhealthy',
            'error': str(e),
        }


@shared_task(bind=True, base=BaseTaskWithRetry)
def backup_database(self):
    """
    Backup database task
    Note: This is a template - implement based on your database
    """
    if not settings.DEBUG:  # Only run in production/staging
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_dir = getattr(settings, 'BACKUP_DIR', '/backups')
            
            # Create backup directory if it doesn't exist
            os.makedirs(backup_dir, exist_ok=True)
            
            # Database backup command (adjust for your database)
            db_settings = settings.DATABASES['default']
            
            if db_settings['ENGINE'] == 'django.db.backends.postgresql':
                # PostgreSQL backup
                backup_file = os.path.join(backup_dir, f'backup_{timestamp}.sql')
                cmd = [
                    'pg_dump',
                    '-h', db_settings.get('HOST', 'localhost'),
                    '-U', db_settings['USER'],
                    '-d', db_settings['NAME'],
                    '-f', backup_file,
                ]
                
                # Set password via environment
                env = os.environ.copy()
                env['PGPASSWORD'] = db_settings['PASSWORD']
                
            elif db_settings['ENGINE'] == 'django.db.backends.mysql':
                # MySQL backup
                backup_file = os.path.join(backup_dir, f'backup_{timestamp}.sql')
                cmd = [
                    'mysqldump',
                    '-h', db_settings.get('HOST', 'localhost'),
                    '-u', db_settings['USER'],
                    f'-p{db_settings["PASSWORD"]}',
                    db_settings['NAME'],
                    '--result-file', backup_file,
                ]
                env = os.environ.copy()
                
            else:
                logger.warning(f"Backup not implemented for {db_settings['ENGINE']}")
                return {'status': 'skipped', 'reason': 'Database engine not supported'}
            
            # Execute backup
            result = subprocess.run(cmd, env=env, capture_output=True, text=True)
            
            if result.returncode == 0:
                # Compress backup
                import gzip
                with open(backup_file, 'rb') as f_in:
                    with gzip.open(f'{backup_file}.gz', 'wb') as f_out:
                        f_out.writelines(f_in)
                
                # Remove uncompressed file
                os.remove(backup_file)
                
                # Cleanup old backups (keep last 7 days)
                self.cleanup_old_backups(backup_dir)
                
                logger.info(f"Database backup completed: {backup_file}.gz")
                return {
                    'status': 'success',
                    'backup_file': f'{backup_file}.gz',
                    'size_mb': os.path.getsize(f'{backup_file}.gz') / (1024 * 1024),
                }
            else:
                logger.error(f"Backup failed: {result.stderr}")
                return {
                    'status': 'failed',
                    'error': result.stderr,
                }
                
        except Exception as e:
            logger.error(f"Backup error: {e}")
            return {
                'status': 'failed',
                'error': str(e),
            }
    
    return {'status': 'skipped', 'reason': 'DEBUG mode'}


@shared_task
def cleanup_old_backups(backup_dir, days_to_keep=7):
    """
    Cleanup old backup files
    """
    try:
        cutoff_date = timezone.now() - timedelta(days=days_to_keep)
        
        for filename in os.listdir(backup_dir):
            if filename.startswith('backup_') and filename.endswith('.sql.gz'):
                filepath = os.path.join(backup_dir, filename)
                
                # Get file modification time
                mtime = datetime.fromtimestamp(os.path.getmtime(filepath))
                
                if mtime < cutoff_date:
                    os.remove(filepath)
                    logger.info(f"Removed old backup: {filename}")
        
        return {'status': 'success', 'cleaned': True}
        
    except Exception as e:
        logger.error(f"Cleanup error: {e}")
        return {'status': 'failed', 'error': str(e)}


@shared_task(bind=True, base=BaseTaskWithRetry)
def monitor_system_resources(self):
    """
    Monitor system resources and log metrics
    """
    try:
        # CPU usage
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_percent_per_core = psutil.cpu_percent(interval=1, percpu=True)
        
        # Memory usage
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()
        
        # Disk usage
        disk_usage = psutil.disk_usage('/')
        
        # Network I/O
        net_io = psutil.net_io_counters()
        
        # Process info
        current_process = psutil.Process()
        process_memory = current_process.memory_info()
        
        metrics = {
            'timestamp': timezone.now().isoformat(),
            'cpu': {
                'total_percent': cpu_percent,
                'per_core_percent': cpu_percent_per_core,
            },
            'memory': {
                'total_gb': round(memory.total / (1024**3), 2),
                'available_gb': round(memory.available / (1024**3), 2),
                'used_percent': memory.percent,
                'swap_total_gb': round(swap.total / (1024**3), 2),
                'swap_used_gb': round(swap.used / (1024**3), 2),
            },
            'disk': {
                'total_gb': round(disk_usage.total / (1024**3), 2),
                'used_gb': round(disk_usage.used / (1024**3), 2),
                'free_gb': round(disk_usage.free / (1024**3), 2),
                'percent_used': disk_usage.percent,
            },
            'network': {
                'bytes_sent': net_io.bytes_sent,
                'bytes_recv': net_io.bytes_recv,
                'packets_sent': net_io.packets_sent,
                'packets_recv': net_io.packets_recv,
            },
            'process': {
                'memory_rss_mb': round(process_memory.rss / (1024**2), 2),
                'memory_vms_mb': round(process_memory.vms / (1024**2), 2),
                'cpu_percent': current_process.cpu_percent(interval=1),
            },
        }
        
        # Log metrics (you could also save to database or send to monitoring service)
        logger.info(f"System metrics: {metrics}")
        
        # Check for warnings
        warnings = []
        
        if cpu_percent > 80:
            warnings.append(f"High CPU usage: {cpu_percent}%")
        
        if memory.percent > 80:
            warnings.append(f"High memory usage: {memory.percent}%")
        
        if disk_usage.percent > 85:
            warnings.append(f"High disk usage: {disk_usage.percent}%")
        
        if warnings:
            metrics['warnings'] = warnings
        
        return metrics
        
    except Exception as e:
        logger.error(f"System monitoring error: {e}")
        return {'error': str(e)}


@shared_task(bind=True, base=BaseTaskWithRetry)
def cleanup_temp_files(self, days_old=1):
    """
    Cleanup temporary files older than specified days
    """
    try:
        import tempfile
        import glob
        import os
        
        temp_dir = tempfile.gettempdir()
        cutoff_time = timezone.now() - timedelta(days=days_old)
        files_cleaned = 0
        total_size = 0
        
        # Cleanup old temporary files from our app
        pattern = os.path.join(temp_dir, 'astralearn_*')
        
        for filepath in glob.glob(pattern):
            try:
                mtime = datetime.fromtimestamp(os.path.getmtime(filepath))
                
                if mtime < cutoff_time:
                    file_size = os.path.getsize(filepath)
                    os.remove(filepath)
                    files_cleaned += 1
                    total_size += file_size
                    logger.debug(f"Cleaned temp file: {filepath}")
                    
            except Exception as e:
                logger.warning(f"Could not remove {filepath}: {e}")
        
        # Cleanup old cache files
        cache_dir = os.path.join(temp_dir, 'astralearn_cache')
        if os.path.exists(cache_dir):
            for root, dirs, files in os.walk(cache_dir):
                for file in files:
                    filepath = os.path.join(root, file)
                    try:
                        mtime = datetime.fromtimestamp(os.path.getmtime(filepath))
                        
                        if mtime < cutoff_time:
                            file_size = os.path.getsize(filepath)
                            os.remove(filepath)
                            files_cleaned += 1
                            total_size += file_size
                            
                    except Exception as e:
                        logger.warning(f"Could not remove cache file {filepath}: {e}")
        
        logger.info(f"Cleaned {files_cleaned} temp files ({total_size / 1024:.2f} KB)")
        
        return {
            'status': 'success',
            'files_cleaned': files_cleaned,
            'total_size_kb': round(total_size / 1024, 2),
        }
        
    except Exception as e:
        logger.error(f"Temp file cleanup error: {e}")
        return {'status': 'failed', 'error': str(e)}


@shared_task(bind=True, base=BaseTaskWithRetry)
def send_system_alert(self, alert_type, message, priority='medium'):
    """
    Send system alert to administrators
    """
    try:
        from django.core.mail import send_mail
        from django.conf import settings
        
        subject = f"[Astralearn Alert] {alert_type}"
        
        # Create alert message
        alert_message = f"""
        Alert Type: {alert_type}
        Priority: {priority}
        Time: {timezone.now().isoformat()}
        
        Message:
        {message}
        
        System: {settings.SITE_NAME}
        Environment: {'PRODUCTION' if not settings.DEBUG else 'DEVELOPMENT'}
        """
        
        # Send to administrators
        admin_emails = getattr(settings, 'ADMIN_EMAILS', [])
        
        if admin_emails:
            send_mail(
                subject=subject,
                message=alert_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=admin_emails,
                fail_silently=False,
            )
            
            logger.info(f"System alert sent: {alert_type}")
            
            return {
                'status': 'sent',
                'recipients': len(admin_emails),
                'alert_type': alert_type,
            }
        else:
            logger.warning(f"No admin emails configured for alert: {alert_type}")
            return {'status': 'skipped', 'reason': 'No admin emails'}
            
    except Exception as e:
        logger.error(f"System alert error: {e}")
        return {'status': 'failed', 'error': str(e)}