from django.urls import path

from . import views as v

urlpatterns = [
    path("applications/", v.applications, name="applications"),
    path("applications/add/", v.application_form, name="application_add"),
    path(
        "applications/<int:pk>/cancel/", v.cancel_application, name="application_cancel"
    ),
]
