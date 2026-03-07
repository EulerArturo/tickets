from django.urls import path

from . import views

app_name = "tickets"

urlpatterns = [
    path("", views.user_ticket_list, name="user_list"),
    path("tickets/new/", views.ticket_create, name="create"),
    path("tickets/<int:ticket_id>/", views.ticket_detail, name="detail"),
    path("tech/", views.tech_ticket_list, name="tech_list"),
    path("tech/<int:ticket_id>/", views.tech_ticket_update, name="tech_update"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("dashboard/export/csv/", views.dashboard_export_csv, name="dashboard_csv"),
]
