from django.urls import path
from . import views

urlpatterns = [
    path("", views.item_list, name="item_list"),
    path("calendar/", views.month_view, name="month_view"),
    path("calendar/<int:year>/<int:month>/", views.month_view, name="month_view_for"),
    path("add/", views.item_create, name="item_create"),
    path("<int:pk>/edit/", views.item_update, name="item_update"),
    path("<int:pk>/delete/", views.item_delete, name="item_delete"),
    path("categories/", views.category_list, name="category_list"),
    path("categories/add/", views.category_create, name="category_create"),
    path("categories/<int:pk>/edit/", views.category_update, name="category_update"),
    path("categories/<int:pk>/delete/", views.category_delete, name="category_delete"),
    path("clients/<int:client_id>/calendar/", views.month_view, name="client_month"),
    path(
        "clients/<int:client_id>/calendar/<int:year>/<int:month>/",
        views.month_view,
        name="client_month_for",
    ),
    path("clients/<int:client_id>/list/", views.item_list, name="client_item_list"),
]
