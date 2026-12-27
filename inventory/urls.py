from django.urls import path

from . import views


app_name = 'inventory'

urlpatterns = [
    path('inventory/', views.inventory, name='inventory'),
    path('inventory/adjust-stock/', views.adjust_stock, name='adjust_stock'),
]
