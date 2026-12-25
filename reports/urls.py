from django.urls import path

from . import views as v

urlpatterns = [
    path("dashboard/", v.dashboard, name="dashboard"),
    path("reports/", v.reports, name="reports"),
]
