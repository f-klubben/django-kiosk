import random
import secrets
from django.utils import timezone
from .validators import validate_file_extension, valid_images
from django.db import models
from django.core.validators import MinValueValidator
import os


def random_ordering():
    return random.randint(1, 1000)


def new_session_token():
    return secrets.token_hex(16)


class KioskSession(models.Model):
    """One browser showing the kiosk, identified by its cookie."""

    token = models.CharField(max_length=64, unique=True, default=new_session_token)
    name = models.CharField(max_length=100, unique=True, null=True, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(default=timezone.now)

    def save(self, *args, **kwargs):
        self.name = self.name or None
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name or f'Anonym {self.token[:8]}'


class KioskCommand(models.Model):
    SKIP = 'skip'
    OVERLAY = 'overlay'
    RELOAD = 'reload'
    KINDS = [(SKIP, 'Spring til næste'), (OVERLAY, 'Vis oven på'), (RELOAD, 'Genindlæs')]

    session = models.ForeignKey(KioskSession, on_delete=models.CASCADE, related_name='commands')
    kind = models.CharField(max_length=20, choices=KINDS, verbose_name='Handling')
    url = models.URLField(blank=True)
    duration = models.PositiveIntegerField(default=30000, verbose_name='Varighed (ms)')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.get_kind_display()} ({self.session})'


class KioskItem(models.Model):
    name = models.CharField(max_length=100, blank=True, null=True, unique=False)
    notes = models.CharField(max_length=2000, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    active = models.BooleanField(default=True)
    media = models.FileField(upload_to='kiosk', blank=True, validators=[validate_file_extension])
    website_url = models.URLField(blank=True)
    ordering = models.IntegerField(null=False, default=random_ordering, blank=False)
    start_datetime = models.DateTimeField(null=True, blank=True)
    end_datetime = models.DateTimeField(null=True, blank=True)
    duration = models.IntegerField(
        null=False, default=10000, blank=False, validators=[MinValueValidator(1000)], verbose_name="Duration (ms)"
    )
    hidden_on = models.ManyToManyField(
        KioskSession, blank=True, related_name='hidden_items', verbose_name='Skjul på skærme'
    )

    @property
    def has_media(self):
        return bool(self.media)

    @property
    def is_image(self):
        name, extension = os.path.splitext(self.media.name)
        return extension in valid_images
