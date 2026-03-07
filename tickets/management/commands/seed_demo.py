from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand

from tickets.models import Comment, Ticket


class Command(BaseCommand):
    help = "Seed demo users, groups, and tickets."

    def handle(self, *args, **options):
        User = get_user_model()

        tech_group, _ = Group.objects.get_or_create(name="Staff_Tecnico")
        coord_group, _ = Group.objects.get_or_create(name="Coordinadores")

        coordinator, _ = User.objects.get_or_create(
            username="coordinator", defaults={"email": "coord@example.com"}
        )
        coordinator.set_password("Demo2026*")
        coordinator.save()
        coordinator.groups.add(coord_group)

        techs = []
        for username, email in [
            ("tech1", "tech1@example.com"),
            ("tech2", "tech2@example.com"),
        ]:
            tech, _ = User.objects.get_or_create(username=username, defaults={"email": email})
            tech.set_password("Demo2026*")
            tech.save()
            tech.groups.add(tech_group)
            techs.append(tech)

        users = []
        for username, email in [
            ("user1", "user1@example.com"),
            ("user2", "user2@example.com"),
        ]:
            user, _ = User.objects.get_or_create(username=username, defaults={"email": email})
            user.set_password("Demo2026*")
            user.save()
            users.append(user)

        demo_tickets = [
            ("Laptop no enciende", Ticket.Category.HARDWARE, 3, 3),
            ("VPN lenta", Ticket.Category.NETWORK, 2, 3),
            ("Instalar Office", Ticket.Category.SOFTWARE, 1, 2),
            ("Reset de password", Ticket.Category.ACCESS, 2, 1),
        ]

        for index, (subject, category, urgency, impact) in enumerate(demo_tickets, start=1):
            ticket, created = Ticket.objects.get_or_create(
                subject=subject,
                defaults={
                    "category": category,
                    "description": f"Ticket demo {index}",
                    "urgency": urgency,
                    "impact": impact,
                    "created_by": users[index % len(users)],
                    "last_updated_by": users[index % len(users)],
                },
            )
            if created:
                Comment.objects.create(
                    ticket=ticket,
                    author=techs[index % len(techs)],
                    body="Estamos revisando el caso.",
                )

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
