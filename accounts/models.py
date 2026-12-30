# accounts/models.py

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ADMIN = 'admin'
    SUPPLIER = 'supplier'
    STORE_MANAGER = 'store_manager'

    ROLE_CHOICES = [
        (ADMIN, 'Admin'),
        (SUPPLIER, 'Supplier'),
        (STORE_MANAGER, 'Store Manager'),
    ]

    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=STORE_MANAGER)
    phone = models.CharField(max_length=15, blank=True)

    def is_admin(self):
        return self.role == self.ADMIN

    def is_supplier(self):
        return self.role == self.SUPPLIER

    def is_store_manager(self):
        return self.role == self.STORE_MANAGER

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"