from django.urls import path

from . import views as v

urlpatterns = [
    path("classes/", v.classes, name="classes"),
    path("classes/add/", v.class_form, name="class_add"),
    path("classes/<int:pk>/edit/", v.class_form, name="class_edit"),
    path("classes/<int:pk>/delete/", v.class_delete, name="class_delete"),
    path("issuance/", v.issuance, name="issuance"),
]
