from django.urls import path

from . import views


app_name = 'team'

urlpatterns = [
    path('users/', views.users, name='users'),
    path('users/add/', views.member_create, name='member_create'),
    path('users/<int:pk>/edit/', views.member_edit, name='member_edit'),
]
