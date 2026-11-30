from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        AUDITOR = 'auditor', 'Auditor'
        TECHNICIAN = 'technician', 'Technician'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.TECHNICIAN,
        help_text="Role determining application permissions"
    )

    def is_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    def is_auditor(self):
        return self.role == self.Role.AUDITOR

    def is_technician(self):
        return self.role == self.Role.TECHNICIAN

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
