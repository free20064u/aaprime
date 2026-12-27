from django.urls import path

from . import views


app_name = 'audit_log'

urlpatterns = [
    path('audit/', views.audit, name='audit'),
]
