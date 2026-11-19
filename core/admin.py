from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    StakeholderUser, CooperativeUnit, WarehouseLot,
    TelemetryReading, AnomalyEvent,
)


@admin.register(StakeholderUser)
class StakeholderUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Souk profile", {"fields": ("role", "governorate", "wallet_address", "preferred_dialect")}),
    )
    list_display = ("username", "role", "governorate", "is_staff")


admin.site.register(CooperativeUnit)
admin.site.register(WarehouseLot)
admin.site.register(TelemetryReading)
admin.site.register(AnomalyEvent)