from django.contrib.auth.models import Group, User
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404

from .roles import ROLES


def employee_target(actor, pk, *, lock=False):
    qs = User.objects.select_for_update() if lock else User.objects
    employee = get_object_or_404(qs, pk=pk)
    if employee == actor or (employee.is_superuser and not actor.is_superuser):
        raise PermissionDenied
    return employee


@transaction.atomic
def save_employee(employee, role, password=None):
    if not employee.pk:
        employee.set_password(password)
    employee.save()
    employee.groups.remove(*Group.objects.filter(name__in=ROLES))
    employee.groups.add(Group.objects.get(name=role))
    return employee


@transaction.atomic
def set_active(actor, pk, target):
    if target not in ("0", "1"):
        raise PermissionDenied
    employee = employee_target(actor, pk, lock=True)
    employee.is_active = target == "1"
    employee.save(update_fields=["is_active"])
    return employee
