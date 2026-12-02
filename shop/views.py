from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from users.forms import CustomUserCreationForm

from . import services
from .forms import OrderForm
from .models import Cart, Category, Order, Product


def home(request):
    """Главная страница магазина."""
    return render(request, "shop/home.html")


def product_list(request):
    """Каталог товаров со списком всех позиций."""
    products = Product.objects.all()
    return render(request, "shop/product_list.html", {"products": products})


def product_detail(request, product_id):
    """Страница одного товара по его идентификатору."""
    product = get_object_or_404(Product, id=product_id)
    return render(request, "shop/product_detail.html", {"product": product})


def category_list(request):
    """Список категорий товаров."""
    categories = Category.objects.all()
    return render(request, "shop/category_list.html", {"categories": categories})


@login_required
def add_to_cart(request, product_id):
    """Добавляет товар в корзину; проверку остатка делегирует сервису."""
    if request.method != "POST":
        return redirect("shop:product_detail", product_id=product_id)

    product = get_object_or_404(Product, id=product_id)
    try:
        quantity = int(request.POST.get("quantity", 1))
    except ValueError:
        messages.error(request, "Некорректное количество товара.")
        return redirect("shop:product_detail", product_id=product.id)

    cart, _ = Cart.objects.get_or_create(user=request.user)
    try:
        services.add_to_cart(cart, product, quantity)
    except services.NotEnoughStock:
        messages.error(
            request,
            f"Нельзя добавить больше: на складе всего {product.stock_quantity} шт.",
        )
        return redirect("shop:product_detail", product_id=product.id)

    messages.success(request, f"{product.name} добавлен в корзину!")
    return redirect("shop:cart")


@login_required
def cart_view(request):
    """Корзина пользователя с итоговой суммой."""
    cart, _ = Cart.objects.get_or_create(user=request.user)
    cart_items = services.get_cart_items(cart)
    return render(
        request,
        "shop/cart.html",
        {"cart_items": cart_items, "total": services.get_cart_total(cart)},
    )


@login_required
def checkout(request):
    """Оформляет заказ: валидирует форму и делегирует создание сервису."""
    cart, _ = Cart.objects.get_or_create(user=request.user)
    cart_items = services.get_cart_items(cart)
    if not cart_items:
        messages.info(request, "Корзина пуста.")
        return redirect("shop:cart")

    if request.method == "POST":
        form = OrderForm(request.POST)
        if form.is_valid():
            order = services.create_order_from_cart(cart, form.cleaned_data["address"])
            messages.success(request, f"Заказ #{order.id} оформлен!")
            return redirect("shop:order_detail", order_id=order.id)
    else:
        form = OrderForm()
    return render(request, "shop/checkout.html", {"form": form, "cart_items": cart_items})


@login_required
def order_list(request):
    """Список заказов текущего пользователя."""
    orders = Order.objects.filter(customer__email=request.user.email)
    return render(request, "shop/order_list.html", {"orders": orders})


@login_required
def order_detail(request, order_id):
    """Страница заказа; пользователь видит только свои заказы."""
    order = get_object_or_404(Order, id=order_id, customer__email=request.user.email)
    return render(request, "shop/order_detail.html", {"order": order})


def register(request):
    """Регистрация нового пользователя с автоматическим входом."""
    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Регистрация прошла успешно!")
            return redirect("shop:home")
    else:
        form = CustomUserCreationForm()
    return render(request, "shop/register.html", {"form": form})


def login_view(request):
    """Авторизация пользователя по имени и паролю."""
    if request.method == "POST":
        user = authenticate(
            request,
            username=request.POST.get("username"),
            password=request.POST.get("password"),
        )
        if user is not None:
            login(request, user)
            return redirect("shop:home")
        messages.error(request, "Неверное имя пользователя или пароль.")
    return render(request, "shop/login.html")
