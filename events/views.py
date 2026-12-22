import calendar
from datetime import date, timedelta

from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import CategoryForm, ItemCreateForm, ItemForm
from .models import Category, Client, Item


# provides function to return to month in calendar view where
# user came from, when user clicks 'Cancel' btn in Item page.
# has built in security to ensure redirects only to my site.
def get_next_url(request):
    """Return a safe 'next' address from the request, or None."""
    candidate = request.POST.get("next") or request.GET.get("next")
    if candidate and url_has_allowed_host_and_scheme(
        candidate,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return candidate
    return None


def get_client_or_404(user, client_id):
    """Return the user's client, or None for the 'all clients' views."""
    if client_id is None:
        return None
    return get_object_or_404(Client, pk=client_id, owner=user)


@login_required
def item_list(request, client_id=None):
    client = get_client_or_404(request.user, client_id)
    items = Item.objects.filter(client__owner=request.user).select_related(
        "category", "client"
    )
    if client:
        items = items.filter(client=client)
    return render(request, "events/item_list.html", {"items": items, "client": client})


@login_required
def item_create(request):
    initial = {"date": request.GET.get("date"), "client": request.GET.get("client")}
    form = ItemCreateForm(request.POST or None, initial=initial, user=request.user)
    next_url = get_next_url(request)
    if form.is_valid():
        item = form.save()
        return redirect(
            next_url or reverse("client_month", kwargs={"client_id": item.client_id})
        )
    return render(
        request,
        "events/item_form.html",
        {
            "form": form,
            "heading": "Add item",
            "next_url": next_url,
            "back_url": next_url or reverse("month_view"),
        },
    )


@login_required
def item_update(request, pk):
    item = get_object_or_404(Item, pk=pk, client__owner=request.user)
    form = ItemForm(request.POST or None, instance=item, user=request.user)
    next_url = get_next_url(request)
    if form.is_valid():
        item = form.save()
        return redirect(
            next_url or reverse("client_month", kwargs={"client_id": item.client_id})
        )
    return render(
        request,
        "events/item_form.html",
        {
            "form": form,
            "heading": "Edit item",
            "next_url": next_url,
            "back_url": next_url
            or reverse("client_month", kwargs={"client_id": item.client_id}),
        },
    )


@login_required
def item_create(request):
    initial = {"date": request.GET.get("date"), "client": request.GET.get("client")}
    form = ItemCreateForm(request.POST or None, initial=initial, user=request.user)
    next_url = get_next_url(request)
    if form.is_valid():
        item = form.save()
        return redirect(
            next_url or reverse("client_month", kwargs={"client_id": item.client_id})
        )
    return render(
        request,
        "events/item_form.html",
        {
            "form": form,
            "heading": "Add item",
            "next_url": next_url,
            "back_url": next_url or reverse("month_view"),
        },
    )


@login_required
def item_update(request, pk):
    item = get_object_or_404(Item, pk=pk, client__owner=request.user)
    form = ItemForm(request.POST or None, instance=item, user=request.user)
    next_url = get_next_url(request)
    if form.is_valid():
        item = form.save()
        return redirect(
            next_url or reverse("client_month", kwargs={"client_id": item.client_id})
        )
    return render(
        request,
        "events/item_form.html",
        {
            "form": form,
            "heading": "Edit item",
            "next_url": next_url,
            "back_url": next_url
            or reverse("client_month", kwargs={"client_id": item.client_id}),
        },
    )


@login_required
def item_delete(request, pk):
    item = get_object_or_404(Item, pk=pk, client__owner=request.user)
    series = item.series

    following_count = 0
    if series:
        following_count = Item.objects.filter(
            series=series, date__gte=item.date, client__owner=request.user
        ).count()

    if request.method == "POST":
        client_id = item.client_id
        if series and request.POST.get("scope") == "following":
            Item.objects.filter(
                series=series, date__gte=item.date, client__owner=request.user
            ).delete()
        else:
            item.delete()
        if series and not series.items.exists():
            series.delete()
        return redirect("client_month", client_id=client_id)

    return render(
        request,
        "events/item_confirm_delete.html",
        {"item": item, "following_count": following_count},
    )


@login_required
def month_view(request, year=None, month=None, client_id=None):
    client = get_client_or_404(request.user, client_id)
    today = timezone.localdate()
    year = year or today.year
    month = month or today.month
    if not (1 <= month <= 12 and 1900 <= year <= 2100):
        raise Http404("Month out of range")

    weeks = calendar.Calendar(firstweekday=0).monthdatescalendar(year, month)
    first_shown = weeks[0][0]
    last_shown = weeks[-1][-1]

    items = Item.objects.select_related("category", "client").filter(
        client__owner=request.user,
        date__range=(first_shown, last_shown),
    )
    if client:
        items = items.filter(client=client)

    by_date = {}
    for item in items:
        by_date.setdefault(item.date, []).append(item)

    grid = [
        [
            {
                "date": d,
                "in_month": d.month == month,
                "is_today": d == today,
                "items": by_date.get(d, []),
            }
            for d in week
        ]
        for week in weeks
    ]

    # Phone layout: Sunday-first, blank cells outside the month, one dot per type
    mobile_grid = []
    for week in calendar.Calendar(firstweekday=6).monthdatescalendar(year, month):
        row = []
        for d in week:
            if d.month != month:
                row.append(None)
                continue
            day_items = by_date.get(d, [])
            row.append(
                {
                    "date": d,
                    "is_today": d == today,
                    "has_event": any(i.type == "event" for i in day_items),
                    "has_task": any(i.type == "task" for i in day_items),
                }
            )
        mobile_grid.append(row)

    agenda = [i for i in items if i.date.year == year and i.date.month == month]

    month_start = date(year, month, 1)
    prev_month = month_start - timedelta(days=1)
    next_month = (month_start + timedelta(days=32)).replace(day=1)

    if client:
        route, base = "client_month_for", {"client_id": client.pk}
    else:
        route, base = "month_view_for", {}
    prev_url = reverse(
        route, kwargs={**base, "year": prev_month.year, "month": prev_month.month}
    )
    next_url = reverse(
        route, kwargs={**base, "year": next_month.year, "month": next_month.month}
    )

    context = {
        "grid": grid,
        "client": client,
        "month_start": month_start,
        "prev_month": prev_month,
        "next_month": next_month,
        "prev_url": prev_url,
        "next_url": next_url,
        "weekdays": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "mobile_grid": mobile_grid,
        "mobile_weekdays": ["S", "M", "T", "W", "T", "F", "S"],
        "agenda": agenda,
    }
    return render(request, "events/month.html", context)


@login_required
def category_list(request):
    categories = Category.objects.filter(owner=request.user).order_by("name")
    return render(request, "events/category_list.html", {"categories": categories})


@login_required
def category_create(request):
    form = CategoryForm(request.POST or None, initial={"color": "#cfe2ff"})
    if form.is_valid():
        category = form.save(commit=False)
        category.owner = request.user
        category.save()
        return redirect("category_list")
    return render(
        request, "events/category_form.html", {"form": form, "heading": "Add category"}
    )


@login_required
def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk, owner=request.user)
    form = CategoryForm(request.POST or None, instance=category)
    if form.is_valid():
        form.save()
        return redirect("category_list")
    return render(
        request, "events/category_form.html", {"form": form, "heading": "Edit category"}
    )


@login_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk, owner=request.user)
    if request.method == "POST":
        category.delete()
        return redirect("category_list")
    return render(
        request, "events/category_confirm_delete.html", {"category": category}
    )
