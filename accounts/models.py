from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """A SecureBank user. Staff users are the bank administrators."""

    full_name = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    national_id = models.CharField(max_length=40, blank=True)
    address = models.CharField(max_length=200, blank=True)
    security_question = models.CharField(max_length=200, blank=True)
    security_answer = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.username

    @property
    def display_name(self):
        return self.full_name or self.username
