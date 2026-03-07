from django import forms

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


class TicketUpdateForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["status", "assigned_to"]


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["body"]
