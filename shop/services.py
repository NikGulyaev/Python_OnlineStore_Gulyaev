from django.db import transaction

from shop.models import CartItem, Customer, Order, OrderItem, StockBalance


class NotEnoughStock(Exception):
    """Попытка добавить или заказать больше, чем есть на складе."""


def add_to_cart(cart, product, quantity):
    """Добавляет товар в корзину с учётом уже лежащего там количества.

    Raises:
        ValueError: если количество не положительное.
        NotEnoughStock: если в корзине окажется больше, чем есть на складе.
    """
    if quantity < 1:
        raise ValueError("Количество должно быть положительным")

    item = cart.items.filter(product=product).first()
    in_cart = item.quantity if item else 0
    if in_cart + quantity > product.stock_quantity:
        raise NotEnoughStock(f"На складе только {product.stock_quantity} шт.")

    if item is None:
        item = CartItem.objects.create(cart=cart, product=product, quantity=quantity)
    else:
        item.quantity += quantity
        item.save()
    return item


def get_cart_items(cart):
    """Возвращает список позиций корзины с подгруженными товарами."""
    return list(cart.items.select_related("product"))


def get_cart_total(cart):
    """Считает суммарную стоимость позиций корзины."""
    return sum(item.quantity * item.product.price for item in get_cart_items(cart))


def create_order_from_cart(cart, address):
    """Оформляет заказ из корзины: создаёт заказ, списывает склад, чистит корзину.

    Выполняется в одной транзакции: при сбое посреди цикла склад
    не останется наполовину списанным.

    Raises:
        ValueError: если корзина пуста.
    """
    items = get_cart_items(cart)
    if not items:
        raise ValueError("Корзина пуста")

    with transaction.atomic():
        customer, _ = Customer.objects.get_or_create(
            email=cart.user.email,
            defaults={
                "last_name": cart.user.last_name,
                "first_name": cart.user.first_name,
            },
        )
        customer.address = address
        customer.save()

        order = Order.objects.create(
            customer=customer,
            total_amount=get_cart_total(cart),
        )
        for item in items:
            OrderItem.objects.create(
                order=order,
                product=item.product,
                quantity=item.quantity,
                price=item.product.price,
            )
            item.product.stock_quantity -= item.quantity
            item.product.save()
            StockBalance.objects.update_or_create(
                product=item.product,
                defaults={"quantity": item.product.stock_quantity},
            )
        cart.items.all().delete()
    return order
