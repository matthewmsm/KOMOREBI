from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Preferences, Profile, Wallet

@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_related(sender, instance, created, **kwargs):
    # Когда создаётся пользователь, сразу создаём ему профиль, кошелёк и настройки.
    if created:
        Profile.objects.create(user=instance)
        Wallet.objects.create(user=instance)
        Preferences.objects.create(user=instance)