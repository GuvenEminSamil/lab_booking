"""
URL configuration for lab_booking project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.routers import DefaultRouter

from equipment.views import EquipmentViewSet, EquipmentCategoryViewSet, equipment_list_view
from bookings.views import (
    BookingViewSet,
    book_equipment_view,
    my_bookings_view,
    cancel_booking_view,
    admin_bookings_view,
    update_booking_status_view,
)
from accounts.views import register_view, login_view, logout_view

router = DefaultRouter()
router.register(r'equipment', EquipmentViewSet, basename='equipment')
router.register(r'categories', EquipmentCategoryViewSet, basename='category')
router.register(r'bookings', BookingViewSet, basename='booking')

urlpatterns = [
    path('admin/', admin.site.urls),

    # API
    path('api/', include(router.urls)),
    path('api-auth/', include('rest_framework.urls')),

    # Frontend
    path('', equipment_list_view, name='equipment-list-view'),
    path('equipment/<int:pk>/book/', book_equipment_view, name='book-equipment'),
    path('bookings/mine/', my_bookings_view, name='my-bookings'),
    path('bookings/<int:pk>/cancel/', cancel_booking_view, name='cancel-booking'),
    path('bookings/manage/', admin_bookings_view, name='admin-bookings'),
    path('bookings/<int:pk>/status/', update_booking_status_view, name='update-booking-status'),

    # Auth
    path('accounts/login/', login_view, name='login'),
    path('accounts/logout/', logout_view, name='logout'),
    path('accounts/register/', register_view, name='register'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)