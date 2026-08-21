from django import forms
from restaurant.models import Restaurant


class RestaurantAdminRegistrationForm(forms.Form):

    first_name = forms.CharField(
        max_length=100,
        label="First Name"
    )

    username = forms.CharField(
        max_length=150,
        label="Username"
    )

    email = forms.EmailField(
        label="Email"
    )

    password = forms.CharField(
        widget=forms.PasswordInput,
        label="Password"
    )

    phone = forms.CharField(
        max_length=15,
        label="Phone Number"
    )

    address = forms.CharField(
        widget=forms.Textarea,
        label="Address"
    )

    restaurant = forms.ModelChoiceField(
        queryset=Restaurant.objects.all(),
        label="Restaurant",
        empty_label="Select Restaurant"
    )