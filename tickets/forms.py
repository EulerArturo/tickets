from django import forms
from django.contrib.auth import get_user_model

from .models import Comment, Ticket


class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = [
            "subject",
            "category",
            "description",
            "attachment",
            "urgency",
            "impact",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["subject"].widget.attrs.update(
            {
                "class": "form-control glass-input",
                "placeholder": "Ej: Problema con el sistema",
                "autocomplete": "off",
            }
        )
        self.fields["category"].widget.attrs.update(
            {"class": "form-select glass-input"}
        )
        self.fields["description"].widget.attrs.update(
            {
                "class": "form-control glass-input",
                "placeholder": "Describe el problema con el mayor detalle posible",
                "rows": 5,
            }
        )
        self.fields["attachment"].widget.attrs.update(
            {"class": "form-control glass-input"}
        )
        self.fields["urgency"].widget.attrs.update(
            {"class": "form-select glass-input"}
        )
        self.fields["impact"].widget.attrs.update(
            {"class": "form-select glass-input"}
        )


class TicketUpdateForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["status", "assigned_to"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        User = get_user_model()
        self.fields["assigned_to"].queryset = User.objects.filter(
            groups__name="Staff_Tecnico",
            is_active=True,
        ).order_by("username")


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["body"]
