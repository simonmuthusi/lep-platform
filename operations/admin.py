from django.contrib import admin

from operations.models import AuditLog, BeneficiaryRecord


@admin.register(BeneficiaryRecord)
class BeneficiaryRecordAdmin(admin.ModelAdmin):
    """Configure the Django admin view for beneficiary records."""

    list_display = (
        "reference",
        "beneficiary_name",
        "country",
        "program",
        "status",
        "registered_at",
    )
    list_filter = ("country", "program", "status", "registered_at")
    search_fields = ("reference", "beneficiary_name", "district")
    readonly_fields = ("created_at", "updated_at")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("action", "country", "record", "actor", "created_at")
    list_filter = ("country", "action", "created_at")
    readonly_fields = (
        "id",
        "country",
        "record",
        "actor",
        "action",
        "changes",
        "created_at",
        "updated_at",
    )

    # Keep the Django hook signatures; these parameters are unused because
    # audit logs are always read-only.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
