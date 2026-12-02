from django.contrib.auth.models import AbstractUser  # type: ignore


class User(AbstractUser):
    """Кастомный пользователь: пока без дополнительных полей."""
