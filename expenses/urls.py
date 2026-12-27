from django.urls import path

from . import views


app_name = 'expenses'

urlpatterns = [
    path('expenses/', views.expenses, name='expenses'),
]
