from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from core.forms import DateInput, Styled

from .models import Person


class PersonForm(Styled, forms.ModelForm):
    class Meta:
        model = Person
        fields = ["national_id", "full_name", "birth_date"]
        widgets = {"birth_date": DateInput}

    def clean_national_id(self):
        v = self.cleaned_data["national_id"]
        if len(v) != 11 or not all("0" <= c <= "9" for c in v):
            raise ValidationError("Enter exactly 11 digits.")
        return v

    def clean_birth_date(self):
        v = self.cleaned_data["birth_date"]
        if v > timezone.localdate():
            raise ValidationError("Birth date cannot be in the future.")
        return v
