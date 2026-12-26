from django.contrib.auth.models import Group, User
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.db.models.deletion import RestrictedError
from django.shortcuts import get_object_or_404

from .roles import ADMIN, ROLES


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


@transaction.atomic
def delete_employee(actor, pk):
    employee = employee_target(actor, pk, lock=True)
    if employee.is_superuser:
        raise PermissionDenied
    if employee.is_active:
        raise ValidationError("Deactivate the employee before deleting the account.")
    if employee.assigned_tests.exists():
        raise ValidationError(
            "This employee has assigned test history and cannot be deleted."
        )
    another_admin_exists = (
        User.objects.filter(Q(is_superuser=True) | Q(groups__name=ADMIN))
        .exclude(pk=employee.pk)
        .exists()
    )
    if employee.groups.filter(name=ADMIN).exists() and not another_admin_exists:
        raise ValidationError("Keep at least one administrator account.")
    try:
        employee.delete()
    except (IntegrityError, RestrictedError) as error:
        raise ValidationError(
            "This employee has related records and cannot be deleted."
        ) from error
