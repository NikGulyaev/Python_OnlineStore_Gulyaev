from django import forms
from .models import Product


class CartForm(forms.Form):
    product_id = forms.IntegerField(widget=forms.HiddenInput())
    quantity = forms.IntegerField(
        min_value=1, initial=1,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
    )

    def clean_product_id(self):
        product_id = self.cleaned_data['product_id']
        try:
            return Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            raise forms.ValidationError('Товар не найден или недоступен.')


class OrderForm(forms.Form):
    address = forms.CharField(
        max_length=255,
        label='Адрес доставки',
        widget=forms.TextInput(attrs={'class': 'form-control',
                                      'placeholder': 'Город, улица, дом, квартира'}),
        error_messages={'required': 'Адрес доставки обязателен.'},
    )
    comments = forms.CharField(
        required=False,
        label='Комментарий к заказу',
        max_length=500,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
    )