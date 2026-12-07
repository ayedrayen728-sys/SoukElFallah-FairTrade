from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import render, redirect

from .models import (
    StakeholderUser,
    CooperativeUnit,
    WarehouseLot,
    AnomalyEvent,
    OnChainZKReceipt,
    AgentExecution,
)


def frontend_login(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect("dashboard")

        messages.error(request, "Identifiants incorrects. Réessayez.")

    return render(request, "core/login.html")


@login_required(login_url="frontend_login")
def frontend_logout(request):
    logout(request)
    return redirect("frontend_login")


@login_required(login_url="frontend_login")
def dashboard(request):
    user = request.user

    if user.role == StakeholderUser.Role.NATIONAL_ADMIN:
        lots = WarehouseLot.objects.all()
        cooperatives = CooperativeUnit.objects.all()
        users = StakeholderUser.objects.all()
        anomalies = AnomalyEvent.objects.all()
        receipts = OnChainZKReceipt.objects.all()
        executions = AgentExecution.objects.all()

    elif user.role == StakeholderUser.Role.REGIONAL_AUDITOR:
        lots = WarehouseLot.objects.filter(
            coop__governorate=user.governorate
        )
        cooperatives = CooperativeUnit.objects.filter(
            governorate=user.governorate
        )
        users = StakeholderUser.objects.filter(
            governorate=user.governorate
        )
        anomalies = AnomalyEvent.objects.filter(
            lot__coop__governorate=user.governorate
        )
        receipts = OnChainZKReceipt.objects.filter(
            submitted_by__governorate=user.governorate
        )
        executions = AgentExecution.objects.filter(
            governorate=user.governorate
        )

    else:
        lots = WarehouseLot.objects.filter(owner=user)
        cooperatives = CooperativeUnit.objects.filter(
            lots__owner=user
        ).distinct()
        users = StakeholderUser.objects.filter(pk=user.pk)
        anomalies = AnomalyEvent.objects.filter(lot__owner=user)
        receipts = OnChainZKReceipt.objects.filter(submitted_by=user)
        executions = AgentExecution.objects.filter(owner=user)

    context = {
        "total_lots": lots.count(),
        "total_cooperatives": cooperatives.count(),
        "total_users": users.count(),
        "total_anomalies": anomalies.count(),
        "critical_anomalies": anomalies.filter(
            severity=AnomalyEvent.Severity.CRITICAL
        ).count(),
        "total_quantity": lots.aggregate(
            total=Sum("quantity_kg")
        )["total"] or 0,
        "total_receipts": receipts.count(),
        "total_executions": executions.count(),
        "recent_anomalies": anomalies.select_related(
            "lot"
        ).order_by("-detected_at")[:5],
        "recent_lots": lots.select_related(
            "coop"
        ).order_by("-pk")[:5],
    }

    return render(request, "core/dashboard.html", context)
