from django import forms
from restaurant.models import Restaurant


class RestaurantAdminRegistrationForm(forms.Form):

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

    restaurant = forms.ModelChoiceField(
        queryset=Restaurant.objects.all(),
        label="Restaurant",
        empty_label="Select Restaurant"
    )
    
    



# FORGOT PASSWORD FORM

class ForgotPasswordForm(forms.Form):

    email = forms.EmailField(
        label="Email Address",
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "placeholder": "Enter your registered email",
                "autocomplete": "email",
            }
        )
    )


# RESET PASSWORD FORM

class ResetPasswordForm(forms.Form):

    new_password = forms.CharField(
        label="New Password",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Enter new password",
                "autocomplete": "new-password",
            }
        )
    )

    confirm_password = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Confirm new password",
                "autocomplete": "new-password",
            }
        )
    )

    def clean(self):

        cleaned_data = super().clean()

        new_password = cleaned_data.get("new_password")
        confirm_password = cleaned_data.get("confirm_password")

        if new_password and len(new_password) < 8:
            raise forms.ValidationError(
                "Password must be at least 8 characters long."
            )

        if (
            new_password
            and confirm_password
            and new_password != confirm_password
        ):
            raise forms.ValidationError(
                "Passwords do not match."
            )

        return cleaned_data