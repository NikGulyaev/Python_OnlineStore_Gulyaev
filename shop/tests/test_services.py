from decimal import Decimal

from django.test import TestCase

from shop.models import Cart, Category, Product, StockBalance
from shop.services import (NotEnoughStock, add_to_cart, create_order_from_cart,
                           get_cart_total)
from users.models import User


class CartServiceTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name="Электроника")
        cls.product = Product.objects.create(
            name="Наушники",
            description="Тест",
            price=Decimal("100.00"),
            category=cls.category,
            stock_quantity=10,
        )
        cls.user = User.objects.create_user(
            username="tester", email="tester@example.com", password="x"
        )

    def test_add_to_cart(self):
        cart = Cart.objects.create(user=self.user)
        add_to_cart(cart, self.product, quantity=3)
        item = cart.items.get()
        self.assertEqual(item.quantity, 3)

    def test_add_to_cart_accumulates(self):
        cart = Cart.objects.create(user=self.user)
        add_to_cart(cart, self.product, quantity=3)
        add_to_cart(cart, self.product, quantity=2)
        self.assertEqual(cart.items.get().quantity, 5)

    def test_cannot_add_more_than_in_stock(self):
        cart = Cart.objects.create(user=self.user)
        with self.assertRaises(NotEnoughStock):
            add_to_cart(cart, self.product, quantity=11)
        # Ничего не добавилось
        self.assertEqual(cart.items.count(), 0)

    def test_cannot_add_zero(self):
        cart = Cart.objects.create(user=self.user)
        with self.assertRaises(ValueError):
            add_to_cart(cart, self.product, quantity=0)


class OrderServiceTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name="Книги")
        cls.book = Product.objects.create(
            name="Чистый код",
            description="Тест",
            price=Decimal("1200.00"),
            category=cls.category,
            stock_quantity=4,
        )
        cls.user = User.objects.create_user(
            username="buyer", email="buyer@example.com", password="x"
        )

    def test_checkout_creates_order_and_updates_stock(self):
        cart = Cart.objects.create(user=self.user)
        add_to_cart(cart, self.book, quantity=3)
        order = create_order_from_cart(cart, "ул. Тестовая, 1")
        self.book.refresh_from_db()

        self.assertEqual(order.total_amount, Decimal("3600.00"))
        self.assertEqual(order.status, "new")
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.customer.email, "buyer@example.com")
        # Склад списался синхронно в обеих моделях
        self.assertEqual(self.book.stock_quantity, 1)
        self.assertEqual(StockBalance.objects.get(product=self.book).quantity, 1)
        # Корзина очистилась
        self.assertEqual(cart.items.count(), 0)

    def test_empty_cart_raises(self):
        cart = Cart.objects.create(user=self.user)
        with self.assertRaises(ValueError):
            create_order_from_cart(cart, "адрес")

    def test_cart_total(self):
        cart = Cart.objects.create(user=self.user)
        add_to_cart(cart, self.book, quantity=2)
        self.assertEqual(get_cart_total(cart), Decimal("2400.00"))
