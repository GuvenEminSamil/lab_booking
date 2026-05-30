from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from equipment.models import Equipment


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Rejected'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='bookings',
    )
    equipment = models.ForeignKey(
        Equipment,
        on_delete=models.CASCADE,
        related_name='bookings',
    )
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    purpose = models.TextField(help_text='Briefly describe what you will use the equipment for')
    admin_notes = models.TextField(blank=True, help_text='Notes from the lab admin (visible to user)')
    reminder_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user} → {self.equipment} | {self.start_time:%Y-%m-%d %H:%M} [{self.status}]"

    def clean(self):
        # 1. end must be after start
        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                raise ValidationError('End time must be after start time.')

            # The remaining checks need the related equipment. When the form
            # excludes it (the web booking form sets it on the view side), it may
            # not be assigned yet during validation — skip until it is present.
            if not self.equipment_id:
                return

            # 2. max booking hours check
            duration_hours = (self.end_time - self.start_time).total_seconds() / 3600
            if duration_hours > self.equipment.max_booking_hours:
                raise ValidationError(
                    f'Booking exceeds the maximum allowed duration of '
                    f'{self.equipment.max_booking_hours} hours for this equipment.'
                )

            # 3. Conflict detection — no overlapping approved/pending bookings
            overlapping = Booking.objects.filter(
                equipment=self.equipment,
                status__in=[self.Status.PENDING, self.Status.APPROVED],
                start_time__lt=self.end_time,
                end_time__gt=self.start_time,
            ).exclude(pk=self.pk)

            if overlapping.exists():
                raise ValidationError(
                    'This time slot conflicts with an existing booking for this equipment.'
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def duration_hours(self):
        return round((self.end_time - self.start_time).total_seconds() / 3600, 2)

    def can_be_cancelled(self):
        return self.status in [self.Status.PENDING, self.Status.APPROVED]