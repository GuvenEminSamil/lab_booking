from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = 'student', 'Student'
        RESEARCHER = 'researcher', 'Researcher'
        LAB_ADMIN = 'lab_admin', 'Lab Admin'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
    )
    department = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20, blank=True)

    def is_lab_admin(self):
        return self.role == self.Role.LAB_ADMIN

    def is_researcher(self):
        return self.role == self.Role.RESEARCHER

    def is_student(self):
        return self.role == self.Role.STUDENT

    def __str__(self):
        return f"{self.get_full_name()} ({self.role})"