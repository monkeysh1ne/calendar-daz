from django.contrib.auth.decorators import login_required
import calendar
from datetime import date, timedelta

from django.http import Http404
from django.utils import timezone

from django.shortcuts import render, redirect, get_object_or_404
from .forms import CategoryForm, ItemForm
from .models import Category, Item


@login_required
def item_list(request):
    items = Item.objects.filter(client__owner=request.user).select_related(
        "category", "client"
    )
    return render(request, "events/item_list.html", {"items": items})


@login_required
def item_create(request):
    form = ItemForm(
        request.POST or None,
        initial={"date": request.GET.get("date")},
        user=request.user,
    )
    if form.is_valid():
        form.save()
        return redirect("item_list")
    return render(
        request, "events/item_form.html", {"form": form, "heading": "Add item"}
    )


@login_required
def item_update(request, pk):
    item = get_object_or_404(Item, pk=pk, client__owner=request.user)
    form = ItemForm(request.POST or None, instance=item, user=request.user)
    if form.is_valid():
        form.save()
        return redirect("item_list")
    return render(
        request, "events/item_form.html", {"form": form, "heading": "Edit item"}
    )


@login_required
def item_delete(request, pk):
    item = get_object_or_404(Item, pk=pk, client__owner=request.user)
    if request.method == "POST":
        item.delete()
        return redirect("item_list")
    return render(request, "events/item_confirm_delete.html", {"item": item})


@login_required
def month_view(request, year=None, month=None):
    today = timezone.localdate()
    year = year or today.year
    month = month or today.month
    if not (1 <= month <= 12 and 1900 <= year <= 2100):
        raise Http404("Month out of range")

    # Weeks start on Monday (firstweekday=0). Each week is 7 date objects,
    # including leading/trailing days from neighbouring months.
    weeks = calendar.Calendar(firstweekday=0).monthdatescalendar(year, month)
    first_shown = weeks[0][0]
    last_shown = weeks[-1][-1]

    # One query for everything visible, then sort items into days.
    items = Item.objects.select_related("category", "client").filter(
        client__owner=request.user,
        date__range=(first_shown, last_shown),
    )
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

    month_start = date(year, month, 1)
    prev_month = month_start - timedelta(days=1)
    next_month = (month_start + timedelta(days=32)).replace(day=1)

    context = {
        "grid": grid,
        "month_start": month_start,
        "prev_month": prev_month,
        "next_month": next_month,
        "weekdays": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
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
