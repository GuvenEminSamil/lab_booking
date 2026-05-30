from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from equipment.models import Equipment, EquipmentCategory

User = get_user_model()


class EquipmentAPIPermissionTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.student = User.objects.create_user('s', password='pw', role=User.Role.STUDENT)
        self.admin = User.objects.create_user('a', password='pw', role=User.Role.LAB_ADMIN)
        self.category = EquipmentCategory.objects.create(name='Microscopes')

    def test_unauthenticated_cannot_list(self):
        resp = self.client.get('/api/equipment/')
        self.assertEqual(resp.status_code, 403)

    def test_student_can_read_but_not_create(self):
        self.client.force_authenticate(self.student)
        self.assertEqual(self.client.get('/api/equipment/').status_code, 200)
        resp = self.client.post('/api/equipment/', {
            'name': 'New', 'category': self.category.id, 'description': 'x',
        })
        self.assertEqual(resp.status_code, 403)

    def test_admin_can_create(self):
        self.client.force_authenticate(self.admin)
        resp = self.client.post('/api/equipment/', {
            'name': 'New', 'category': self.category.id, 'description': 'x',
        })
        self.assertEqual(resp.status_code, 201, resp.content)


class EquipmentFilterTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user('u', password='pw', role=User.Role.STUDENT)
        self.cat_a = EquipmentCategory.objects.create(name='A')
        self.cat_b = EquipmentCategory.objects.create(name='B')
        Equipment.objects.create(name='Alpha scope', category=self.cat_a, description='x')
        Equipment.objects.create(name='Beta printer', category=self.cat_b, description='x')

    def test_filter_by_category(self):
        self.client.force_authenticate(self.user)
        resp = self.client.get(f'/api/equipment/?category={self.cat_a.id}')
        self.assertEqual(resp.json()['count'], 1)

    def test_filter_by_name(self):
        self.client.force_authenticate(self.user)
        resp = self.client.get('/api/equipment/?name=printer')
        self.assertEqual(resp.json()['count'], 1)
