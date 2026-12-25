from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from core.forms import Styled

from .roles import ROLES, role_of


class LoginForm(Styled, AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if role_of(user) is None:
            raise ValidationError(
                self.error_messages["invalid_login"],
                code="invalid_login",
                params={"username": self.username_field.verbose_name},
            )


class EmployeeForm(Styled, forms.ModelForm):
    role = forms.ChoiceField(choices=[(r, r) for r in ROLES])
    password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        help_text="Required for new accounts.",
    )

    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "role",
            "is_active",
            "password",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["is_active"].initial = True
        if self.instance.pk:
            self.fields["role"].initial = role_of(self.instance)
            self.fields.pop("password")
        else:
            self.fields["password"].required = True
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True

    def clean(self):
        data = super().clean()
        if data.get("password"):
            u = User(
                username=data.get("username"),
                first_name=data.get("first_name"),
                last_name=data.get("last_name"),
            )
            try:
                password_validation.validate_password(data["password"], u)
            except ValidationError as e:
                self.add_error("password", e)
        return data
