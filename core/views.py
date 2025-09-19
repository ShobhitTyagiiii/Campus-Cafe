# Standard Library Imports
from datetime import timedelta

# Django Imports
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q, Prefetch, Sum, F, Count
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

# Local Application Imports
from .models import FoodItem, Order, OrderItem, Category
from .forms import CustomUserCreationForm, FoodItemForm, CategoryForm

from .forms import ReviewForm
# =========================================
# CUSTOMER FACING VIEWS
# =========================================
def food_item_detail(request, item_id):
    item = get_object_or_404(FoodItem, id=item_id)
    reviews = item.reviews.all().order_by('-created_at')
    
    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.food_item = item
            review.save()
            messages.success(request, "Your review has been submitted!")
            return redirect('food_item_detail', item_id=item.id)
    else:
        form = ReviewForm()

    context = {
        'item': item,
        'reviews': reviews,
        'form': form
    }
    return render(request, 'core/food_item_detail.html', context)

def menu(request):
    query = request.GET.get('q')
    cart = request.session.get('cart', {})
    categories = []
    food_items = []

    if query:
        # SEARCH MODE
        food_items_qs = FoodItem.objects.filter(quantity__gt=0).filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        ).distinct()
        # Add the quantity from the cart directly to each item object
        for item in food_items_qs:
            item.quantity_in_cart = cart.get(str(item.id), 0)
        food_items = food_items_qs
    else:
        # BROWSE MODE
        categories_qs = Category.objects.prefetch_related(
            Prefetch('food_items', queryset=FoodItem.objects.filter(quantity__gt=0))
        ).filter(food_items__quantity__gt=0).distinct()
        # Add the quantity from the cart directly to each item object
        for category in categories_qs:
            for item in category.food_items.all():
                item.quantity_in_cart = cart.get(str(item.id), 0)
        categories = categories_qs

    context = {
        'categories': categories,
        'food_items': food_items,
        'search_query': query if query else '',
        # We no longer need to pass the raw cart dict
    }
    return render(request, 'core/menu.html', context)



def order_success(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    context = {'order': order}
    return render(request, 'core/order_success.html', context)

# =========================================
# CART & CHECKOUT VIEWS
# =========================================

def view_cart(request):
    cart = request.session.get('cart', {})
    cart_items = []
    total_price = 0
    
    for item_id, quantity in cart.items():
        item = get_object_or_404(FoodItem, id=int(item_id))
        subtotal = item.price * quantity
        cart_items.append({
            'item': item,
            'quantity': quantity,
            'subtotal': subtotal
        })
        total_price += subtotal
        
    context = {
        'cart_items': cart_items,
        'total_price': total_price
    }
    return render(request, 'core/cart.html', context)

def add_to_cart(request):
    if request.method == 'POST':
        item_id = request.POST.get('item_id')
        quantity = int(request.POST.get('quantity', 1))
        item = get_object_or_404(FoodItem, id=item_id)
        
        cart = request.session.get('cart', {})
        item_id_str = str(item.id)
        
        current_quantity = cart.get(item_id_str, 0)
        cart[item_id_str] = current_quantity + quantity
        
        request.session['cart'] = cart
        new_cart_total = sum(cart.values())
        return JsonResponse({'success': True, 'new_total': new_cart_total})
        
    return JsonResponse({'success': False})

def remove_from_cart(request, item_id):
    cart = request.session.get('cart', {})
    item_id_str = str(item_id)
    if item_id_str in cart:
        del cart[item_id_str]
        request.session['cart'] = cart
        messages.success(request, "Item removed from cart.")
    return redirect('view_cart')

def decrease_cart_item(request, item_id):
    cart = request.session.get('cart', {})
    item_id_str = str(item_id)
    if item_id_str in cart:
        if cart[item_id_str] > 1:
            cart[item_id_str] -= 1
        else:
            del cart[item_id_str]
        request.session['cart'] = cart
    return redirect('view_cart') # Corrected redirect

def increase_cart_item(request, item_id):
    cart = request.session.get('cart', {})
    item_id_str = str(item_id)
    if item_id_str in cart:
        cart[item_id_str] += 1
        request.session['cart'] = cart
    return redirect('view_cart') # Corrected redirect

@transaction.atomic
def checkout(request):
    if request.method != 'POST':
        return redirect('menu')

    cart = request.session.get('cart', {})
    customer_name = request.POST.get('customer_name')
    enrollment_number = request.POST.get('enrollment_number')

    if not cart or not customer_name:
        messages.error(request, "Cart is empty or name is missing.")
        return redirect('view_cart')

    try:
        total_price = 0
        items_for_order = []

        for item_id, quantity in cart.items():
            item = FoodItem.objects.get(id=int(item_id))
            if item.quantity < quantity:
                raise Exception(f"Not enough stock for {item.name}. Only {item.quantity} left.")
            
            total_price += item.price * quantity
            items_for_order.append({'item': item, 'quantity': quantity})
        
        order = Order.objects.create(
            customer_name=customer_name,
            enrollment_number=enrollment_number,
            payment_method='Pay at Counter', # Default payment method
            total_amount=total_price
        )

        for data in items_for_order:
            item = data['item']
            quantity = data['quantity']
            OrderItem.objects.create(order=order, food_item=item, quantity=quantity)
            item.quantity -= quantity
            item.save()

        request.session['cart'] = {}
        return redirect('order_success', order_id=order.id)
        
    except Exception as e:
        messages.error(request, str(e))
        return redirect('view_cart')

# =========================================
# COUNTER PORTAL & AUTH VIEWS
# =========================================

@login_required
def counter_dashboard(request):
    today = timezone.now().date()
    todays_orders = Order.objects.filter(created_at__date=today)
    todays_sales = todays_orders.aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    total_orders_today = todays_orders.count()
    
    seven_days_ago = today - timedelta(days=6)
    sales_by_day = Order.objects.filter(created_at__date__gte=seven_days_ago).extra(select={'day': 'date(created_at)'}).values('day').annotate(daily_sales=Sum('total_amount')).order_by('day')

    sales_labels = [(today - timedelta(days=i)).strftime('%b %d') for i in range(6, -1, -1)]
    sales_data = [0] * 7
    day_map = {label: i for i, label in enumerate(sales_labels)}
    for entry in sales_by_day:
        day_str = timezone.datetime.strptime(entry['day'], '%Y-%m-%d').strftime('%b %d')
        if day_str in day_map:
            sales_data[day_map[day_str]] = float(entry['daily_sales'])

    category_sales = Category.objects.annotate(total_revenue=Sum(F('food_items__orderitem__quantity') * F('food_items__price'))).filter(total_revenue__gt=0).order_by('-total_revenue')

    pie_chart_labels = [cs.name for cs in category_sales]
    pie_chart_data = [float(cs.total_revenue) for cs in category_sales]
    total_items = FoodItem.objects.filter(quantity__gt=0).count()
    
    context = {
        'todays_sales': todays_sales,
        'total_orders_today': total_orders_today,
        'total_items': total_items,
        'sales_labels': sales_labels,
        'sales_data': sales_data,
        'pie_chart_labels': pie_chart_labels,
        'pie_chart_data': pie_chart_data,
    }
    return render(request, 'core/counter_dashboard.html', context)

@login_required
def track_orders_view(request):
    if request.method == 'POST':
        order_id = request.POST.get('order_id')
        new_status = request.POST.get('new_status')
        if order_id and new_status:
            order = get_object_or_404(Order, id=order_id)
            order.status = new_status
            order.save()
            messages.success(request, f"Order #{order.id} status updated to '{new_status}'.")
            return redirect('track_orders')

    orders = Order.objects.all().order_by('-created_at')
    context = {'orders': orders}
    return render(request, 'core/track_orders.html', context)

@login_required
def manage_menu_view(request):
    food_items = FoodItem.objects.all().order_by('name')
    context = {'food_items': food_items}
    return render(request, 'core/manage_menu.html', context)

@login_required
def manage_categories_view(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, f"Category '{form.cleaned_data.get('name')}' created successfully.")
            return redirect('manage_categories')
    else:
        form = CategoryForm()
    categories = Category.objects.all().order_by('name')
    context = {'form': form, 'categories': categories}
    return render(request, 'core/manage_categories.html', context)

@login_required
def add_item_view(request):
    if request.method == 'POST':
        form = FoodItemForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, f"'{form.cleaned_data.get('name')}' was added to the menu.")
            return redirect('dashboard')
    else:
        form = FoodItemForm()
    context = {'form': form}
    return render(request, 'core/add_item.html', context)

@login_required
def edit_item_view(request, item_id):
    item = get_object_or_404(FoodItem, pk=item_id)
    if request.method == 'POST':
        form = FoodItemForm(request.POST, request.FILES, instance=item)
        if form.is_valid():
            form.save()
            messages.success(request, f"'{item.name}' was updated successfully.")
            return redirect('manage_menu')
    else:
        form = FoodItemForm(instance=item)
    context = {'form': form, 'item': item}
    return render(request, 'core/edit_item.html', context)

@login_required
def delete_item_view(request, item_id):
    item = get_object_or_404(FoodItem, pk=item_id)
    if request.method == 'POST':
        item_name = item.name
        item.delete()
        messages.success(request, f"'{item_name}' was successfully deleted.")
        return redirect('manage_menu')
    context = {'item': item}
    return render(request, 'core/delete_item.html', context)

@login_required
def register_view(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            submitted_key = form.cleaned_data.get('security_key')
            if submitted_key == settings.SECRET_REGISTRATION_KEY:
                user = form.save(commit=False)
                user.is_staff = True
                user.save()
                messages.success(request, 'New staff account created successfully!')
                return redirect('login')
            else:
                form.add_error('security_key', 'The security key is incorrect.')
    else:
        form = CustomUserCreationForm()
    context = {'form': form}
    return render(request, 'core/register.html', context)

def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out successfully.")
    return redirect('menu')