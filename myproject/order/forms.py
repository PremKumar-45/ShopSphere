import re

from django import forms


class CheckoutForm(forms.Form):
    name = forms.CharField(max_length=100, label='Full name')
    phone = forms.CharField(max_length=15, label='Phone number')
    address = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), label='Address')
    city = forms.CharField(max_length=100)
    state = forms.CharField(max_length=100)
    pincode = forms.CharField(max_length=10, label='Pincode')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        hints = {'name': 'Enter your full name', 'phone': '10-digit mobile number', 'address': 'House no., street, area',
                 'city': 'City', 'state': 'State', 'pincode': '6-digit pincode'}
        for n, f in self.fields.items():
            f.widget.attrs['placeholder'] = hints[n]
        self.fields['phone'].widget.attrs.update({'inputmode': 'numeric', 'autocomplete': 'tel'})
        self.fields['pincode'].widget.attrs.update({'inputmode': 'numeric', 'autocomplete': 'postal-code'})

    def clean_name(self):
        return self.cleaned_data['name'].strip()

    def clean_phone(self):
        digits = re.sub(r'[\s\-+]', '', self.cleaned_data['phone'])
        if digits.startswith('91') and len(digits) == 12:
            digits = digits[2:]
        if not re.fullmatch(r'[6-9]\d{9}', digits):
            raise forms.ValidationError('Enter a valid 10-digit mobile number.')
        return digits

    def clean_pincode(self):
        pin = self.cleaned_data['pincode'].strip()
        if not re.fullmatch(r'[1-9]\d{5}', pin):
            raise forms.ValidationError('Enter a valid 6-digit pincode.')
        return pin
