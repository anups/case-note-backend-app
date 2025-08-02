from django.db import models
from django.conf import settings   # ✅ use settings.AUTH_USER_MODEL
import re
import uuid
from django.contrib.auth.models import AbstractUser


class CustomUser(AbstractUser):
    """
    Custom User model extending AbstractUser to include phone field.
    Handles signup-related fields directly in the model.
    """
    phone = models.CharField(max_length=15, unique=True)

    def clean(self):
        """Validate phone number format when saving."""
        pattern = r'^\+?\d{10,15}$'
        if not re.match(pattern, self.phone):
            raise ValueError("Enter a valid phone number (10-15 digits, may include +country code).")

    def __str__(self):
        return f"{self.username} ({self.phone})"


class Client(models.Model):
    """
    Represents a client assigned to a caseworker.
    Only the assigned caseworker can view/edit their case notes.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client_id = models.CharField(max_length=20, unique=True)  # e.g., CL-2024-001
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    assigned_caseworker = models.ForeignKey(
        settings.AUTH_USER_MODEL,  # ✅ use the custom user
        on_delete=models.PROTECT,
        related_name="clients",
        null=True,  # ✅ allow NULL in DB
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.client_id})"


class CaseNote(models.Model):
    """
    Case note created by a caseworker after client interaction.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="case_notes")
    content = models.TextField()
    interaction_type = models.CharField(
        max_length=20,
        choices=[
            ('phone', 'Phone'),
            ('in-person', 'In-Person'),
            ('email', 'Email'),
        ]
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,  # ✅ use the custom user
        on_delete=models.PROTECT,
        related_name="case_notes"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.interaction_type} - {self.created_by.get_full_name()}"
