from django.shortcuts import render
from .models import Item


def item_list(request):
    items = Item.objects.select_related("category")
    return render(request, "events/item_list.html", {"items": items})
