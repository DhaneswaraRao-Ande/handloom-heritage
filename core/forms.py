from django import forms
from .models import ContactMessage, NewsletterSubscriber


class ContactForm(forms.ModelForm):
    """Contact Us form backed by ContactMessage."""

    class Meta:
        model = ContactMessage
        fields = ('name', 'email', 'subject', 'message')
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your full name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'you@example.com'}),
            'subject': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'How can we assist you?'}),
            'message': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 5, 'placeholder': 'Ask about saree weaves, bulk gifting, or your order...'}
            ),
        }


class NewsletterForm(forms.ModelForm):
    """Newsletter subscription form."""

    class Meta:
        model = NewsletterSubscriber
        fields = ('email',)
        widgets = {
            'email': forms.EmailInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Enter your email address',
                    'aria-label': 'Email address for newsletter',
                }
            ),
        }
