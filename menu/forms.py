from django import forms
from .models import Menu


class MenuForm(forms.ModelForm):
    class Meta:
        model = Menu
        fields = [
            "restaurant",
            "category",
            "dish_name",
            "dish_details",
            "dish_price",
            "dish_image",
            "is_available",
        ]

        widgets = {
            "restaurant": forms.Select(
                attrs={"class": "form-select"}
            ),

            "category": forms.Select(
                attrs={"class": "form-select"}
            ),

            "dish_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter dish name",
                }
            ),

            "dish_details": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter dish details",
                    "rows": 4,
                }
            ),

            "dish_price": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter price",
                    "step": "0.01",
                    "min": "0",
                }
            ),

            "dish_image": forms.ClearableFileInput(
                attrs={"class": "form-control"}
            ),

            "is_available": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }