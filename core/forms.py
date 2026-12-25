from django import forms


class Styled:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            w = field.widget
            if isinstance(w, forms.RadioSelect):
                continue
            w.attrs["class"] = (
                "form-select"
                if isinstance(w, forms.Select)
                else "form-check-input"
                if isinstance(w, forms.CheckboxInput)
                else "form-control"
            )


class DateInput(forms.DateInput):
    input_type = "date"
