# parts/models.py

from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = 'Categories'

    def __str__(self):
        return self.name


class Vehicle(models.Model):
    make = models.CharField(max_length=100)       # e.g. Toyota
    model_name = models.CharField(max_length=100) # e.g. Corolla
    fuel_type = models.CharField(max_length=50, blank=True)
    body_style = models.CharField(max_length=50, blank=True)

    def __str__(self):
        return f"{self.make} {self.model_name}"


class Part(models.Model):
    part_id = models.CharField(max_length=20, unique=True)  # e.g. P001
    name = models.CharField(max_length=200)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True)
    compatible_vehicle = models.ForeignKey(
        Vehicle, on_delete=models.SET_NULL, null=True, blank=True
    )
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    reorder_level = models.PositiveIntegerField(default=20)  # minimum stock threshold
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.part_id} — {self.name}"