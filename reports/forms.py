from django import forms

from core.forms import DateInput, Styled


class ReportForm(Styled, forms.Form):
    report_type = forms.ChoiceField(
        choices=[("class_summary", "Applications by license class")]
    )
    start = forms.DateField(widget=DateInput, label="Submitted from")
    end = forms.DateField(widget=DateInput, label="Submitted through")

    def clean(self):
        data = super().clean()
        if data.get("start") and data.get("end") and data["end"] < data["start"]:
            self.add_error("end", "The end date must be on or after the start date.")
        return data
