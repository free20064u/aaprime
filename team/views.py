from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from common.audit import record_event
from common.context import page_context
from common.pagination import paginate
from common.permissions import full_access_required
from .forms import TeamMemberForm
from .models import TeamMember


@full_access_required
def users(request):
    """Display list of team members."""
    team_page = paginate(request, TeamMember.objects.select_related("user"))
    context = page_context('users')
    context.update({
        "team": team_page,
        "page_obj": team_page,
        "member_count": TeamMember.objects.count(),
        "owner_count": TeamMember.objects.filter(role=TeamMember.Role.OWNER).count(),
        "admin_count": TeamMember.objects.filter(role=TeamMember.Role.ADMIN).count(),
        "active_today_count": TeamMember.objects.filter(
            last_active_at__date=timezone.localdate()
        ).count(),
    })
    return render(request, 'team/users.html', context)


@full_access_required
def member_create(request):
    """Create a new team member."""
    form = TeamMemberForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            member = form.save(commit=False)
            _save_member_account(member, form, create=True)
        record_event(
            request,
            title="Team member added",
            detail=f"{member.name} · {member.role}",
            category="user",
            icon="bi-person-plus",
            tone=member.avatar_tone,
        )
        messages.success(request, f"{member.name} was added to the team.")
        return redirect("team:users")
    return render(request, "common/form_page.html", {
        **page_context("users"),
        "form": form,
        "form_title": "Add team member",
        "hide_header_action": True,
        "cancel_url": reverse("team:users"),
    })


@full_access_required
def member_edit(request, pk):
    """Edit a team member."""
    member = get_object_or_404(TeamMember, pk=pk)
    form = TeamMemberForm(request.POST or None, instance=member)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            member = form.save(commit=False)
            _save_member_account(member, form, create=member.user_id is None)
        record_event(
            request,
            title="Team member updated",
            detail=f"{member.name} · {member.role}",
            category="user",
            icon="bi-person-check",
            tone=member.avatar_tone,
        )
        messages.success(request, f"{member.name} was updated.")
        return redirect("team:users")
    return render(request, "common/form_page.html", {
        **page_context("users"),
        "form": form,
        "form_title": f"Edit {member.name}",
        "member": member,
        "hide_header_action": True,
        "cancel_url": reverse("team:users"),
    })


def _save_member_account(member, form, *, create):
    user_model = get_user_model()
    first_name, separator, last_name = member.name.partition(" ")
    if create:
        member.user = user_model.objects.create_user(
            email=member.email,
            password=form.cleaned_data["password1"],
            first_name=first_name,
            last_name=last_name if separator else "",
            is_active=member.is_active,
        )
    else:
        member.user.email = member.email
        member.user.first_name = first_name
        member.user.last_name = last_name if separator else ""
        member.user.is_active = member.is_active
        if form.cleaned_data.get("password1"):
            member.user.set_password(form.cleaned_data["password1"])
        member.user.save()
    member.save()
