from django.urls import path
from . import views

app_name = "onboarding"

urlpatterns = [
    # HR asset request dashboard
    path("", views.dashboard, name="dashboard"),
    path("add/", views.add_joinee, name="add_joinee"),
    path("export/", views.export_excel, name="export_excel"),

    # Employee record utilities
    path(
        "joinee/<int:joinee_id>/employee-code/",
        views.update_employee_code,
        name="update_employee_code",
    ),
    path(
        "joinee/<int:joinee_id>/",
        views.joinee_detail,
        name="joinee_detail",
    ),

    # HR creates the asset request; manager selects assets
    path(
        "joinee/<int:joinee_id>/joining-kit/create/",
        views.create_joining_kit_request,
        name="create_joining_kit_request",
    ),
    path(
        "joining-kit/manager/",
        views.manager_joining_kit_dashboard,
        name="manager_joining_kit_dashboard",
    ),
    path(
        "joining-kit/<int:request_id>/",
        views.joining_kit_detail,
        name="joining_kit_detail",
    ),

    path(
        "joining-kit/<int:request_id>/create-tickets/",
        views.create_joining_kit_tickets_view,
        name="create_joining_kit_tickets",
    ),
    
    path(
        "joining-kit/<int:request_id>/refresh-ticket-status/",
        views.refresh_joining_kit_ticket_status,
        name="refresh_joining_kit_ticket_status",
    ),
    path(
        "joining-kit/<int:request_id>/submit/",
        views.submit_joining_kit_request,
        name="submit_joining_kit_request",
    ),
    path(
        "document/<int:document_id>/update/",
        views.update_document,
        name="update_document",
    ),
    path(
        "joining-kit/<int:request_id>/resend-email/",
        views.resend_joining_kit_email,
        name="resend_joining_kit_email",
    ),
]