from django.contrib import admin
from .models import Client, CaseNote


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("client_id", "first_name", "last_name", "created_at")
    search_fields = ("client_id", "first_name", "last_name")
    exclude = ("assigned_caseworker",)  # not needed in admin


@admin.register(CaseNote)
class CaseNoteAdmin(admin.ModelAdmin):
    list_display = ("interaction_type", "client", "created_by", "created_at")
    search_fields = ("content", "client__first_name", "client__last_name")
    list_filter = ("interaction_type",)

    def save_model(self, request, obj, form, change):
        if not obj.created_by_id:
            obj.created_by = request.user  # auto-assign the logged-in caseworker
        super().save_model(request, obj, form, change)
