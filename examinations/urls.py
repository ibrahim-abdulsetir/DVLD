from django.urls import path

from . import views as v

urlpatterns = [
    path("schedule/", v.schedule, name="schedule"),
    path("appointments/", v.appointments, name="appointments"),
    path("results/", v.results, name="results"),
    path("results/<int:pk>/record/", v.result_form, name="result_form"),
]
