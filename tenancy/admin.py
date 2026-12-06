from django.contrib import admin

from tenancy.models import Country, CountryConfiguration, Program


class CountryConfigurationInline(admin.StackedInline):
    """Display country configuration within the country admin form."""

    model = CountryConfiguration
    extra = 0


@admin.register(Country)
class CountryAdmin(admin.ModelAdmin):
    """Configure the Django admin interface for countries."""

    list_display = ("name", "code", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "code")
    inlines = (CountryConfigurationInline,)


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    """Configure the Django admin interface for programs."""

    list_display = ("name", "code", "country", "is_active")
    list_filter = ("country", "is_active")
    search_fields = ("name", "code")
