import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lab_booking.settings')

app = Celery('lab_booking')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()