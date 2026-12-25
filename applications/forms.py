from django import forms

from core.forms import DateInput, Styled

from .models import Application
from .services import age_on


class ApplicationForm(Styled, forms.ModelForm):
    required_fee = forms.DecimalField(min_value=0, max_digits=10, decimal_places=2)

    class Meta:
        model = Application
        fields = ["person", "license_class", "application_date", "required_fee"]
        widgets = {"application_date": DateInput}

    def clean(self):
        data = super().clean()
        p, k, d = [data.get(x) for x in ("person", "license_class", "application_date")]
        if p and k and d and age_on(p.birth_date, d) < k.minimum_age:
            self.add_error(
                "license_class", "Applicant does not meet the minimum age requirement."
            )
        return data
