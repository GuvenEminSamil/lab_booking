from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Booking
from .forms import BookingForm
from .serializers import BookingSerializer, BookingStatusUpdateSerializer
from .tasks import send_booking_confirmation, send_booking_status_update
from .models import Equipment


# --- API ViewSets ---

class IsLabAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_lab_admin()


class BookingViewSet(viewsets.ModelViewSet):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_lab_admin():
            return Booking.objects.select_related('user', 'equipment').all()
        return Booking.objects.select_related('user', 'equipment').filter(user=user)

    def perform_create(self, serializer):
        booking = serializer.save(user=self.request.user)
        send_booking_confirmation.delay(booking.id)

    @action(detail=True, methods=['post'], permission_classes=[IsLabAdmin])
    def update_status(self, request, pk=None):
        booking = self.get_object()
        serializer = BookingStatusUpdateSerializer(booking, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            send_booking_status_update.delay(booking.id)
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def cancel(self, request, pk=None):
        booking = self.get_object()
        if booking.user != request.user:
            return Response({'error': 'Not your booking.'}, status=status.HTTP_403_FORBIDDEN)
        if not booking.can_be_cancelled():
            return Response({'error': 'This booking cannot be cancelled.'}, status=status.HTTP_400_BAD_REQUEST)
        booking.status = Booking.Status.CANCELLED
        booking.save(update_fields=['status'])
        return Response({'message': 'Booking cancelled successfully.'})


# --- Frontend Views ---

@login_required
def book_equipment_view(request, pk):
    equipment = get_object_or_404(Equipment, pk=pk, status='available')
    if request.method == 'POST':
        # Bind the form to a Booking that already knows its user and equipment so
        # the model's clean() (conflict / max-duration checks) can run on submit.
        form = BookingForm(
            request.POST,
            instance=Booking(user=request.user, equipment=equipment),
        )
        if form.is_valid():
            booking = form.save()
            send_booking_confirmation.delay(booking.id)
            messages.success(request, 'Booking submitted! Awaiting admin approval.')
            return redirect('my-bookings')
    else:
        form = BookingForm()
    return render(request, 'bookings/book.html', {'form': form, 'equipment': equipment})


@login_required
def my_bookings_view(request):
    bookings = Booking.objects.filter(user=request.user).select_related('equipment').order_by('-created_at')
    return render(request, 'bookings/my_bookings.html', {'bookings': bookings})


@login_required
def cancel_booking_view(request, pk):
    booking = get_object_or_404(Booking, pk=pk, user=request.user)
    if request.method == 'POST':
        if booking.can_be_cancelled():
            booking.status = Booking.Status.CANCELLED
            booking.save(update_fields=['status'])
            messages.success(request, 'Booking cancelled.')
        else:
            messages.error(request, 'This booking cannot be cancelled.')
    return redirect('my-bookings')


@login_required
def admin_bookings_view(request):
    if not request.user.is_lab_admin():
        messages.error(request, 'Access denied.')
        return redirect('equipment-list-view')
    bookings = Booking.objects.select_related('user', 'equipment').order_by('-created_at')
    return render(request, 'bookings/admin_bookings.html', {'bookings': bookings})


@login_required
def update_booking_status_view(request, pk):
    if not request.user.is_lab_admin():
        messages.error(request, 'Access denied.')
        return redirect('equipment-list-view')
    booking = get_object_or_404(Booking, pk=pk)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        admin_notes = request.POST.get('admin_notes', '')
        allowed = ['approved', 'rejected', 'completed']
        if new_status in allowed:
            booking.status = new_status
            booking.admin_notes = admin_notes
            booking.save(update_fields=['status', 'admin_notes'])
            send_booking_status_update.delay(booking.id)
            messages.success(request, f'Booking marked as {new_status}.')
        else:
            messages.error(request, 'Invalid status.')
    return redirect('admin-bookings')