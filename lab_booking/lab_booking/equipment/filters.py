import django_filters
from .models import Equipment

class EquipmentFilter(django_filters.FilterSet):
    category = django_filters.NumberFilter(field_name='category__id')
    status = django_filters.CharFilter(field_name='status')
    name = django_filters.CharFilter(field_name='name', lookup_expr='icontains')
    available_on = django_filters.DateTimeFilter(
        method='filter_available_on',
        label='Available on (datetime)',
    )

    class Meta:
        model = Equipment
        fields = ['category', 'status', 'name']

    def filter_available_on(self, queryset, name, value):
        from bookings.models import Booking
        from django.db.models import Q

        # Exclude equipment that has an approved/pending booking overlapping this datetime
        booked_ids = Booking.objects.filter(
            status__in=[Booking.Status.PENDING, Booking.Status.APPROVED],
            start_time__lte=value,
            end_time__gte=value,
        ).values_list('equipment_id', flat=True)

        return queryset.filter(
            status=Equipment.Status.AVAILABLE
        ).exclude(id__in=booked_ids)