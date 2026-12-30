# shipments/models.py

from django.db import models
from django.conf import settings
from parts.models import Part
from stores.models import Store


class Shipment(models.Model):
    PENDING = 'pending'
    IN_TRANSIT = 'in_transit'
    DELIVERED = 'delivered'
    CANCELLED = 'cancelled'

    STATUS_CHOICES = [
        (PENDING, 'Pending'),
        (IN_TRANSIT, 'In Transit'),
        (DELIVERED, 'Delivered'),
        (CANCELLED, 'Cancelled'),
    ]

    tracking_id = models.CharField(max_length=50, unique=True)
    supplier = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='shipments'
    )
    destination_store = models.ForeignKey(
        Store, on_delete=models.SET_NULL, null=True, related_name='incoming_shipments'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PENDING)
    origin_country = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Shipment {self.tracking_id} → {self.destination_store}"


class ShipmentItem(models.Model):
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name='items')
    part = models.ForeignKey(Part, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.part.name} × {self.quantity}"
