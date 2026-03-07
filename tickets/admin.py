from django.contrib import admin

from .models import Comment, Ticket, TicketLog


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("id", "subject", "category", "status", "priority", "assigned_to")
    list_filter = ("category", "status", "priority")
    search_fields = ("subject", "description")


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("id", "ticket", "author", "created_at")


@admin.register(TicketLog)
class TicketLogAdmin(admin.ModelAdmin):
    list_display = ("id", "ticket", "from_status", "to_status", "changed_at")
