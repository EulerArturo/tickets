from django.conf import settings
from django.db import models
from django.utils import timezone


class Ticket(models.Model):
    class Category(models.TextChoices):
        HARDWARE = "hardware", "Hardware"
        SOFTWARE = "software", "Software"
        NETWORK = "network", "Red"
        ACCESS = "access", "Accesos"

    class Status(models.TextChoices):
        OPEN = "open", "Abierto"
        IN_PROGRESS = "in_progress", "En progreso"
        RESOLVED = "resolved", "Resuelto"
        CLOSED = "closed", "Cerrado"

    class Priority(models.TextChoices):
        LOW = "low", "Baja"
        MEDIUM = "medium", "Media"
        HIGH = "high", "Alta"
        CRITICAL = "critical", "Critica"

    subject = models.CharField("Asunto", max_length=200)
    category = models.CharField("Categoria", max_length=20, choices=Category.choices)
    description = models.TextField("Descripcion")
    attachment = models.FileField(
        "Adjunto", upload_to="tickets/attachments/", blank=True, null=True
    )

    urgency = models.PositiveSmallIntegerField(
        "Urgencia", choices=[(1, "1"), (2, "2"), (3, "3")]
    )
    impact = models.PositiveSmallIntegerField(
        "Impacto", choices=[(1, "1"), (2, "2"), (3, "3")]
    )
    priority = models.CharField(
        "Prioridad", max_length=10, choices=Priority.choices, editable=False
    )

    status = models.CharField(
        "Estado", max_length=20, choices=Status.choices, default=Status.OPEN
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_tickets",
        verbose_name="Creado por",
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="assigned_tickets",
        blank=True,
        null=True,
        verbose_name="Asignado a",
    )
    last_updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="ticket_updates",
        blank=True,
        null=True,
        verbose_name="Actualizado por",
    )

    created_at = models.DateTimeField("Creado", auto_now_add=True)
    updated_at = models.DateTimeField("Actualizado", auto_now=True)

    def calculate_priority(self) -> str:
        score = int(self.urgency) + int(self.impact)
        if score <= 3:
            return self.Priority.LOW
        if score == 4:
            return self.Priority.MEDIUM
        if score == 5:
            return self.Priority.HIGH
        return self.Priority.CRITICAL

    def save(self, *args, **kwargs):
        self.priority = self.calculate_priority()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.subject} ({self.get_priority_display()})"


class Comment(models.Model):
    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name="comments", verbose_name="Ticket"
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="Autor"
    )
    body = models.TextField("Comentario")
    created_at = models.DateTimeField("Creado", auto_now_add=True)

    def __str__(self) -> str:
        return f"Comment {self.id} on {self.ticket_id}"


class TicketLog(models.Model):
    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name="logs", verbose_name="Ticket"
    )
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        verbose_name="Cambiado por",
    )
    from_status = models.CharField(
        "Estado anterior", max_length=20, choices=Ticket.Status.choices
    )
    to_status = models.CharField("Estado nuevo", max_length=20, choices=Ticket.Status.choices)
    from_assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="log_from_assigned",
        blank=True,
        null=True,
        verbose_name="Asignado anterior",
    )
    to_assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="log_to_assigned",
        blank=True,
        null=True,
        verbose_name="Asignado nuevo",
    )
    response_minutes = models.PositiveIntegerField(
        "Minutos de respuesta", blank=True, null=True
    )
    changed_at = models.DateTimeField("Cambiado", auto_now_add=True)

    def __str__(self) -> str:
        return f"Log {self.id} for {self.ticket_id}"
