from django.contrib import admin
from .models import Booking

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['user', 'equipment', 'start_time', 'end_time', 'status', 'created_at']
    list_filter = ['status', 'equipment__category']
    search_fields = ['user__username', 'equipment__name']
    readonly_fields = ['created_at', 'updated_at', 'reminder_sent']