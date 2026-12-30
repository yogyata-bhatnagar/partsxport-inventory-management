from django.contrib import admin
from .models import Store, StoreInventory, ReorderAlert

admin.site.register(Store)
admin.site.register(StoreInventory)

@admin.register(ReorderAlert)
class ReorderAlertAdmin(admin.ModelAdmin):
    list_display = ['store', 'part', 'urgency', 'status', 'created_at']
    list_filter = ['urgency', 'status']