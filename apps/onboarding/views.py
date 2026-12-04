from django.utils import timezone
from .models import JoiningKitRequest
from django.contrib import messages
from apps.onboarding.services.notifications import send_asset_form_email
from datetime import datetime
from io import BytesIO
from ai.tools.ticketing.ticketing_tool import TicketingTool
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import HttpResponse, request
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.shortcuts import redirect, render
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from apps.onboarding.services.joining_kit_tickets import (
    build_ticket_previews,
    create_joining_kit_tickets,
)
from .models import (
    DocumentType,
    Joinee,
    JoineeDocument,
    JoiningKitRequest,
    JoiningKitTicket,
)

HR_EMAIL = "niranshu.mittal@vishakha.com"
MANAGER_EMAIL = "abhishek.chuiya@vishakha.com"


def is_hr_user(user):
    return (
        user.is_authenticated
        and user.is_active
        and user.is_staff
        and user.email.strip().lower() == HR_EMAIL
    )


def is_joining_kit_manager(user):
    return (
        user.is_authenticated
        and user.is_active
        and user.email.strip().lower() == MANAGER_EMAIL
    )


def require_hr(user):
    if not is_hr_user(user):
        raise PermissionDenied(
            "Only the authorized HR user can perform this action."
        )


def require_assigned_manager(user, joining_kit_request):
    if not is_joining_kit_manager(user):
        raise PermissionDenied(
            "You are not authorized to access manager requests."
        )

    if (
        joining_kit_request.manager_email.strip().lower()
        != user.email.strip().lower()
    ):
        raise PermissionDenied(
            "This Joining Kit request is not assigned to you."
        )


@login_required
def dashboard(request):
    """HR dashboard for employee records and asset requests."""
    if is_joining_kit_manager(request.user):
        return redirect("onboarding:manager_joining_kit_dashboard")

    require_hr(request.user)

    joinees = list(Joinee.objects.all().order_by("-created_at"))

    total = len(joinees)
    requests_sent = 0
    awaiting_manager = 0
    submitted = 0

    for joinee in joinees:
        latest_request = (
            joinee.joining_kit_requests
            .order_by("-created_at")
            .first()
        )
        joinee.latest_kit_request = latest_request

        if latest_request:
            requests_sent += 1

            if latest_request.status == "pending":
                awaiting_manager += 1

            if latest_request.status in ("submitted", "in_progress"):
                submitted += 1

    return render(
        request,
        "onboarding/dashboard.html",
        {
            "joinees": joinees,
            "total": total,
            "requests_sent": requests_sent,
            "awaiting_manager": awaiting_manager,
            "submitted": submitted,
        },
    )

@login_required
@require_POST
def add_joinee(request):
    require_hr(request.user)

    full_name = request.POST.get("full_name", "").strip()
    if not full_name:
        return HttpResponse("Employee name is required.", status=400)

    employee_code = request.POST.get("employee_code", "").strip()

    if employee_code and Joinee.objects.filter(
        employee_code=employee_code
    ).exists():
        return HttpResponse(
            "This Employee Code is already assigned to another employee.",
            status=400,
        )

    joining_date = request.POST.get("joining_date") or None
    if joining_date:
        try:
            datetime.strptime(joining_date, "%Y-%m-%d")
        except ValueError:
            return HttpResponse("Invalid joining date.", status=400)

    Joinee.objects.create(
        full_name=full_name,
        employee_code=employee_code,
        personal_email=request.POST.get("personal_email", "").strip(),
        phone=request.POST.get("phone", "").strip(),
        designation=request.POST.get("designation", "").strip(),
        level=request.POST.get("level", "").strip().upper(),
        grade=request.POST.get("grade", "").strip().upper(),
        department=request.POST.get("department", "").strip(),
        plant_location=request.POST.get("plant_location", "").strip(),
        joining_date=joining_date,
        status=(
            "employee_code_generated"
            if employee_code
            else "pre_joining"
        ),
        created_by=request.user,
    )

    return redirect("onboarding:dashboard")



@login_required
@require_POST
def update_employee_code(request, joinee_id):
    require_hr(request.user)

    joinee = get_object_or_404(Joinee, pk=joinee_id)
    employee_code = request.POST.get("employee_code", "").strip()

    if not employee_code:
        return HttpResponse("Employee Code is required.", status=400)

    duplicate = Joinee.objects.filter(
        employee_code=employee_code
    ).exclude(pk=joinee.pk).exists()

    if duplicate:
        return HttpResponse(
            "This Employee Code is already assigned to another employee.",
            status=400,
        )

    joinee.employee_code = employee_code
    joinee.status = "employee_code_generated"
    joinee.save(update_fields=["employee_code", "status", "updated_at"])

    return redirect("onboarding:dashboard")

@login_required
def joinee_detail(request, joinee_id):
    joinee = get_object_or_404(Joinee, pk=joinee_id)

    prepare_joinee(joinee)

    documents = list(
        joinee.documents.select_related(
            "document_type",
            "updated_by",
        ).all()
    )

    applicable_documents = [
        doc for doc in documents
        if doc.status != "not_required"
    ]
    completed_documents = sum(
        doc.status == "verified"
        for doc in applicable_documents
    )
    total_documents = len(applicable_documents)

    progress = (
        round(completed_documents * 100 / total_documents)
        if total_documents
        else 0
    )

    return render(
        request,
        "onboarding/joinee_detail.html",
        {
            "joinee": joinee,
            "documents": documents,
            "document_status_choices": JoineeDocument.STATUS_CHOICES,
            "total_documents": total_documents,
            "completed_documents": completed_documents,
            "progress": progress,
        },
    )


@login_required
def export_excel(request):
    seed_default_documents()

    joinees = list(
        Joinee.objects.prefetch_related(
            "documents__document_type"
        ).all()
    )

    for joinee in joinees:
        prepare_joinee(joinee)

    workbook = Workbook()
    summary = workbook.active
    summary.title = "Pre-Joining Tracker"

    summary.append([
        "Onboarding Reference",
        "Full Name",
        "Personal Email",
        "Phone",
        "Designation",
        "Department",
        "Plant / Location",
        "Joining Date",
        "Employee Code",
        "Overall Status",
        "Created At",
    ])

    details = workbook.create_sheet("Document Statuses")
    details.append([
        "Onboarding Reference",
        "Full Name",
        "Employee Code",
        "Document Category",
        "Document Name",
        "Document Status",
        "Remarks",
        "Last Updated",
    ])

    for joinee in joinees:
        summary.append([
            str(joinee.onboarding_reference),
            joinee.full_name,
            joinee.personal_email,
            joinee.phone,
            joinee.designation,
            joinee.department,
            joinee.plant_location,
            joinee.joining_date.isoformat()
            if joinee.joining_date else "",
            joinee.employee_code,
            joinee.get_status_display(),
            joinee.created_at.strftime("%Y-%m-%d %H:%M"),
        ])

        for doc in joinee.documents.all():
            details.append([
                str(joinee.onboarding_reference),
                joinee.full_name,
                joinee.employee_code,
                doc.document_type.get_category_display(),
                doc.document_type.name,
                doc.get_status_display(),
                doc.remarks,
                doc.updated_at.strftime("%Y-%m-%d %H:%M"),
            ])

    for sheet in workbook.worksheets:
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions

        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(
                fill_type="solid",
                fgColor="17365D",
            )

        for column_cells in sheet.columns:
            max_length = max(
                len(str(cell.value or ""))
                for cell in column_cells
            )
            sheet.column_dimensions[
                get_column_letter(column_cells[0].column)
            ].width = min(max(max_length + 2, 14), 38)

    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    response = HttpResponse(
        output.getvalue(),
        content_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
    )
    response["Content-Disposition"] = (
        'attachment; filename="Vishakha_PreJoining_Tracker.xlsx"'
    )
    return response

ASSET_OPTIONS = [
    ("laptop", "Laptop"),
    ("desktop", "Desktop Computer"),
    ("monitor", "Monitor"),
    ("keyboard_mouse", "Keyboard and Mouse"),
    ("headset", "Headset"),
    ("mobile", "Mobile Phone"),
    ("sim", "SIM Card"),
    ("tablet", "Tablet"),
    ("email", "Email Account"),
    ("sap", "ERP / SAP Access"),
    ("peoplestrong", "PeopleStrong Access"),
    ("software", "Software / Licences"),
    ("access_card", "Access Card"),
    ("safety_shoes", "Safety Shoes"),
    ("helmet", "Safety Helmet"),
    ("safety_glasses", "Safety Glasses"),
    ("uniform", "Uniform"),
    ("other_ppe", "Other PPE / Safety Kit"),
    ("desk_chair", "Office Desk and Chair"),
    ("tools", "Job-Specific Tools"),
    ("other", "Other Asset"),
]
# Department-specific computer eligibility.
# "yes" means recommend a laptop by default.
# "no" means do not preselect a computer.
# "need_base" means the manager must decide.

DEPARTMENT_COMPUTER_RULES = {
    "ADMINISTRATION": "yes",
    "ENVIRONMENT HEALTH & SAFETY": "need_base",
    "ANODIZING": "no",
    "ASSEMBLY": "no",
    "PROCESS AUDIT": "yes",
    "BUSINESS DEVELOPMENT": "yes",
    "BUSINESS / OPERATIONAL EXCELLENCE": "yes",
    "CIVIL": "no",
    "CONVERTING": "no",
    "CORPORATE AFFAIRS": "yes",
    "CORPORATE COMMUNICATION": "yes",
    "HUMAN RESOURCE": "yes",
    "INFORMATION TECHNOLOGY": "yes",
    "CORPORATE PROCUREMENT": "yes",
    "TRAVEL DESK": "yes",
    "DATA ANALYTICS": "yes",
    "DEEP PROCESS": "no",
    "DESIGN": "yes",
    "DIRECTOR'S OFFICE": "yes",
    "DISPATCH": "need_base",
    "ENGINEERING": "no",
    "EXIM": "yes",
    "EXTRUSION": "no",
    "FINANCE/ACCOUNTS": "yes",
    "FURNACE/FOUNDRY": "no",
    "GRAPHICS": "yes",
    "LAMINATION": "no",
    "LEGAL": "yes",
    "LOGISTIC": "yes",
    "MACHINE SHOP": "no",
    "MANAGEMENT AUDIT/ASSURANCE SERVICES": "yes",
    "MOULDING": "no",
    "MR & DOCUMENTATION": "yes",
    "NEW PRODUCT DEVELOPMENT": "yes",
    "OPERATIONS": "yes",
    "PE": "no",
    "PLANNING/STRATEGY": "yes",
    "EXPORT": "yes",
    "POUCH": "no",
    "PRINTING": "no",
    "PROCUREMENT": "yes",
    "PRODUCTION": "no",
    "PRODUCTION PLANNING & CONTROL": "yes",
    "PROJECT PLANNING & CONTROL": "yes",
    "PROJECTS": "no",
    "SUPPLY CHAIN MANAGEMENT": "need_base",
    "PROJECTS CIVIL & STRUCTURE": "need_base",
    "QUALITY CONTROL": "no",
    "PVC": "no",
    "QAME": "no",
    "RECYCLING": "no",
    "RESEARCH DEVELOPMENT": "yes",
    "REWINDING": "no",
    "RM PROCUREMENT": "yes",
    "ROLLED GLASS": "no",
    "SALES & MARKETING": "yes",
    "SAND": "no",
    "SECRETARIAL": "yes",
    "SECURITY": "no",
    "SLITTING": "no",
    "STORES": "need_base",
    "TOOL ROOM": "no",
}


def get_recommended_assets(joinee):
    """
    Return default asset keys for a joinee.
    These are recommendations only; the manager may change them.
    """
    level = (joinee.level or "").strip().upper()
    grade = (joinee.grade or "").strip().upper()
    department = " ".join(
        (joinee.department or "").upper().replace("\u00a0", " ").split()
    )

    computer_rule = DEPARTMENT_COMPUTER_RULES.get(
        department,
        "need_base",
    )

    recommended = []

    # L2, L3 and L4-D1 have standard laptop and email defaults.
    if level in ("L2", "L3") or (
        level == "L4" and grade == "D1"
    ):
        recommended.extend(["laptop", "email"])

    # L4-D2/D3 and all L5/L6 use department computer rules.
    elif (
        (level == "L4" and grade in ("D2", "D3"))
        or level in ("L5", "L6")
    ):
        if computer_rule == "yes":
            recommended.append("laptop")

        # Email is only auto-recommended for Support departments
        # in L5/L6; production email exceptions are not specified yet.
        if level == "L4" or (
            level in ("L5", "L6")
            and computer_rule == "yes"
        ):
            recommended.append("email")

    # Do not preselect desktop alongside laptop.
    # Manager can still select Desktop or any other available asset.
    return recommended


# ---- add near the other imports at the top of apps/onboarding/views.py ----
from django.contrib import messages
from apps.onboarding.services.notifications import send_asset_form_email


# ---- REPLACE the existing create_joining_kit_request function ----
@login_required
@require_POST
def create_joining_kit_request(request, joinee_id):
    require_hr(request.user)

    # The user must explicitly select the Joining Kit trigger.
    if request.POST.get("trigger_joining_kit") != "yes":
        raise PermissionDenied(
            "The Joining Kit trigger was not selected."
        )

    joinee = get_object_or_404(Joinee, pk=joinee_id)

    if not joinee.employee_code.strip():
        return HttpResponse(
            "Generate and save the employee code before creating "
            "a Joining Kit request.",
            status=400,
        )

    existing_request = JoiningKitRequest.objects.filter(
        joinee=joinee,
        status__in=["pending", "submitted", "in_progress"],
    ).first()

    if existing_request:
        return redirect(
            "onboarding:joining_kit_detail",
            request_id=existing_request.pk,
        )

    joining_kit_request = JoiningKitRequest.objects.create(
        joinee=joinee,
        manager_email=MANAGER_EMAIL,
        status="pending",
        requested_by=request.user,
    )

    _email_manager(request, joining_kit_request)

    return redirect(
        "onboarding:joining_kit_detail",
        request_id=joining_kit_request.pk,
    )



# ---- ADD these two new functions (anywhere below the one above) ----
def _email_manager(request, joining_kit_request):
    labels = dict(ASSET_OPTIONS)
    recommended_labels = [
        labels.get(key, key)
        for key in get_recommended_assets(joining_kit_request.joinee)
    ]

    if send_asset_form_email(request, joining_kit_request, recommended_labels):
        messages.success(
            request,
            f"Asset form sent. An email was sent to "
            f"{joining_kit_request.manager_email}.",
        )
    else:
        messages.warning(
            request,
            "Asset form created, but the email to the manager could not "
            "be sent. Check the email settings, then use 'Resend email'.",
        )


@login_required
@require_POST
def resend_joining_kit_email(request, request_id):
    require_hr(request.user)

    joining_kit_request = get_object_or_404(
        JoiningKitRequest.objects.select_related("joinee"),
        pk=request_id,
    )

    if joining_kit_request.status != "pending":
        messages.info(request, "This request is already submitted.")
    else:
        _email_manager(request, joining_kit_request)

    return redirect(
        "onboarding:joining_kit_detail",
        request_id=joining_kit_request.pk,
    )

@login_required
def manager_joining_kit_dashboard(request):
    if not is_joining_kit_manager(request.user):
        raise PermissionDenied(
            "Only the assigned Joining Kit manager can access this dashboard."
        )

    joining_kit_requests = (
        JoiningKitRequest.objects
        .filter(manager_email__iexact=request.user.email)
        .select_related("joinee", "requested_by")
        .order_by("-created_at")
    )

    return render(
        request,
        "onboarding/manager_joining_kit_dashboard.html",
        {
            "joining_kit_requests": joining_kit_requests,
        },
    )



@login_required
def joining_kit_detail(request, request_id):
    from django.contrib import messages

    joining_kit_request = get_object_or_404(
        JoiningKitRequest.objects.select_related(
            "joinee",
            "requested_by",
        ).prefetch_related("generated_tickets"),
        pk=request_id,
    )

    is_manager = is_joining_kit_manager(request.user)
    is_hr = is_hr_user(request.user)

    if not (is_manager or is_hr):
        raise PermissionDenied(
            "You are not authorized to access this request."
        )

    if is_manager:
        require_assigned_manager(request.user, joining_kit_request)

    if request.method == "POST":
        if not is_manager:
            raise PermissionDenied(
                "Only the assigned manager can submit asset selections."
            )

        if joining_kit_request.status != "pending":
            messages.info(
                request,
                "The asset request has already been submitted.",
            )
            return redirect(
                "onboarding:joining_kit_detail",
                request_id=joining_kit_request.pk,
            )

        selected_assets = request.POST.getlist("selected_assets")
        valid_asset_values = {
            value for value, label in ASSET_OPTIONS
        }

        selected_assets = list(dict.fromkeys(
            asset.strip()
            for asset in selected_assets
            if asset.strip() in valid_asset_values
        ))

        if not selected_assets:
            messages.error(
                request,
                "Please select at least one asset before submitting.",
            )
            return redirect(
                "onboarding:joining_kit_detail",
                request_id=joining_kit_request.pk,
            )

        joining_kit_request.selected_assets = selected_assets
        joining_kit_request.required_by = (
            request.POST.get(
                "required_by",
                "Before joining date",
            ).strip()[:100]
            or "Before joining date"
        )
        joining_kit_request.notes = (
            request.POST.get("notes", "").strip()[:2000]
        )
        # joining_kit_request.status = "submitted"
        # joining_kit_request.manager_submitted_at = timezone.now()

        joining_kit_request.save(
            update_fields=[
                "selected_assets",
                "required_by",
                "notes",
                # "status",
                # "manager_submitted_at",
                "updated_at",
            ]
        )

        messages.success(
            request,
            "Assets submitted successfully. You can now review "
            "the SEP ticket details before creating tickets.",
        )

        return redirect(
            "onboarding:joining_kit_detail",
            request_id=joining_kit_request.pk,
        )

    generated_tickets = list(
        joining_kit_request.generated_tickets.all().order_by("id")
    )
    all_tickets_created = (
    bool(joining_kit_request.selected_assets)
    and len(generated_tickets) == len(
        joining_kit_request.selected_assets
    )
    and all(
        ticket.creation_status == "created"
        for ticket in generated_tickets
    )
)

    # can_create_tickets = (
    #     is_manager
    #     and joining_kit_request.status in ("submitted", "in_progress")
    #     and bool(joining_kit_request.selected_assets)
    #     and (
    #         not generated_tickets
    #         or any(
    #             ticket.creation_status in ("pending", "failed")
    #             for ticket in generated_tickets
    #         )
    #     )
    # )
    
    can_create_tickets = (
        is_manager
        and joining_kit_request.status == "pending"
        and bool(joining_kit_request.selected_assets)
        and (
            not generated_tickets
            or any(
                ticket.creation_status in ("pending", "failed")
                for ticket in generated_tickets
            )
        )
    )


    return render(
        request,
        "onboarding/joining_kit_detail.html",
        {
            "joining_kit_request": joining_kit_request,
            "asset_options": ASSET_OPTIONS,
            "recommended_assets": get_recommended_assets(
                joining_kit_request.joinee
            ),
            # "can_edit": (
            #     is_manager
            #     and joining_kit_request.status == "pending"
            # ),
            "can_edit": (
                is_manager
                and joining_kit_request.status == "pending"
                and not joining_kit_request.selected_assets
            ),
            "is_hr_view": is_hr,
            "generated_tickets": generated_tickets,
            "can_create_tickets": can_create_tickets,
            "all_tickets_created": all_tickets_created,
        },
    )


# @login_required
# def create_joining_kit_tickets_view(request, request_id):
#     """
#     GET: show editable ticket review cards on the same Joining Kit page.
#     POST: validate reviewed fields and create SEP tickets.
#     """
#     from django.contrib import messages

#     joining_kit_request = get_object_or_404(
#         JoiningKitRequest.objects.select_related(
#             "joinee",
#             "requested_by",
#         ).prefetch_related("generated_tickets"),
#         pk=request_id,
#     )

#     require_assigned_manager(request.user, joining_kit_request)

#     # if joining_kit_request.status not in ("submitted", "in_progress"):
#     if joining_kit_request.status != "pending":
#         raise PermissionDenied(
#             "Complete the asset selection before reviewing tickets."
#         )

#     if not joining_kit_request.selected_assets:
#         messages.error(
#             request,
#             "No selected assets were found for this request.",
#         )
#         return redirect(
#             "onboarding:joining_kit_detail",
#             request_id=joining_kit_request.pk,
#         )

#     previews = build_ticket_previews(joining_kit_request)

#     if request.method == "GET":
#         return render(
#             request,
#             "onboarding/joining_kit_detail.html",
#             {
#                 "joining_kit_request": joining_kit_request,
#                 "asset_options": ASSET_OPTIONS,
#                 "recommended_assets": get_recommended_assets(
#                     joining_kit_request.joinee
#                 ),
#                 "can_edit": False,
#                 "is_hr_view": False,
#                 "generated_tickets": list(
#                     joining_kit_request.generated_tickets.all()
#                 ),
#                 "can_create_tickets": True,
#                 "show_ticket_review": True,
#                 "ticket_previews": previews,
#             },
#         )

#     if request.method != "POST":
#         return HttpResponse(status=405)

#     # Build the submitted, editable fields per asset.
#     ticket_overrides = {}

#     required_fields = (
#         "department",
#         "category",
#         "subcategory",
#         "description",
#         "location",
#         "priority",
#         "request_type",
#         "target_date",
#         "business_justification",
#     )

#     for preview in previews:
#         asset_key = preview["asset_key"]

#         # A successful ticket must never be recreated or edited here.
#         if preview["already_created"]:
#             continue

#         ticket_overrides[asset_key] = {
#             field: request.POST.get(
#                 f"{asset_key}__{field}", ""
#             ).strip()
#             for field in required_fields
#         }

#         missing = [
#             field.replace("_", " ").title()
#             for field in required_fields[:7]
#             if not ticket_overrides[asset_key].get(field)
#         ]

#         if missing:
#             messages.error(
#                 request,
#                 f"{preview['asset_label']}: complete "
#                 + ", ".join(missing)
#                 + " before confirming.",
#             )

#             # Preserve the manager's edited values when showing the form again.
#             for preview in previews:
#                 preview.update(
#                     ticket_overrides.get(preview["asset_key"], {})
#                 )

#             return render(
#                 request,
#                 "onboarding/joining_kit_detail.html",
#                 {
#                     "joining_kit_request": joining_kit_request,
#                     "asset_options": ASSET_OPTIONS,
#                     "recommended_assets": get_recommended_assets(
#                         joining_kit_request.joinee
#                     ),
#                     "can_edit": False,
#                     "is_hr_view": False,
#                     "generated_tickets": list(
#                         joining_kit_request.generated_tickets.all()
#                     ),
#                     "can_create_tickets": True,
#                     "show_ticket_review": True,
#                     "ticket_previews": previews,
#                     "submitted_ticket_overrides": ticket_overrides,
#                 },
#                 status=400,
#             )

#     try:
#         ticket_results = create_joining_kit_tickets(
#             joining_kit_request,
#             ticket_overrides=ticket_overrides,
#         )

#         created_count = sum(
#             ticket.creation_status == "created"
#             for ticket in ticket_results
#         )

#         failed_count = sum(
#             ticket.creation_status == "failed"
#             for ticket in ticket_results
#         )

#         pending_count = sum(
#             ticket.creation_status in ("pending", "creating")
#             for ticket in ticket_results
#         )

#         # if created_count:
#         #     joining_kit_request.status = "in_progress"
#         #     joining_kit_request.save(
#         #         update_fields=["status", "updated_at"]
#         #     )

#         if failed_count or pending_count:
#             messages.warning(
#                 request,
#                 f"Ticket processing finished: {created_count} created, "
#                 f"{failed_count} failed, {pending_count} pending or "
#                 "requiring investigation. Check ticket statuses before "
#                 "retrying.",
#             )
#         else:
#             messages.success(
#                 request,
#                 f"Successfully created/recorded {created_count} "
#                 "Service Excellence ticket(s).",
#             )

#     except Exception:
#         messages.error(
#             request,
#             "Ticket creation could not be completed. Check the server "
#             "logs and ticket statuses before retrying.",
#         )

#     return redirect(
#         "onboarding:joining_kit_detail",
#         request_id=joining_kit_request.pk,
#     )

@login_required
def create_joining_kit_tickets_view(request, request_id):
    """
    GET: show editable ticket review cards on the same Joining Kit page.
    POST: validate reviewed fields and create SEP tickets.
    """
    from django.contrib import messages
    from apps.onboarding.services.joining_kit_tickets import (
        CONTACT_REQUIRED_DEPARTMENTS,
        URGENCY_OPTIONS,
    )

    joining_kit_request = get_object_or_404(
        JoiningKitRequest.objects.select_related(
            "joinee",
            "requested_by",
        ).prefetch_related("generated_tickets"),
        pk=request_id,
    )

    require_assigned_manager(request.user, joining_kit_request)

    if joining_kit_request.status != "pending":
        raise PermissionDenied(
            "Complete the asset selection before reviewing tickets."
        )

    if not joining_kit_request.selected_assets:
        messages.error(
            request,
            "No selected assets were found for this request.",
        )
        return redirect(
            "onboarding:joining_kit_detail",
            request_id=joining_kit_request.pk,
        )

    previews = build_ticket_previews(joining_kit_request)

    def render_review(contact_email, contact_phone, status=200, overrides=None):
        return render(
            request,
            "onboarding/joining_kit_detail.html",
            {
                "joining_kit_request": joining_kit_request,
                "asset_options": ASSET_OPTIONS,
                "recommended_assets": get_recommended_assets(
                    joining_kit_request.joinee
                ),
                "can_edit": False,
                "is_hr_view": False,
                "generated_tickets": list(
                    joining_kit_request.generated_tickets.all()
                ),
                "can_create_tickets": True,
                "show_ticket_review": True,
                "ticket_previews": previews,
                "submitted_ticket_overrides": overrides or {},
                "contact_email": contact_email,
                "contact_phone": contact_phone,
                "urgency_options": URGENCY_OPTIONS,
                "needs_contact": any(
                    p["needs_contact"] and not p["already_created"]
                    for p in previews
                ),
            },
            status=status,
        )

    if request.method == "GET":
        return render_review(
            contact_email=joining_kit_request.manager_email,
            contact_phone="",
        )

    if request.method != "POST":
        return HttpResponse(status=405)

    # One contact email / phone for the whole request (sent to SEP as
    # Mail_Id and Phone_Number on IT tickets).
    contact_email = request.POST.get("contact_email", "").strip()
    contact_phone = request.POST.get("contact_phone", "").strip()

    ticket_overrides = {}

    required_fields = (
        "department",
        "category",
        "subcategory",
        "description",
        "location",
        "priority",
        "request_type",
        "target_date",
        "business_justification",
        "urgency",
    )

    errors = []

    for preview in previews:
        asset_key = preview["asset_key"]

        # A successful ticket must never be recreated or edited here.
        if preview["already_created"]:
            continue

        override = {
            field: request.POST.get(
                f"{asset_key}__{field}", ""
            ).strip()
            for field in required_fields
        }
        override["contact_email"] = contact_email
        override["contact_phone"] = contact_phone
        ticket_overrides[asset_key] = override

        missing = [
            field.replace("_", " ").title()
            for field in required_fields[:7]
            if not override.get(field)
        ]

        if override["department"] in CONTACT_REQUIRED_DEPARTMENTS:
            if not contact_email:
                missing.append("Contact Email")
            if not contact_phone:
                missing.append("Contact Phone")

        if missing:
            errors.append(
                f"{preview['asset_label']}: complete "
                + ", ".join(missing)
                + " before confirming."
            )

    if errors:
        for error in errors:
            messages.error(request, error)

        # Preserve the manager's edited values when showing the form again.
        for preview in previews:
            edited = ticket_overrides.get(preview["asset_key"], {})
            preview.update(edited)
            if edited:
                preview["needs_contact"] = (
                    edited.get("department") in CONTACT_REQUIRED_DEPARTMENTS
                )

        return render_review(
            contact_email=contact_email,
            contact_phone=contact_phone,
            status=400,
            overrides=ticket_overrides,
        )

    try:
        ticket_results = create_joining_kit_tickets(
            joining_kit_request,
            ticket_overrides=ticket_overrides,
        )

        created_count = sum(
            ticket.creation_status == "created"
            for ticket in ticket_results
        )

        failed_count = sum(
            ticket.creation_status == "failed"
            for ticket in ticket_results
        )

        pending_count = sum(
            ticket.creation_status in ("pending", "creating")
            for ticket in ticket_results
        )

        if failed_count or pending_count:
            messages.warning(
                request,
                f"Ticket processing finished: {created_count} created, "
                f"{failed_count} failed, {pending_count} pending or "
                "requiring investigation. Check ticket statuses before "
                "retrying.",
            )
        else:
            messages.success(
                request,
                f"Successfully created/recorded {created_count} "
                "Service Excellence ticket(s).",
            )

    except Exception:
        messages.error(
            request,
            "Ticket creation could not be completed. Check the server "
            "logs and ticket statuses before retrying.",
        )

    return redirect(
        "onboarding:joining_kit_detail",
        request_id=joining_kit_request.pk,
    )

@login_required
@require_POST
def refresh_joining_kit_ticket_status(request, request_id):
    """
    Fetch the latest actual status of every created SEP ticket.
    The same database records are displayed to HR and Manager.
    """
    from django.contrib import messages

    joining_kit_request = get_object_or_404(
        JoiningKitRequest.objects.select_related(
            "joinee",
            "requested_by",
        ),
        pk=request_id,
    )

    is_manager = is_joining_kit_manager(request.user)
    is_hr = is_hr_user(request.user)

    if not (is_manager or is_hr):
        raise PermissionDenied(
            "You are not authorized to refresh these tickets."
        )

    if is_manager:
        require_assigned_manager(
            request.user,
            joining_kit_request,
        )

    local_tickets = list(
        joining_kit_request.generated_tickets.exclude(
            ticket_number=""
        ).exclude(
            creation_status="failed"
        ).order_by("id")
    )

    if not local_tickets:
        messages.info(
            request,
            "No created Service Excellence tickets were found."
        )
        return redirect(
            "onboarding:joining_kit_detail",
            request_id=joining_kit_request.pk,
        )

    ticketing_tool = TicketingTool()

    updated_count = 0
    failed_count = 0

    for local_ticket in local_tickets:
        try:
            sep_ticket = ticketing_tool.get_ticket_by_number(
                local_ticket.ticket_number
            )

            if not isinstance(sep_ticket, dict):
                raise ValueError(
                    "Invalid response received from Service Excellence."
                )

            status_data = sep_ticket.get("status")

            if not isinstance(status_data, dict):
                raise ValueError(
                    "SEP response did not contain a valid status object."
                )

            external_status = str(
                status_data.get("status") or ""
            ).strip()

            external_status_id = status_data.get("id")

            if not external_status:
                raise ValueError(
                    "Service Excellence returned an empty status."
                )

            local_ticket.status = external_status
            local_ticket.external_status_id = (
                str(external_status_id)
                if external_status_id is not None
                else ""
            )
            local_ticket.last_synced_at = timezone.now()
            local_ticket.sync_error = ""

            local_ticket.save(
                update_fields=[
                    "status",
                    "external_status_id",
                    "last_synced_at",
                    "sync_error",
                    "updated_at",
                ]
            )

            updated_count += 1

        except Exception as exc:
            local_ticket.sync_error = str(exc)[:2000]
            local_ticket.save(
                update_fields=[
                    "sync_error",
                    "updated_at",
                ]
            )
            failed_count += 1

    if failed_count:
        messages.warning(
            request,
            (
                f"Status refresh completed: {updated_count} updated, "
                f"{failed_count} could not be refreshed. "
                "Check the ticket sync errors."
            ),
        )
    else:
        messages.success(
            request,
            f"Successfully refreshed {updated_count} ticket status(es) "
            "from Service Excellence.",
        )

    return redirect(
        "onboarding:joining_kit_detail",
        request_id=joining_kit_request.pk,
    )




@login_required
@require_POST
def submit_joining_kit_request(request, request_id):
    from django.contrib import messages

    joining_kit_request = get_object_or_404(
        JoiningKitRequest,
        pk=request_id,
    )

    require_assigned_manager(request.user, joining_kit_request)

    if joining_kit_request.status != "pending":
        messages.info(request, "This request has already been submitted.")
        return redirect(
            "onboarding:joining_kit_detail",
            request_id=request_id,
        )

    selected_assets = joining_kit_request.selected_assets or []
    tickets = list(joining_kit_request.generated_tickets.all())

    all_tickets_created = (
        bool(selected_assets)
        and len(tickets) == len(selected_assets)
        and all(
            ticket.creation_status == "created"
            for ticket in tickets
        )
    )

    if not all_tickets_created:
        messages.error(
            request,
            "Not all required tickets have been created successfully. "
            "Please resolve the ticket creation issues before submitting."
        )
        return redirect(
            "onboarding:joining_kit_detail",
            request_id=request_id,
        )

    joining_kit_request.status = "submitted"
    joining_kit_request.manager_submitted_at = timezone.now()
    joining_kit_request.save(
        update_fields=[
            "status",
            "manager_submitted_at",
            "updated_at",
        ]
    )

    messages.success(
        request,
        "Joining Kit request successfully submitted."
    )

    return redirect(
        "onboarding:joining_kit_detail",
        request_id=request_id,
    )

# =====================================================================
# Document checklist helpers + update_document view
# (Missing from views.py: joinee_detail() and export_excel() call
#  prepare_joinee() / seed_default_documents(), and joinee_detail.html
#  posts to onboarding:update_document.)
# =====================================================================

DEFAULT_DOCUMENT_TYPES = [
    ("Aadhaar Card", "identity"),
    ("PAN Card", "identity"),
    ("Passport Size Photograph", "identity"),
    ("Cancelled Cheque / Bank Passbook", "financial"),
    ("Previous Employer Salary Slips", "financial"),
    ("Highest Qualification Certificate", "educational"),
    ("10th and 12th Marksheets", "educational"),
    ("Relieving / Experience Letter", "other"),
    ("Signed Offer Letter", "other"),
]


def seed_default_documents():
    """Create the standard document types once (safe to call repeatedly)."""
    for name, category in DEFAULT_DOCUMENT_TYPES:
        DocumentType.objects.get_or_create(
            name=name,
            defaults={"category": category},
        )


def prepare_joinee(joinee):
    """
    Make sure the joinee has one checklist row for every active
    document type. Existing rows and statuses are never changed.
    """
    seed_default_documents()

    existing_type_ids = set(
        joinee.documents.values_list("document_type_id", flat=True)
    )

    missing_rows = [
        JoineeDocument(joinee=joinee, document_type=document_type)
        for document_type in DocumentType.objects.filter(is_active=True)
        if document_type.pk not in existing_type_ids
    ]

    if missing_rows:
        JoineeDocument.objects.bulk_create(
            missing_rows,
            ignore_conflicts=True,
        )

    return joinee


@login_required
@require_POST
def update_document(request, document_id):
    from django.contrib import messages

    require_hr(request.user)

    document = get_object_or_404(
        JoineeDocument.objects.select_related("joinee", "document_type"),
        pk=document_id,
    )

    status = request.POST.get("status", "").strip()
    valid_statuses = {
        value for value, label in JoineeDocument.STATUS_CHOICES
    }

    if status not in valid_statuses:
        messages.error(request, "Please choose a valid document status.")
        return redirect(
            "onboarding:joinee_detail",
            joinee_id=document.joinee_id,
        )

    document.status = status
    document.remarks = request.POST.get("remarks", "").strip()[:500]
    document.updated_by = request.user
    document.save(
        update_fields=["status", "remarks", "updated_by", "updated_at"]
    )

    messages.success(
        request,
        f"{document.document_type.name} marked as "
        f"{document.get_status_display()}.",
    )

    return redirect(
        "onboarding:joinee_detail",
        joinee_id=document.joinee_id,
    )
