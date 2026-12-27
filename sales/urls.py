from django.urls import path

from . import views


app_name = 'sales'

urlpatterns = [
    path('pos/', views.pos, name='pos'),
    path('receipts/', views.receipts_list, name='receipts_list'),
    path('receipt/<str:reference>/', views.receipt_detail, name='receipt_detail'),
]
