from django.urls import include, path

urlpatterns = [
    path("", include("accounts.urls")),
    path("", include("applicants.urls")),
    path("", include("applications.urls")),
    path("", include("payments.urls")),
    path("", include("examinations.urls")),
    path("", include("licensing.urls")),
    path("", include("reports.urls")),
]
