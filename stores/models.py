# stores/models.py

from django.db import models
from django.conf import settings
from parts.models import Part


class Store(models.Model):
    name = models.CharField(max_length=200)
    location = models.CharField(max_length=200)
    manager = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managed_store'
    )

    def __str__(self):
        return self.name


class StoreInventory(models.Model):
    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='inventory')
    part = models.ForeignKey(Part, on_delete=models.CASCADE)
    current_stock = models.PositiveIntegerField(default=0)
    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('store', 'part')  # one row per part per store
        verbose_name_plural = 'Store Inventories'

    def __str__(self):
        return f"{self.store.name} — {self.part.name} — Stock: {self.current_stock}"

    def is_low_stock(self):
        return self.current_stock < self.part.reorder_level


class ReorderAlert(models.Model):
    PENDING = 'pending'
    RAISED = 'raised'
    DISMISSED = 'dismissed'

    STATUS_CHOICES = [
        (PENDING, 'Pending'),
        (RAISED, 'Raised'),
        (DISMISSED, 'Dismissed'),
    ]

    LOW = 'low'
    MEDIUM = 'medium'
    HIGH = 'high'

    URGENCY_CHOICES = [
        (LOW, 'Low'),
        (MEDIUM, 'Medium'),
        (HIGH, 'High'),
    ]

    store = models.ForeignKey(Store, on_delete=models.CASCADE, related_name='reorder_alerts')
    part = models.ForeignKey(Part, on_delete=models.CASCADE)
    current_stock = models.PositiveIntegerField()
    predicted_demand = models.PositiveIntegerField()
    suggested_quantity = models.PositiveIntegerField()
    urgency = models.CharField(max_length=10, choices=URGENCY_CHOICES, default=MEDIUM)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default=PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"[{self.urgency.upper()}] {self.store.name} — {self.part.name}"