from django.urls import path

from . import views


app_name = 'products'

urlpatterns = [
    path('products/', views.products, name='products'),
    path('products/categories/', views.categories, name='categories'),
    path('products/add/', views.product_create, name='create'),
    path('products/<int:pk>/edit/', views.product_edit, name='edit'),
]
