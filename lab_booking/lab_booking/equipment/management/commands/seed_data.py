"""Populate the database with sample users, categories and equipment.

Usage:
    python manage.py seed_data

Idempotent — running it more than once will not create duplicates.
Demo accounts (all use the password ``password123``):
    admin     -> Lab Admin
    researcher-> Researcher
    student   -> Student
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from equipment.models import Equipment, EquipmentCategory

User = get_user_model()

DEMO_PASSWORD = 'password123'

CATEGORIES = {
    'Microscopes': 'Optical and electron microscopes for imaging.',
    'Centrifuges': 'Sample separation by centrifugal force.',
    '3D Printers': 'Additive manufacturing equipment.',
    'Spectrometers': 'Instruments for measuring light spectra.',
}

EQUIPMENT = [
    ('Zeiss Axio Confocal Microscope', 'Microscopes',
     'High-resolution confocal microscope for fluorescence imaging.', 'Room A-101', 2),
    ('Leica DM750 Light Microscope', 'Microscopes',
     'Compact teaching microscope with 4 objectives.', 'Room A-102', 4),
    ('Eppendorf 5424R Centrifuge', 'Centrifuges',
     'Refrigerated microcentrifuge, up to 21,000 x g.', 'Room B-201', 3),
    ('Thermo Sorvall Floor Centrifuge', 'Centrifuges',
     'High-capacity floor-standing centrifuge.', 'Room B-202', 6),
    ('Prusa MK4 3D Printer', '3D Printers',
     'FDM 3D printer with a 250x210x220mm build volume.', 'Maker Lab', 8),
    ('Formlabs Form 3 SLA Printer', '3D Printers',
     'Resin SLA printer for high-detail prototypes.', 'Maker Lab', 8),
    ('Bruker UV-Vis Spectrometer', 'Spectrometers',
     'UV-visible spectrophotometer for absorbance measurements.', 'Room C-301', 2),
]


class Command(BaseCommand):
    help = 'Seed the database with demo users, categories and equipment.'

    def handle(self, *args, **options):
        self._create_users()
        categories = self._create_categories()
        self._create_equipment(categories)
        self.stdout.write(self.style.SUCCESS('Seed data created successfully.'))
        self.stdout.write(
            'Demo logins (password "%s"): admin / researcher / student' % DEMO_PASSWORD
        )

    def _create_users(self):
        demo_users = [
            ('admin', User.Role.LAB_ADMIN, 'Alex', 'Admin', True),
            ('researcher', User.Role.RESEARCHER, 'Riya', 'Researcher', False),
            ('student', User.Role.STUDENT, 'Sam', 'Student', False),
        ]
        for username, role, first, last, is_staff in demo_users:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'role': role,
                    'first_name': first,
                    'last_name': last,
                    'email': f'{username}@example.com',
                    'is_staff': is_staff,
                    'is_superuser': is_staff,
                },
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save()
                self.stdout.write(f'  created user: {username} ({role})')

    def _create_categories(self):
        categories = {}
        for name, description in CATEGORIES.items():
            cat, _ = EquipmentCategory.objects.get_or_create(
                name=name, defaults={'description': description}
            )
            categories[name] = cat
        return categories

    def _create_equipment(self, categories):
        for name, cat_name, description, location, max_hours in EQUIPMENT:
            Equipment.objects.get_or_create(
                name=name,
                defaults={
                    'category': categories[cat_name],
                    'description': description,
                    'location': location,
                    'max_booking_hours': max_hours,
                    'status': Equipment.Status.AVAILABLE,
                },
            )
