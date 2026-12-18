from django import forms
from django.contrib import admin
from .models import Category, Item


from django import forms
from django.contrib import admin
from .models import Category, Client, Item


class CategoryAdminForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = "__all__"
        widgets = {"color": forms.TextInput(attrs={"type": "color"})}


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    form = CategoryAdminForm
    list_display = ("name", "color", "owner")


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("name", "owner")
    list_filter = ("owner",)
    search_fields = ("name",)


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = (
        "client",
        "title",
        "type",
        "date",
        "all_day",
        "start_time",
        "end_time",
        "category",
        "status",
    )
    list_filter = ("type", "category", "status", "date", "client")
    search_fields = ("title", "notes")
