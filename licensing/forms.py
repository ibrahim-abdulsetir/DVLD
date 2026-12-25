from django import forms

from core.forms import Styled

from .models import LicenseClass


class LicenseClassForm(Styled, forms.ModelForm):
    class_name = forms.ChoiceField(
        choices=[(code, code) for code in ("A", "B", "C", "D")], label="Class code"
    )
    minimum_age = forms.IntegerField(min_value=18)
    validity_years = forms.IntegerField(min_value=1)

    class Meta:
        model = LicenseClass
        fields = ["class_name", "minimum_age", "validity_years"]
        labels = {"class_name": "Class code", "validity_years": "Validity (years)"}
