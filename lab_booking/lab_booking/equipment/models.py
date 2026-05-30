from django.db import models

class EquipmentCategory(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = 'Equipment Categories'

    def __str__(self):
        return self.name


class Equipment(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = 'available', 'Available'
        MAINTENANCE = 'maintenance', 'Under Maintenance'
        RETIRED = 'retired', 'Retired'

    name = models.CharField(max_length=200)
    category = models.ForeignKey(
        EquipmentCategory,
        on_delete=models.SET_NULL,
        null=True,
        related_name='equipment',
    )
    description = models.TextField()
    photo = models.ImageField(upload_to='equipment/photos/', blank=True, null=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
    )
    location = models.CharField(max_length=200, blank=True)
    max_booking_hours = models.PositiveIntegerField(
        default=4,
        help_text='Maximum hours a user can book in one slot',
    )
    requires_admin_approval = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} [{self.get_status_display()}]"

    def is_available(self):
        return self.status == self.Status.AVAILABLE