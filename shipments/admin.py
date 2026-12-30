from django.contrib import admin
from .models import Shipment, ShipmentItem

class ShipmentItemInline(admin.TabularInline):
    model = ShipmentItem
    extra = 1

@admin.register(Shipment)
class ShipmentAdmin(admin.ModelAdmin):
    list_display = ['tracking_id', 'supplier', 'destination_store', 'status', 'created_at']
    list_filter = ['status']
    inlines = [ShipmentItemInline]