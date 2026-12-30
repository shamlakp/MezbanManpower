
import hmac
import secrets
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.urls import reverse
from django.utils import timezone
import random

class CustomUser(AbstractUser):
    USER_TYPES = (
        ('admin', 'Admin'),
        ('recruiter', 'Recruiter'),
        ('applicant', 'Applicant'),
    )
    user_type = models.CharField(max_length=10, default='recruiter')
    email = models.EmailField(unique=True, null=True, blank=True)
    mobile_number = models.CharField(max_length=20, unique=True, null=True, blank=True)

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip() or self.username

    def __str__(self):
        return f"{self.username} ({self.user_type})"
        

    def save(self, *args, **kwargs):
        if not self.email:
            self.email = None
        if not self.mobile_number:
            self.mobile_number = None
        super().save(*args, **kwargs)


class PlatformSettings(models.Model):
    phone_number = models.CharField(max_length=20, default="+91 0000000000")
    whatsapp_number = models.CharField(max_length=20, default="+91 0000000000")
    email = models.EmailField(default="contact@mezbanmanpower.com")
    address = models.TextField(blank=True)
    whatsapp_link = models.URLField(blank=True, help_text="Direct link for WhatsApp chat")

    class Meta:
        verbose_name = "Platform Settings"
        verbose_name_plural = "Platform Settings"

    def __str__(self):
        return "Platform Global Settings"

class OTPVerification(models.Model):
    MAX_ATTEMPTS = 5

    mobile_number = models.CharField(max_length=20, unique=True)
    otp = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    is_verified = models.BooleanField(default=False)
    attempts = models.PositiveSmallIntegerField(default=0)

    def is_valid(self):
        # OTP is valid for 10 minutes
        delta = timezone.now() - self.created_at
        return delta.total_seconds() < 600

    def generate_otp(self):
        self.otp = str(secrets.randbelow(900000) + 100000)
        self.created_at = timezone.now()
        self.is_verified = False
        self.attempts = 0
        self.save()

    def check_otp(self, candidate):
        """Constant-time check with expiry and a limit on wrong guesses."""
        if self.attempts >= self.MAX_ATTEMPTS or not self.is_valid():
            return False
        if hmac.compare_digest(self.otp, str(candidate)):
            return True
        self.attempts += 1
        self.save(update_fields=['attempts'])
        return False

class AdminNotification(models.Model):
    message = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    job = models.ForeignKey('moderator.JobPost', on_delete=models.CASCADE, null=True, blank=True)

    def __str__(self):
        return f"Notification: {self.message}"
    
    class Meta:
        ordering = ['-created_at']