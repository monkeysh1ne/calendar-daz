from django import forms
from django.db import transaction

from .models import Category, Client, Item, Recurrence
from .recurrence import MAX_OCCURRENCES, build_dates


def bootstrapify(form):
    """Add the right Bootstrap class to every field's widget."""
    for field in form.fields.values():
        widget = field.widget
        if isinstance(widget, forms.CheckboxInput):
            css = "form-check-input"
        elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
            css = "form-select"
        else:
            css = "form-control"
        existing = widget.attrs.get("class", "")
        if "form-" not in existing:
            widget.attrs["class"] = f"{existing} {css}".strip()


def time_choices(step_minutes=15):
    choices = [("", "--:--")]
    for minutes in range(0, 24 * 60, step_minutes):
        hour, minute = divmod(minutes, 60)
        label = f"{(hour % 12) or 12}:{minute:02d} {'AM' if hour < 12 else 'PM'}"
        choices.append((f"{hour:02d}:{minute:02d}:00", label))
    return choices


# create a class for Items called ItemForm for storing items!
class ItemForm(forms.ModelForm):
    class Meta:
        model = Item
        fields = [  # noqa: RUF012
            "date",
            "all_day",
            "start_time",
            "end_time",
            "title",
            "type",
            "category",
            "location",
            "latitude",
            "longitude",
            "notes",
            "client",
            "status",
        ]
        widgets = {  # noqa: RUF012
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "start_time": forms.Select(choices=time_choices()),
            "end_time": forms.Select(choices=time_choices()),
            "notes": forms.Textarea(attrs={"rows": 3}),
            "location": forms.TextInput(
                attrs={
                    "autocomplete": "off",
                    "placeholder": "Start typing an address...",
                }
            ),
            "latitude": forms.HiddenInput(),
            "longitude": forms.HiddenInput(),
        }

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["client"].required = True
        self.fields["client"].queryset = Client.objects.filter(owner=user)
        self.fields["category"].queryset = Category.objects.filter(owner=user)
        bootstrapify(self)

    # create a class method that validates a form.
    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("location"):
            cleaned["latitude"] = None
            cleaned["longitude"] = None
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


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "color"]  # noqa: RUF012
        widgets = {  # noqa: RUF012
            "color": forms.TextInput(
                attrs={"type": "color", "class": "form-control form-control-color"}
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        bootstrapify(self)


class ItemCreateForm(ItemForm):
    FREQUENCY_CHOICES = [  # noqa: RUF012
        ("daily", "day(s)"),
        ("weekly", "week(s)"),
        ("monthly", "month(s)"),
        ("yearly", "year(s)"),
    ]
    END_CHOICES = [  # noqa: RUF012
        ("until", "On a date"),
        ("count", "After a number of occurrences"),
    ]

    repeats = forms.BooleanField(required=False, label="Repeats")
    interval = forms.IntegerField(
        required=False, min_value=1, max_value=99, initial=1, label="Repeat every"
    )
    frequency = forms.ChoiceField(
        required=False, choices=FREQUENCY_CHOICES, initial="weekly", label="Period"
    )
    end_type = forms.ChoiceField(
        required=False, choices=END_CHOICES, initial="until", label="Ends"
    )
    until = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        label="End date",
    )
    occurrences = forms.IntegerField(
        required=False,
        min_value=2,
        max_value=MAX_OCCURRENCES,
        label="Number of occurrences",
    )

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("repeats"):
            return cleaned

        start = cleaned.get("date")
        if not start:
            return cleaned  # the date field already reported its own error

        end_type = cleaned.get("end_type") or "until"
        until = cleaned.get("until")
        occurrences = cleaned.get("occurrences")

        if not cleaned.get("frequency"):
            self.add_error("frequency", "Choose how often it repeats.")
        if end_type == "until":
            if not until:
                self.add_error("until", "Choose an end date.")
            elif until <= start:
                self.add_error("until", "The end date must be after the first date.")
        elif not occurrences:
            self.add_error("occurrences", "Enter how many times it occurs.")
        if self.errors:
            return cleaned

        dates = build_dates(
            start,
            cleaned["frequency"],
            cleaned.get("interval") or 1,
            until=until if end_type == "until" else None,
            count=occurrences if end_type == "count" else None,
        )
        if len(dates) > MAX_OCCURRENCES:
            raise forms.ValidationError(
                f"That would create more than {MAX_OCCURRENCES} items. "
                "Shorten the date range or repeat less often."
            )
        self._dates = dates
        return cleaned

    @transaction.atomic
    def save(self, commit=True):
        if not self.cleaned_data.get("repeats"):
            return super().save(commit=commit)

        end_type = self.cleaned_data.get("end_type") or "until"
        series = Recurrence.objects.create(
            frequency=self.cleaned_data["frequency"],
            interval=self.cleaned_data.get("interval") or 1,
            end_date=self.cleaned_data["until"] if end_type == "until" else None,
            count=self.cleaned_data["occurrences"] if end_type == "count" else None,
        )
        item = super().save(commit=False)
        item.series = series
        for d in self._dates:
            item.pk = None
            item._state.adding = True
            item.date = d
            item.save()
        return item


# Fields copied to later occurrences when "this and all following" is chosen.
# The date is deliberately left out, and so is the client.
SERIES_FIELDS = [
    "title",
    "type",
    "category",
    "location",
    "latitude",
    "longitude",
    "notes",
    "all_day",
    "start_time",
    "end_time",
    "status",
]


class ItemEditForm(ItemForm):
    scope = forms.ChoiceField(
        required=False,
        choices=[("this", "This item only")],
        label="Apply changes to",
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, user=user, **kwargs)
        self._user = user
        item = self.instance
        if item.pk and item.series_id:
            following = Item.objects.filter(
                series=item.series, date__gte=item.date, client__owner=user
            ).count()
            self.fields["scope"].choices = [
                ("this", "This item only"),
                ("following", f"This and all following items ({following})"),
            ]
        else:
            del self.fields["scope"]

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("scope") == "following" and "date" in self.changed_data:
            self.add_error(
                "scope",
                "A new date can only be applied to one item. "
                "Choose 'This item only' to move it.",
            )
        return cleaned

    @transaction.atomic
    def save(self, commit=True):
        item = super().save(commit=commit)
        if self.cleaned_data.get("scope") == "following" and item.series_id:
            changes = {name: getattr(item, name) for name in SERIES_FIELDS}
            Item.objects.filter(
                series=item.series, date__gt=item.date, client__owner=self._user
            ).update(**changes)
        return item
