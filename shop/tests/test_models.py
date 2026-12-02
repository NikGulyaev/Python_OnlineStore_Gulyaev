from decimal import Decimal

from django.test import TestCase

from shop.models import (Cart, CartItem, Category, Customer,
                         Product, StockBalance)
from users.models import User


class BaseModelTestCase(TestCase):
    """Общие тестовые данные для всех сценариев."""

    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name="Электроника")
        cls.product = Product.objects.create(
            name="Наушники беспроводные",
            description="Наушники с шумоподавлением",
            price=Decimal("4990.00"),
            category=cls.category,
            stock_quantity=10,
        )
        cls.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpass123",
        )


class ProductModelTest(BaseModelTestCase):

    def test_str_returns_name(self):
        self.assertEqual(str(self.product), "Наушники беспроводные")

    def test_stock_quantity_default_zero(self):
        product = Product.objects.create(
            name="Чистый код",
            description="Классика о программировании",
            price=Decimal("1200.00"),
            category=self.category,
        )
        self.assertEqual(product.stock_quantity, 0)


class CustomerModelTest(BaseModelTestCase):

    def test_str_with_name(self):
        customer = Customer.objects.create(
            last_name="Иванов",
            first_name="Иван",
            address="ул. Ленина, 1",
            email="ivanov@example.com",
        )
        self.assertEqual(str(customer), "Иванов Иван")

    def test_str_falls_back_to_email(self):
        """Клиент без имени не должен отображаться пустой строкой."""
        customer = Customer.objects.create(
            last_name="",
            first_name="",
            address="ул. Ленина, 1",
            email="test@example.com",
        )
        self.assertEqual(str(customer), "test@example.com")


class CartModelTest(BaseModelTestCase):

    def test_cart_items_accumulate(self):
        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, product=self.product, quantity=3)
        items = cart.items.all()
        self.assertEqual(items.count(), 1)
        self.assertEqual(items[0].product, self.product)
        self.assertEqual(items[0].quantity, 3)

    def test_deleting_cart_removes_items(self):
        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, product=self.product, quantity=2)
        cart.delete()
        self.assertEqual(CartItem.objects.count(), 0)


class StockBalanceModelTest(BaseModelTestCase):

    def test_one_balance_per_product(self):
        balance = StockBalance.objects.create(product=self.product, quantity=10)
        self.assertEqual(str(balance), "Наушники беспроводные: 10 шт.")
        # Второй баланс на тот же товар создать нельзя — OneToOne
        with self.assertRaises(Exception):
            StockBalance.objects.create(product=self.product, quantity=5)
