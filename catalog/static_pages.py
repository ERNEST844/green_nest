import logging

from django import forms
from django.conf import settings
from django.contrib import messages
from django.core.mail import EmailMessage
from django.shortcuts import redirect, render

logger = logging.getLogger(__name__)


class ContactForm(forms.Form):
    name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'autocomplete': 'name'}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control', 'autocomplete': 'email'}),
    )
    phone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'autocomplete': 'tel'}),
    )
    order_number = forms.CharField(
        max_length=20,
        required=False,
        label='Order number (if it is about an order)',
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    message = forms.CharField(
        max_length=2000,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
    )


def about_view(request):
    return render(request, 'catalog/about.html')


def faq_view(request):
    return render(request, 'catalog/faq.html')


def contact_view(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            body = (
                f"Name: {data['name']}\n"
                f"Email: {data['email']}\n"
                f"Phone: {data['phone'] or 'not given'}\n"
                f"Order number: {data['order_number'] or 'not given'}\n\n"
                f"{data['message']}"
            )
            try:
                EmailMessage(
                    subject='New message from the Green Nest contact form',
                    body=body,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    to=[settings.CONTACT_EMAIL],
                    reply_to=[data['email']],
                ).send(fail_silently=False)
            except Exception:
                logger.exception('Contact form email could not be sent.')
                messages.error(
                    request,
                    'Sorry, we could not send your message just now. '
                    f'Please email us directly at {settings.CONTACT_EMAIL}.',
                )
            else:
                messages.success(request, 'Thank you! Your message has been sent. We will reply as soon as we can.')
                return redirect('catalog:contact')
    else:
        initial = {}
        if request.user.is_authenticated:
            initial = {
                'name': request.user.get_full_name() or request.user.get_username(),
                'email': request.user.email,
            }
        form = ContactForm(initial=initial)
    return render(request, 'catalog/contact.html', {'form': form})
