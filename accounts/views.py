from django.contrib import messages
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.urls import reverse

from common.permissions import ROLE_SALESPERSON, get_user_role
from .forms import EmailAuthenticationForm, RegistrationForm


def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard:dashboard')

    form = RegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Your account is ready. Sign in with your email address.')
        return redirect('accounts:login')
    return render(request, 'accounts/register.html', {'form': form})


class EmailLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = EmailAuthenticationForm
    redirect_authenticated_user = True

    def get_success_url(self):
        if get_user_role(self.request.user) == ROLE_SALESPERSON:
            return reverse("sales:pos")
        return super().get_success_url()


class AccountLogoutView(LogoutView):
    next_page = 'accounts:login'
