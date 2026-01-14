"""
Celery Background Tasks
"""
from celery import shared_task
from . import services

@shared_task
def generate_certificate_task(enrollment_id):
    """
    Generate certificate PDF in background
    """
    from .models import Enrollment
    
    try:
        enrollment = Enrollment.objects.get(id=enrollment_id)
        certificate = services.generate_certificate(enrollment)
        return f"Certificate {certificate.certificate_number} generated"
    except Enrollment.DoesNotExist:
        return "Enrollment not found"