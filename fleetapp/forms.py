from django import forms
from .models import InspectionRequest,Vehicle
from django.contrib.auth.forms import AuthenticationForm
from .models import OtherExpenseRecord

class FleetLoginForm(AuthenticationForm):
    username = forms.EmailField(
        label="Email",
        widget=forms.EmailInput(attrs={
            "id": "email",
            "class": "form-control",
            "placeholder": "Enter Email",
            "autocomplete": "username",
            "required": True,
        }),
    )

    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "id": "password",
            "class": "form-control",
            "placeholder": "Enter Password",
            "autocomplete": "current-password",
            "required": True,
        }),
    )

class InspectionRequestForm(forms.ModelForm):
    class Meta:
        model = InspectionRequest
        fields = ['title', 'manager', 'inspection_type', 'status', 'vehicle', 'description']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Works only for ForeignKey / ModelChoiceField
        self.fields['inspection_type'].empty_label = "Select Inspection Type"
        self.fields['vehicle'].empty_label = "Select Vehicle"

        # Works for CharField choices (like 'manager')
        self.fields['manager'].choices = [("", "Select Inspection Manager")] + list(self.fields['manager'].choices)


class VehicleForm(forms.ModelForm):
    class Meta:
        model = Vehicle
        fields = '__all__'
        widgets = {
            'insurance_start': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'insurance_expiry': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'roadtax_last': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'permit_last': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'puc_last': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'reg_from': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'reg_to': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'fitness_end': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        }

class OtherExpenseRecordForm(forms.ModelForm):
    class Meta:
        model = OtherExpenseRecord
        fields = [
    "exp_reference_no",
    "exp_date_recorded",
    "exp_vehicle_label",
    "exp_vehicle_tag",
    "exp_category_label",
    "exp_description_title",
    "exp_total_value",
    "exp_odometer_reading",
    "exp_bill_number",
    "exp_bill_attachment",
    "exp_driver_ref",
]

        def clean_exp_total_value(self):
          amount = self.cleaned_data["exp_total_value"]
          if amount <= 0:
            raise forms.ValidationError("Expense amount must be greater than zero.")
          return amount