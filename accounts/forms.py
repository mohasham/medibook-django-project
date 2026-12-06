from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import User


class BootstrapFormMixin:
    """Adds Bootstrap's "form-control" class to every field's input.
    Django renders plain inputs by default, which is why they looked tiny."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"


class PatientRegistrationForm(BootstrapFormMixin, UserCreationForm):
    # UserCreationForm already handles password + confirmation and hashing.
    class Meta(UserCreationForm.Meta):
        model = User
        # "role" is deliberately NOT here, so nobody can pick doctor/admin
        # by editing the form in their browser.
        fields = ("username", "first_name", "last_name", "email", "phone")

    # Fields the model allows to be empty, but a patient sign-up must fill:
    # - names: shown in the navbar and to doctors instead of the username
    # - email: needed for appointment reminders (step 9)
    # Phone stays optional.
    REQUIRED_ON_SIGNUP = ("first_name", "last_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in self.REQUIRED_ON_SIGNUP:
            # Validated by Django on submit, and adds the HTML "required"
            # attribute that screen readers announce.
            self.fields[name].required = True

        # Shorter hints. The red * already says a field is required,
        # so the word "Required." is dropped from the username hint.
        # The rules themselves are unchanged and still enforced.
        self.fields["username"].help_text = "Letters, digits and @/./+/-/_ only."
        self.fields["password1"].help_text = "At least 8 characters."
        self.fields["password2"].help_text = ""

    def save(self, commit=True):
        user = super().save(commit=False)
        # Always a patient, whatever the submitted data says.
        user.role = User.Role.PATIENT
        if commit:
            user.save()
        return user


class StyledAuthenticationForm(BootstrapFormMixin, AuthenticationForm):
    """Django's login form with the same Bootstrap styling."""