
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    StakeholderUser,
    CooperativeUnit,
    WarehouseLot,
    TelemetryReading,
    AnomalyEvent,
    AgentExecution,
)


@admin.register(StakeholderUser)
class StakeholderUserAdmin(UserAdmin):

    fieldsets = UserAdmin.fieldsets + (
        (
            "Souk profile",
            {
                "fields": (
                    "role",
                    "governorate",
                    "wallet_address",
                    "preferred_dialect",
                )
            },
        ),
    )

    list_display = (
        "username",
        "role",
        "governorate",
        "is_staff",
    )


@admin.register(AgentExecution)
class AgentExecutionAdmin(admin.ModelAdmin):

    list_display = (
        "thread_id",
        "owner",
        "governorate",
        "lot_code",
        "status",
        "reviewer",
        "review_approved",
        "created_at",
    )

    list_filter = (
        "status",
        "governorate",
        "review_approved",
        "created_at",
    )

    search_fields = (
        "thread_id",
        "lot_code",
        "owner__username",
        "reviewer__username",
    )

    readonly_fields = (
        "thread_id",
        "owner",
        "governorate",
        "lot_code",
        "status",
        "reviewer",
        "review_approved",
        "review_comment",
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)

    list_select_related = (
        "owner",
        "reviewer",
    )


admin.site.register(CooperativeUnit)
admin.site.register(WarehouseLot)
admin.site.register(TelemetryReading)
admin.site.register(AnomalyEvent)
