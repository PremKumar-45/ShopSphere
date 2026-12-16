from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


def _style(form, placeholders):
    """Give every field a placeholder so the CSS can render modern floating-style inputs."""
    for name, field in form.fields.items():
        field.widget.attrs.setdefault('placeholder', placeholders.get(name, field.label or name.replace('_', ' ').title()))
        field.widget.attrs.setdefault('autocomplete', 'off')


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'username', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in ('first_name', 'last_name'):
            self.fields[f].required = True
        _style(self, {'first_name': 'First name', 'last_name': 'Last name', 'email': 'Email address',
                      'username': 'Choose a username', 'password1': 'Create a password', 'password2': 'Repeat the password'})

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self, {'username': 'Username', 'first_name': 'First name', 'last_name': 'Last name', 'email': 'Email address'})

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if email and User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Another account already uses this email.')
        return email
