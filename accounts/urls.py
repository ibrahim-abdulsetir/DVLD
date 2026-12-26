from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views as v

urlpatterns = [
    path("", v.home, name="home"),
    path("login/", v.StaffLogin.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("employees/", v.employees, name="employees"),
    path("employees/add/", v.employee_form, name="employee_add"),
    path("employees/<int:pk>/edit/", v.employee_form, name="employee_edit"),
    path("employees/<int:pk>/status/", v.employee_toggle, name="employee_toggle"),
    path("employees/<int:pk>/delete/", v.employee_delete, name="employee_delete"),
]
