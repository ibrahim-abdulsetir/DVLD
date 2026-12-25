from django.urls import path

from . import views as v

urlpatterns = [
    path("payments/", v.payments, name="payments"),
    path("payments/receipt/<int:pk>/", v.receipt, name="receipt"),
]
