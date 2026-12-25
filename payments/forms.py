from decimal import Decimal

from django import forms

from core.forms import Styled


class PaymentForm(Styled, forms.Form):
    amount = forms.DecimalField(
        min_value=Decimal("0.01"), max_digits=10, decimal_places=2
    )
