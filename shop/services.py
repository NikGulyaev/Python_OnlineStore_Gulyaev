from django.db import transaction
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect

from shop.models import CartItem, Customer, Order, OrderItem, StockBalance


class NotEnoughStock(Exception):
    """Попытка заказать больше, чем есть на складе."""


def add_to_cart(cart, product, quantity):
    """Добавляет товар в корзину с проверкой остатка."""
    if quantity < 1:
        raise ValueError('Количество должно быть положительным')
    if quantity > product.stock_quantity:
        raise NotEnoughStock(
            f'На складе только {product.stock_quantity} шт.')
    item, _ = CartItem.objects.get_or_create(
        cart=cart, product=product, defaults={'quantity': 0},
    )
    item.quantity += quantity
    item.save()
    return item


def get_cart_items(cart):
    return list(cart.items.select_related('product'))


def get_cart_total(cart):
    return sum(
        item.quantity * item.product.price for item in get_cart_items(cart)
    )


def create_order_from_cart(cart, address):
    """Оформляет заказ из корзины: списывает склад, чистит корзину."""
    items = get_cart_items(cart)
    if not items:
        raise ValueError('Корзина пуста')
    with transaction.atomic():
        customer, _ = Customer.objects.get_or_create(email=cart.user.email)
        customer.address = address
        customer.save()
        order = Order.objects.create(
            customer=customer, total_amount=get_cart_total(cart),
        )
        for item in items:
            OrderItem.objects.create(
                order=order, product=item.product,
                quantity=item.quantity, price=item.product.price,
            )
            item.product.stock_quantity -= item.quantity
            item.product.save()
            StockBalance.objects.update_or_create(
                product=item.product,
                defaults={'quantity': item.product.stock_quantity},
            )
        cart.items.all().delete()
    return order