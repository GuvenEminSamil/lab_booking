from rest_framework import serializers
from .models import Equipment, EquipmentCategory

class EquipmentCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = EquipmentCategory
        fields = ['id', 'name', 'description']

class EquipmentSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    is_available = serializers.SerializerMethodField()

    class Meta:
        model = Equipment
        fields = [
            'id', 'name', 'category', 'category_name',
            'description', 'photo', 'status', 'location',
            'max_booking_hours', 'requires_admin_approval',
            'is_available', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_is_available(self, obj):
        return obj.is_available()