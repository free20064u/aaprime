from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse

from common.audit import record_event
from common.context import page_context
from .forms import (
    AccountPasswordChangeForm,
    PreferencesForm,
    ReceiptSettingsForm,
    ShopSettingsForm,
)
from .models import ShopSettings


@login_required
def settings(request):
    """Configure shop settings."""
    shop_settings, _ = ShopSettings.objects.get_or_create(pk=1)
    profile_form = ShopSettingsForm(instance=shop_settings)
    preferences_form = PreferencesForm(instance=shop_settings)
    receipt_form = ReceiptSettingsForm(instance=shop_settings)
    password_form = AccountPasswordChangeForm(request.user)

    if request.method == "POST":
        action = request.POST.get("action")
        forms_by_action = {
            "profile": (ShopSettingsForm(request.POST, instance=shop_settings), "Shop profile updated", "Shop profile saved."),
            "preferences": (PreferencesForm(request.POST, instance=shop_settings), "Preferences updated", "Preferences saved."),
            "receipt": (ReceiptSettingsForm(request.POST, instance=shop_settings), "Receipt settings updated", "Receipt settings saved."),
        }
        if action == "password":
            password_form = AccountPasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                record_event(
                    request,
                    title="Password changed",
                    detail=request.user.email,
                    category="settings",
                    icon="bi-shield-lock",
                    tone="purple",
                )
                messages.success(request, "Your password was changed.")
                return redirect_with_fragment("security")
        elif action in forms_by_action:
            active_form, event_title, success_message = forms_by_action[action]
            if active_form.is_valid():
                active_form.save()
                record_event(
                    request,
                    title=event_title,
                    detail=shop_settings.business_name,
                    category="settings",
                    icon="bi-gear",
                    tone="blue",
                )
                messages.success(request, success_message)
                return redirect_with_fragment("shop" if action == "profile" else action)
            if action == "profile":
                profile_form = active_form
            elif action == "preferences":
                preferences_form = active_form
            else:
                receipt_form = active_form
    context = page_context('settings')
    context.update({
        "profile_form": profile_form,
        "preferences_form": preferences_form,
        "receipt_form": receipt_form,
        "password_form": password_form,
        "shop_settings": shop_settings,
    })
    return render(request, 'shop_settings/settings.html', context)


def redirect_with_fragment(fragment):
    return redirect(f"{reverse('shop_settings:settings')}#{fragment}")
