from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.db.models import Sum

from .models import (
    Product,
    Category,
    Cart,
    CartItem,
    Order,
    OrderItem,
    Customer,
    StockBalance)
from users.forms import CustomUserCreationForm
from .forms import OrderForm


def home(request):
    return render(request, 'shop/home.html')


def product_list(request):
    products = Product.objects.all()
    return render(request, 'shop/product_list.html', {'products': products})


def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    return render(request, 'shop/product_detail.html', {'product': product})


def category_list(request):
    categories = Category.objects.all()
    return render(request, 'shop/category_list.html', {'categories': categories})


@login_required
def add_to_cart(request, product_id):
    if request.method != 'POST':
        return redirect('shop:product_detail', product_id=product_id)

    product = get_object_or_404(Product, id=product_id)
    quantity = int(request.POST.get('quantity', 1))

    # требование заказчика: нельзя заказать больше, чем есть на складе
    if quantity > product.stock_quantity:
        messages.error(request, f'На складе только {product.stock_quantity} шт.')
        return redirect('shop:product_detail', product_id=product.id)

    cart, _ = Cart.objects.get_or_create(user=request.user)
    item, created = CartItem.objects.get_or_create(
        cart=cart, product=product, defaults={'quantity': quantity})
    if not created:
        if item.quantity + quantity > product.stock_quantity:
            messages.error(request, f'Нельзя добавить больше: на складе всего {product.stock_quantity} шт.')
            return redirect('shop:cart')
        item.quantity += quantity
        item.save()

    messages.success(request, f'{product.name} добавлен в корзину!')
    return redirect('shop:cart')


@login_required
def cart_view(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    cart_items = cart.items.all()
    total = sum(i.quantity * i.product.price for i in cart_items)
    return render(request, 'shop/cart.html',
                  {'cart_items': cart_items, 'total': total})


@login_required
def checkout(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    cart_items = cart.items.all()
    if not cart_items:
        messages.info(request, 'Корзина пуста.')
        return redirect('shop:cart')

    if request.method == 'POST':
        form = OrderForm(request.POST)
        if form.is_valid():
            total = sum(i.quantity * i.product.price for i in cart_items)
            customer, _ = Customer.objects.get_or_create(
                email=request.user.email,
                defaults={'last_name': request.user.last_name,
                          'first_name': request.user.first_name,
                          'address': form.cleaned_data['address']},
            )
            customer.address = form.cleaned_data['address']
            customer.save()

            order = Order.objects.create(customer=customer, total_amount=total)
            for item in cart_items:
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
                    defaults={'quantity': item.product.stock_quantity},
                )
            cart.items.all().delete()
            messages.success(request, f'Заказ #{order.id} оформлен!')
            return redirect('shop:order_detail', order_id=order.id)
    else:
        form = OrderForm()
    return render(request, 'shop/checkout.html', {'form': form, 'cart_items': cart_items})


@login_required
def order_list(request):
    orders = Order.objects.filter(customer__email=request.user.email)
    return render(request, 'shop/order_list.html', {'orders': orders})


def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    return render(request, 'shop/order_detail.html', {'order': order})


def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Регистрация прошла успешно!')
            return redirect('shop:home')
    else:
        form = CustomUserCreationForm()
    return render(request, 'shop/register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        user = authenticate(request,
                            username=request.POST.get('username'),
                            password=request.POST.get('password'))
        if user is not None:
            login(request, user)
            return redirect('shop:home')
        messages.error(request, 'Неверное имя пользователя или пароль.')
    return render(request, 'shop/login.html')