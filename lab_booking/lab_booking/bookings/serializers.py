from rest_framework import serializers
from .models import Booking
from equipment.serializers import EquipmentSerializer
from accounts.serializers import UserSerializer


class BookingSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    equipment_detail = EquipmentSerializer(source='equipment', read_only=True)
    duration_hours = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            'id', 'user', 'equipment', 'equipment_detail',
            'start_time', 'end_time', 'status', 'purpose',
            'admin_notes', 'reminder_sent', 'duration_hours',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'user', 'status', 'admin_notes',
            'reminder_sent', 'created_at', 'updated_at',
        ]

    def get_duration_hours(self, obj):
        return obj.duration_hours()

    def validate(self, data):
        start = data.get('start_time')
        end = data.get('end_time')
        equipment = data.get('equipment')

        if start and end and equipment:
            if end <= start:
                raise serializers.ValidationError('End time must be after start time.')

            duration_hours = (end - start).total_seconds() / 3600
            if duration_hours > equipment.max_booking_hours:
                raise serializers.ValidationError(
                    f'Exceeds maximum booking duration of {equipment.max_booking_hours} hours.'
                )

            # Conflict detection
            from django.db.models import Q
            overlapping = Booking.objects.filter(
                equipment=equipment,
                status__in=[Booking.Status.PENDING, Booking.Status.APPROVED],
                start_time__lt=end,
                end_time__gt=start,
            ).exclude(pk=self.instance.pk if self.instance else None)

            if overlapping.exists():
                raise serializers.ValidationError(
                    'This time slot conflicts with an existing booking.'
                )

        return data


class BookingStatusUpdateSerializer(serializers.ModelSerializer):
    """Used by lab admins to approve/reject bookings."""
    class Meta:
        model = Booking
        fields = ['status', 'admin_notes']

    def validate_status(self, value):
        allowed = [Booking.Status.APPROVED, Booking.Status.REJECTED, Booking.Status.COMPLETED]
        if value not in allowed:
            raise serializers.ValidationError('Invalid status transition.')
        return value