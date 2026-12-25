from django import forms
from django.contrib.auth.models import User

from accounts.roles import EXAMINER
from applications.models import Application
from core.forms import DateInput, Styled

from .models import RESULTS, TESTS
from .services import SLOTS


class ScheduleForm(Styled, forms.Form):
    application = forms.ModelChoiceField(
        queryset=Application.objects.filter(status="Pending").select_related(
            "person", "license_class"
        )
    )
    test_type = forms.ChoiceField(choices=TESTS)
    examiner = forms.ModelChoiceField(
        queryset=User.objects.filter(is_active=True, groups__name=EXAMINER).order_by(
            "first_name", "last_name", "username"
        )
    )
    day = forms.DateField(widget=DateInput, label="Appointment date")
    slot = forms.ChoiceField(
        choices=[(s, s) for s in SLOTS], label="Available time", required=False
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["examiner"].label_from_instance = lambda u: (
            u.get_full_name() or u.username
        )


class ResultForm(Styled, forms.Form):
    result = forms.ChoiceField(choices=RESULTS, widget=forms.RadioSelect)
