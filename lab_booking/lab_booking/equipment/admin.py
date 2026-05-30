from django.contrib import admin
from .models import Equipment, EquipmentCategory

@admin.register(EquipmentCategory)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name']

@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'status', 'location', 'max_booking_hours']
    list_filter = ['status', 'category']
    search_fields = ['name', 'description']