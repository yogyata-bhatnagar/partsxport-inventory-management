from django.contrib import admin
from .models import Category, Vehicle, Part

@admin.register(Part)
class PartAdmin(admin.ModelAdmin):
    list_display = ['part_id', 'name', 'category', 'price', 'reorder_level']
    list_filter = ['category']
    search_fields = ['name', 'part_id']

admin.site.register(Category)
admin.site.register(Vehicle)