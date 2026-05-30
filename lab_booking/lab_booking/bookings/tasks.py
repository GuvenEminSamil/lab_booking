from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone


@shared_task
def send_booking_confirmation(booking_id):
    from .models import Booking
    try:
        booking = Booking.objects.select_related('user', 'equipment').get(pk=booking_id)
    except Booking.DoesNotExist:
        return

    subject = f'Booking Confirmation – {booking.equipment.name}'
    message = f"""
Hi {booking.user.get_full_name() or booking.user.username},

Your booking has been received and is currently PENDING approval.

Details:
  Equipment : {booking.equipment.name}
  Date      : {booking.start_time:%Y-%m-%d}
  Time      : {booking.start_time:%H:%M} – {booking.end_time:%H:%M}
  Purpose   : {booking.purpose}
  Status    : {booking.get_status_display()}

You will receive another email once a lab admin reviews your booking.

– Lab Booking System
    """.strip()

    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [booking.user.email],
        fail_silently=False,
    )


@shared_task
def send_booking_status_update(booking_id):
    from .models import Booking
    try:
        booking = Booking.objects.select_related('user', 'equipment').get(pk=booking_id)
    except Booking.DoesNotExist:
        return

    status = booking.get_status_display().upper()
    subject = f'Booking {status} – {booking.equipment.name}'
    message = f"""
Hi {booking.user.get_full_name() or booking.user.username},

Your booking status has been updated.

Details:
  Equipment  : {booking.equipment.name}
  Date       : {booking.start_time:%Y-%m-%d}
  Time       : {booking.start_time:%H:%M} – {booking.end_time:%H:%M}
  New Status : {booking.get_status_display()}
  Admin Note : {booking.admin_notes or 'N/A'}

– Lab Booking System
    """.strip()

    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [booking.user.email],
        fail_silently=False,
    )


@shared_task
def send_24h_reminders():
    """Runs every hour via Celery Beat — sends reminder for bookings starting in ~24h."""
    from .models import Booking

    now = timezone.now()
    window_start = now + timezone.timedelta(hours=23, minutes=50)
    window_end = now + timezone.timedelta(hours=24, minutes=10)

    bookings = Booking.objects.select_related('user', 'equipment').filter(
        status=Booking.Status.APPROVED,
        start_time__gte=window_start,
        start_time__lte=window_end,
        reminder_sent=False,
    )

    for booking in bookings:
        subject = f'Reminder: Your booking tomorrow – {booking.equipment.name}'
        message = f"""
Hi {booking.user.get_full_name() or booking.user.username},

This is a reminder that your booking starts in approximately 24 hours.

Details:
  Equipment : {booking.equipment.name}
  Date      : {booking.start_time:%Y-%m-%d}
  Time      : {booking.start_time:%H:%M} – {booking.end_time:%H:%M}
  Location  : {booking.equipment.location or 'See lab admin'}

Please make sure to arrive on time.

– Lab Booking System
        """.strip()

        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [booking.user.email],
            fail_silently=True,
        )

        booking.reminder_sent = True
        booking.save(update_fields=['reminder_sent'])