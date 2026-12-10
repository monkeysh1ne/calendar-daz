from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("manage-planner/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("events.urls")),
]
