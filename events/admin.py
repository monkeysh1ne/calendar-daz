from django.contrib import admin
from .models import Category, Item


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "color")


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "type",
        "date",
        "all_day",
        "start_time",
        "end_time",
        "category",
        "status",
    )
    list_filter = ("type", "category", "status", "date")
    search_fields = ("title", "notes")
