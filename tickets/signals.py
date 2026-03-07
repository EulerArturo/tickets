from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.utils import timezone

from .models import Comment, Ticket, TicketLog

User = get_user_model()


@receiver(pre_save, sender=Ticket)
def ticket_pre_save(sender, instance: Ticket, **kwargs) -> None:
    if not instance.pk:
        return

    previous = Ticket.objects.get(pk=instance.pk)
    instance._old_status = previous.status
    instance._old_assigned_to_id = previous.assigned_to_id

    status_changed = previous.status != instance.status
    assigned_changed = previous.assigned_to_id != instance.assigned_to_id

    if status_changed or assigned_changed:
        response_minutes = None
        if status_changed and instance.status in [Ticket.Status.RESOLVED, Ticket.Status.CLOSED]:
            delta = timezone.now() - previous.created_at
            response_minutes = int(delta.total_seconds() / 60)

        TicketLog.objects.create(
            ticket=instance,
            changed_by=instance.last_updated_by,
            from_status=previous.status,
            to_status=instance.status,
            from_assigned_to=previous.assigned_to,
            to_assigned_to=instance.assigned_to,
            response_minutes=response_minutes,
        )


@receiver(post_save, sender=Ticket)
def ticket_post_save(sender, instance: Ticket, created: bool, **kwargs) -> None:
    if created and instance.assigned_to is None:
        staff_users = (
            User.objects.filter(groups__name="Staff_Tecnico", is_active=True)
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
            .order_by("open_count", "id")
        )
        tech = staff_users.first()
        if tech:
            Ticket.objects.filter(pk=instance.pk, assigned_to__isnull=True).update(
                assigned_to=tech
            )
            TicketLog.objects.create(
                ticket=instance,
                changed_by=None,
                from_status=instance.status,
                to_status=instance.status,
                from_assigned_to=None,
                to_assigned_to=tech,
                response_minutes=None,
            )

    if hasattr(instance, "_old_status") and instance._old_status != instance.status:
        recipients = {instance.created_by.email}
        if instance.assigned_to and instance.assigned_to.email:
            recipients.add(instance.assigned_to.email)

        if recipients:
            send_mail(
                subject=f"Ticket {instance.id} status changed",
                message=f"Ticket {instance.id} is now {instance.get_status_display()}.",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=list(recipients),
                fail_silently=True,
            )


@receiver(post_save, sender=Comment)
def comment_post_save(sender, instance: Comment, created: bool, **kwargs) -> None:
    if not created:
        return

    recipients = {instance.ticket.created_by.email}
    if instance.ticket.assigned_to and instance.ticket.assigned_to.email:
        recipients.add(instance.ticket.assigned_to.email)

    if recipients:
        send_mail(
            subject=f"New comment on ticket {instance.ticket_id}",
            message=instance.body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=list(recipients),
            fail_silently=True,
        )
