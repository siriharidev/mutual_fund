
from django import forms
from django.core.exceptions import ValidationError

from .models import InvestmentTransaction, MutualFund


class FundChoiceField(forms.ModelChoiceField):

    def label_from_instance(self, obj):
        return f"{obj.scheme_name} ({obj.scheme_code})"


class InvestmentTransactionForm(forms.ModelForm):

    fund = FundChoiceField(
        queryset=MutualFund.objects.filter(
            is_active=True
        ).order_by("scheme_name"),

        widget=forms.Select(
            attrs={
                "class": "form-select fund-search",
                "data-placeholder": "Search scheme name or code..."
            }
        ),

        empty_label="Search and select a mutual fund"
    )

    class Meta:
        model = InvestmentTransaction

        fields = [
            "fund",
            "transaction_type",
            "transaction_date",
            "amount",
            "nav",
            "units",
            "reference_number",
            "notes",
        ]

        widgets = {
            "transaction_date": forms.DateInput(
                attrs={
                    "type": "date",
                    "class": "form-control"
                }
            ),

            "transaction_type": forms.Select(
                attrs={"class": "form-select"}
            ),

            "amount": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "step": "0.01",
                    "min": "0.01"
                }
            ),

            "nav": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "step": "0.000001",
                    "min": "0.000001"
                }
            ),

            "units": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "step": "0.000001",
                    "min": "0.000001"
                }
            ),

            "reference_number": forms.TextInput(
                attrs={"class": "form-control"}
            ),

            "notes": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3
                }
            ),
        }

    def clean(self):

        cleaned_data = super().clean()

        amount = cleaned_data.get("amount")
        nav = cleaned_data.get("nav")
        units = cleaned_data.get("units")

        if amount is not None and amount <= 0:
            self.add_error(
                "amount",
                "Amount must be positive."
            )

        if nav is not None and nav <= 0:
            self.add_error(
                "nav",
                "NAV must be positive."
            )

        if units is not None and units <= 0:
            self.add_error(
                "units",
                "Units must be positive."
            )

        if (
            amount is not None
            and nav is not None
            and units is not None
            and amount > 0
            and nav > 0
            and units > 0
        ):

            expected_units = amount / nav

            if abs(expected_units - units) > 0.0001:
                self.add_error(
                    "units",
                    "Units should approximately equal amount divided by NAV."
                )

        return cleaned_data
