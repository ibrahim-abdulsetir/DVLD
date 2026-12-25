from django.urls import path

from . import views as v

urlpatterns = [
    path("people/", v.people, name="people"),
    path("people/add/", v.person_form, name="person_add"),
    path("people/<int:pk>/edit/", v.person_form, name="person_edit"),
]
