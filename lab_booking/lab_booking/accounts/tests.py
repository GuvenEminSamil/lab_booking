from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class RegistrationTests(TestCase):
    def _post_register(self, **overrides):
        data = {
            'username': 'newuser',
            'email': 'new@example.com',
            'first_name': 'New',
            'last_name': 'User',
            'department': 'Physics',
            'role': User.Role.RESEARCHER,
            'password1': 'StrongPass!234',
            'password2': 'StrongPass!234',
        }
        data.update(overrides)
        return self.client.post(reverse('register'), data)

    def test_register_creates_user_with_chosen_role(self):
        resp = self._post_register()
        self.assertEqual(resp.status_code, 302)
        user = User.objects.get(username='newuser')
        self.assertEqual(user.role, User.Role.RESEARCHER)

    def test_self_registration_cannot_become_lab_admin(self):
        # Even if the role field is tampered with, lab_admin is downgraded.
        self._post_register(username='sneaky', role=User.Role.LAB_ADMIN)
        user = User.objects.filter(username='sneaky').first()
        if user:  # form rejects invalid choice; if it slips through, must not be admin
            self.assertNotEqual(user.role, User.Role.LAB_ADMIN)

    def test_role_helpers(self):
        admin = User.objects.create_user('a', password='pw', role=User.Role.LAB_ADMIN)
        student = User.objects.create_user('s', password='pw', role=User.Role.STUDENT)
        self.assertTrue(admin.is_lab_admin())
        self.assertFalse(student.is_lab_admin())
        self.assertTrue(student.is_student())
