from datetime import datetime, time

from django.shortcuts import render
from django.utils import timezone
from rest_framework import viewsets, permissions
from .models import Equipment, EquipmentCategory
from .serializers import EquipmentSerializer, EquipmentCategorySerializer
from .filters import EquipmentFilter


class IsLabAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return request.user.is_authenticated
        return request.user.is_authenticated and request.user.is_lab_admin()


class EquipmentCategoryViewSet(viewsets.ModelViewSet):
    queryset = EquipmentCategory.objects.all()
    serializer_class = EquipmentCategorySerializer
    permission_classes = [IsLabAdminOrReadOnly]


class EquipmentViewSet(viewsets.ModelViewSet):
    queryset = Equipment.objects.select_related('category').all()
    serializer_class = EquipmentSerializer
    permission_classes = [IsLabAdminOrReadOnly]
    filterset_class = EquipmentFilter


# --- Frontend Views ---

def equipment_list_view(request):
    equipment = Equipment.objects.select_related('category').all()
    categories = EquipmentCategory.objects.all()

    name = request.GET.get('name')
    category = request.GET.get('category')
    status = request.GET.get('status')
    available_on = request.GET.get('available_on')

    if name:
        equipment = equipment.filter(name__icontains=name)
    if category:
        equipment = equipment.filter(category__id=category)
    if status:
        equipment = equipment.filter(status=status)

    # Filter by availability date: only show AVAILABLE equipment that has no
    # pending/approved booking overlapping the chosen day.
    if available_on:
        try:
            day = datetime.strptime(available_on, '%Y-%m-%d').date()
        except ValueError:
            day = None
        if day:
            from bookings.models import Booking

            tz = timezone.get_current_timezone()
            day_start = timezone.make_aware(datetime.combine(day, time.min), tz)
            day_end = timezone.make_aware(datetime.combine(day, time.max), tz)
            booked_ids = Booking.objects.filter(
                status__in=[Booking.Status.PENDING, Booking.Status.APPROVED],
                start_time__lt=day_end,
                end_time__gt=day_start,
            ).values_list('equipment_id', flat=True)
            equipment = equipment.filter(
                status=Equipment.Status.AVAILABLE
            ).exclude(id__in=booked_ids)

    return render(request, 'equipment/list.html', {
        'equipment': equipment,
        'categories': categories,
    })