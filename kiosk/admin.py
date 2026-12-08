from django.contrib import admin

from .models import KioskCommand, KioskItem, KioskSession


def set_active_kiosk_item(modeladmin, request, queryset):
    queryset.update(active=True)


set_active_kiosk_item.short_description = "Gør valgte kiosk items aktive"


def set_inactive_kiosk_item(modeladmin, request, queryset):
    queryset.update(active=False)


set_inactive_kiosk_item.short_description = "Gør valgte kiosk items inaktive"


class KioskItemAdmin(admin.ModelAdmin):
    search_fields = ('name',)
    autocomplete_fields = ('hidden_on',)
    list_display = ('active', 'name', 'notes', 'ordering', 'created_at', 'start_datetime', 'end_datetime')
    list_filter = ('active',)
    list_display_links = ('active', 'name', 'notes', 'ordering', 'created_at', 'start_datetime', 'end_datetime')
    actions = [set_active_kiosk_item, set_inactive_kiosk_item]


class KioskCommandInline(admin.TabularInline):
    model = KioskCommand
    extra = 0
    fields = ('kind', 'url', 'duration', 'created_at')
    readonly_fields = ('created_at',)


class KioskSessionAdmin(admin.ModelAdmin):
    list_display = ('name', 'ip', 'user_agent', 'last_seen', 'created_at')
    search_fields = ('name', 'ip')
    readonly_fields = ('token', 'ip', 'user_agent', 'created_at', 'last_seen')
    inlines = [KioskCommandInline]


admin.site.register(KioskItem, KioskItemAdmin)
admin.site.register(KioskSession, KioskSessionAdmin)
