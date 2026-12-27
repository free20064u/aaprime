from django.urls import path

from .views import AccountLogoutView, EmailLoginView, register


app_name = 'accounts'

urlpatterns = [
    path('register/', register, name='register'),
    path('login/', EmailLoginView.as_view(), name='login'),
    path('logout/', AccountLogoutView.as_view(), name='logout'),
]
