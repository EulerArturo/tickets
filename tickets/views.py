import csv

from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.http import HttpResponse

from .forms import CommentForm, TicketForm, TicketUpdateForm
from .models import Comment, Ticket, TicketLog

User = get_user_model()


def is_tech(user) -> bool:
    return user.groups.filter(name="Staff_Tecnico").exists()


def is_coordinator(user) -> bool:
    return user.groups.filter(name="Coordinadores").exists() or user.is_superuser


def forbidden(request):
    return render(request, "403.html", status=403)


@login_required
def user_ticket_list(request):
    tickets = Ticket.objects.filter(created_by=request.user).order_by("-created_at")
    return render(request, "tickets/user_list.html", {"tickets": tickets})


@login_required
def ticket_create(request):
    if request.method == "POST":
        form = TicketForm(request.POST, request.FILES)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.created_by = request.user
            ticket.last_updated_by = request.user
            ticket.save()
            return redirect("tickets:user_list")
    else:
        form = TicketForm()

    return render(request, "tickets/form.html", {"form": form, "title": "Nuevo Ticket"})


@login_required
def ticket_detail(request, ticket_id: int):
    ticket = get_object_or_404(Ticket, pk=ticket_id)
    if request.user.is_superuser or is_coordinator(request.user):
        pass
    elif is_tech(request.user):
        if ticket.assigned_to_id != request.user.id:
            return forbidden(request)
    else:
        if ticket.created_by_id != request.user.id:
            return forbidden(request)
    comments = ticket.comments.select_related("author").order_by("created_at")

    if request.method == "POST":
        comment_form = CommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.ticket = ticket
            comment.author = request.user
            comment.save()
            return redirect("tickets:detail", ticket_id=ticket_id)
    else:
        comment_form = CommentForm()

    return render(
        request,
        "tickets/detail.html",
        {"ticket": ticket, "comments": comments, "comment_form": comment_form},
    )


@login_required
def tech_ticket_list(request):
    if not is_tech(request.user):
        return forbidden(request)

    tickets = Ticket.objects.filter(assigned_to=request.user).order_by("-created_at")
    status_filter = request.GET.get("status")
    priority_filter = request.GET.get("priority")
    category_filter = request.GET.get("category")
    query = request.GET.get("q")

    status_values = {choice[0] for choice in Ticket.Status.choices}
    priority_values = {choice[0] for choice in Ticket.Priority.choices}
    category_values = {choice[0] for choice in Ticket.Category.choices}

    if status_filter in status_values:
        tickets = tickets.filter(status=status_filter)
    if priority_filter in priority_values:
        tickets = tickets.filter(priority=priority_filter)
    if category_filter in category_values:
        tickets = tickets.filter(category=category_filter)
    if query:
        tickets = tickets.filter(
            Q(subject__icontains=query) | Q(description__icontains=query)
        )

    context = {
        "tickets": tickets,
        "status_filter": status_filter or "",
        "priority_filter": priority_filter or "",
        "category_filter": category_filter or "",
        "query": query or "",
        "status_choices": Ticket.Status.choices,
        "priority_choices": Ticket.Priority.choices,
        "category_choices": Ticket.Category.choices,
    }
    return render(request, "tickets/tech_list.html", context)


@login_required
def tech_ticket_update(request, ticket_id: int):
    if not is_tech(request.user):
        return forbidden(request)
    ticket = get_object_or_404(Ticket, pk=ticket_id)

    if request.method == "POST":
        form = TicketUpdateForm(request.POST, instance=ticket)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.last_updated_by = request.user
            ticket.save()
            return redirect("tickets:tech_list")
    else:
        form = TicketUpdateForm(instance=ticket)

    return render(
        request, "tickets/form.html", {"form": form, "title": "Actualizar Ticket"}
    )


@login_required
def dashboard(request):
    if not is_coordinator(request.user):
        return forbidden(request)
    sla_minutes = (
        TicketLog.objects.filter(response_minutes__isnull=False)
        .aggregate(avg=Avg("response_minutes"))
        .get("avg")
    )
    sla_minutes = int(sla_minutes) if sla_minutes else 0

    tickets_by_category = list(
        Ticket.objects.values("category").annotate(total=Count("id")).order_by("category")
    )
    category_names = dict(Ticket.Category.choices)
    for row in tickets_by_category:
        row["label"] = category_names.get(row["category"], row["category"])

    category_labels = [row["label"] for row in tickets_by_category]
    category_values = [row["total"] for row in tickets_by_category]

    workload_by_tech = (
        User.objects.filter(groups__name="Staff_Tecnico")
        .annotate(
            open_count=Count(
                "assigned_tickets",
                filter=Q(
                    assigned_tickets__status__in=[
                        Ticket.Status.OPEN,
                        Ticket.Status.IN_PROGRESS,
                    ]
                ),
            )
        )
        .order_by("-open_count", "username")
    )

    workload_labels = [user.username for user in workload_by_tech]
    workload_values = [user.open_count for user in workload_by_tech]

    context = {
        "sla_minutes": sla_minutes,
        "tickets_by_category": tickets_by_category,
        "workload_by_tech": workload_by_tech,
        "category_chart": {"labels": category_labels, "values": category_values},
        "workload_chart": {"labels": workload_labels, "values": workload_values},
    }
    return render(request, "tickets/dashboard.html", context)


@login_required
def dashboard_export_csv(request):
    if not is_coordinator(request.user):
        return forbidden(request)

    tickets_by_category = list(
        Ticket.objects.values("category").annotate(total=Count("id")).order_by("category")
    )
    workload_by_tech = (
        User.objects.filter(groups__name="Staff_Tecnico")
        .annotate(
            open_count=Count(
                "assigned_tickets",
                filter=Q(
                    assigned_tickets__status__in=[
                        Ticket.Status.OPEN,
                        Ticket.Status.IN_PROGRESS,
                    ]
                ),
            )
        )
        .order_by("-open_count", "username")
    )

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = "attachment; filename=dashboard_export.csv"

    writer = csv.writer(response)
    writer.writerow(["Tickets por categoria"])
    writer.writerow(["Categoria", "Total"])
    category_names = dict(Ticket.Category.choices)
    for row in tickets_by_category:
        writer.writerow([category_names.get(row["category"], row["category"]), row["total"]])

    writer.writerow([])
    writer.writerow(["Carga por tecnico"])
    writer.writerow(["Tecnico", "Tickets abiertos"])
    for tech in workload_by_tech:
        writer.writerow([tech.username, tech.open_count])

    return response
