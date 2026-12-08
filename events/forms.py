from django import forms
from .models import Item


# create a class for Items called ItemForm for storing items!
class ItemForm(forms.ModelForm):
    class Meta:
        model = Item
        fields = [
            "type",
            "title",
            "location",
            "notes",
            "category",
            "date",
            "all_day",
            "start_time",
            "end_time",
            "status",
        ]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "start_time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "end_time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    # create a class method that validates a form.
    def clean(self):
        cleaned = super().clean()
        if cleaned.get("all_day"):
            cleaned["start_time"] = None
            cleaned["end_time"] = None
        else:
            start = cleaned.get("start_time")
            end = cleaned.get("end_time")
            if not start or not end:
                raise forms.ValidationError(
                    "Timed items need both a start and an end time."
                )
            if end <= start:
                raise forms.ValidationError(
                    "The end time must be after the start time."
                )
        return cleaned
