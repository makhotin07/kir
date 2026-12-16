from django.contrib import admin

from .models import Barber, Booking, Service

admin.site.site_header = "БРУТ · Управление барбершопом"
admin.site.site_title = "БРУТ · Администрирование"
admin.site.index_title = "Записи и справочники"
admin.site.site_url = "/"


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("date", "time", "barber", "service", "name", "phone", "status")
    list_filter = ("status", "barber", "service", "date")
    search_fields = ("name", "phone")
    readonly_fields = ("created_at", "duration")
    date_hierarchy = "date"


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("name", "price", "duration", "position", "active")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Barber)
class BarberAdmin(admin.ModelAdmin):
    list_display = ("name", "specialty", "active")
    prepopulated_fields = {"slug": ("name",)}
