from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from equipment.models import Equipment, EquipmentCategory
from bookings.models import Booking

User = get_user_model()


class BookingModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('student', password='pw', role=User.Role.STUDENT)
        self.category = EquipmentCategory.objects.create(name='Microscopes')
        self.equipment = Equipment.objects.create(
            name='Microscope', category=self.category,
            description='x', max_booking_hours=4,
        )
        self.start = timezone.now() + timedelta(days=1)

    def _booking(self, **kwargs):
        defaults = dict(
            user=self.user, equipment=self.equipment,
            start_time=self.start, end_time=self.start + timedelta(hours=2),
            purpose='research',
        )
        defaults.update(kwargs)
        return Booking(**defaults)

    def test_valid_booking_saves(self):
        self._booking().save()
        self.assertEqual(Booking.objects.count(), 1)

    def test_end_before_start_rejected(self):
        with self.assertRaises(ValidationError):
            self._booking(end_time=self.start - timedelta(hours=1)).save()

    def test_exceeding_max_hours_rejected(self):
        with self.assertRaises(ValidationError):
            self._booking(end_time=self.start + timedelta(hours=5)).save()

    def test_overlapping_booking_rejected(self):
        self._booking().save()
        with self.assertRaises(ValidationError):
            # overlaps the existing 2h slot
            self._booking(
                start_time=self.start + timedelta(hours=1),
                end_time=self.start + timedelta(hours=3),
            ).save()

    def test_adjacent_booking_allowed(self):
        self._booking().save()
        # starts exactly when the previous one ends -> no overlap
        self._booking(
            start_time=self.start + timedelta(hours=2),
            end_time=self.start + timedelta(hours=4),
        ).save()
        self.assertEqual(Booking.objects.count(), 2)

    def test_cancelled_booking_frees_the_slot(self):
        first = self._booking()
        first.save()
        first.status = Booking.Status.CANCELLED
        first.save()
        # same slot should now be bookable
        self._booking().save()
        self.assertEqual(Booking.objects.filter(status=Booking.Status.PENDING).count(), 1)


class BookingAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.student = User.objects.create_user('s', password='pw', role=User.Role.STUDENT, email='s@x.com')
        self.admin = User.objects.create_user('a', password='pw', role=User.Role.LAB_ADMIN, email='a@x.com')
        self.category = EquipmentCategory.objects.create(name='Cat')
        self.equipment = Equipment.objects.create(
            name='Eq', category=self.category, description='x', max_booking_hours=4,
        )
        self.start = timezone.now() + timedelta(days=2)

    def test_create_booking_assigns_current_user_and_pending(self):
        self.client.force_authenticate(self.student)
        resp = self.client.post('/api/bookings/', {
            'equipment': self.equipment.id,
            'start_time': self.start.isoformat(),
            'end_time': (self.start + timedelta(hours=1)).isoformat(),
            'purpose': 'test',
        }, format='json')
        self.assertEqual(resp.status_code, 201, resp.content)
        booking = Booking.objects.get()
        self.assertEqual(booking.user, self.student)
        self.assertEqual(booking.status, Booking.Status.PENDING)

    def test_student_only_sees_own_bookings(self):
        other = User.objects.create_user('o', password='pw')
        Booking.objects.create(
            user=other, equipment=self.equipment,
            start_time=self.start, end_time=self.start + timedelta(hours=1), purpose='x',
        )
        self.client.force_authenticate(self.student)
        resp = self.client.get('/api/bookings/')
        self.assertEqual(resp.json()['count'], 0)

    def test_student_cannot_update_status(self):
        booking = Booking.objects.create(
            user=self.student, equipment=self.equipment,
            start_time=self.start, end_time=self.start + timedelta(hours=1), purpose='x',
        )
        self.client.force_authenticate(self.student)
        resp = self.client.post(f'/api/bookings/{booking.id}/update_status/', {'status': 'approved'})
        self.assertEqual(resp.status_code, 403)

    def test_admin_can_approve(self):
        booking = Booking.objects.create(
            user=self.student, equipment=self.equipment,
            start_time=self.start, end_time=self.start + timedelta(hours=1), purpose='x',
        )
        self.client.force_authenticate(self.admin)
        resp = self.client.post(f'/api/bookings/{booking.id}/update_status/', {'status': 'approved'})
        self.assertEqual(resp.status_code, 200, resp.content)
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.APPROVED)
