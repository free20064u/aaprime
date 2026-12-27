from django.urls import path

from . import views


app_name = 'credit'

urlpatterns = [
    path('credit/', views.credit, name='credit'),
    path('credit/customers/add/', views.customer_create, name='customer_create'),
    path('credit/customers/<int:pk>/', views.customer_credit_detail, name='customer_credit_detail'),
    path('credit/<int:pk>/payment/', views.record_payment, name='record_payment'),
]
