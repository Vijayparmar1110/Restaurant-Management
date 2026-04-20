from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import MenuItem, Category, Table, Order, OrderItem, Reservation
from .forms import (
    LoginForm, SignupForm, OrderForm, OrderItemForm,
    ReservationForm, TableForm
)


# ─── Auth ────────────────────────────────────────────────────────────────────

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = LoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data['username'],
            password=form.cleaned_data['password']
        )
        if user:
            login(request, user)
            return redirect('dashboard')
        messages.error(request, 'Invalid username or password.')
    return render(request, 'login.html', {'form': form})


def signup_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = SignupForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'Account created! Welcome.')
        return redirect('dashboard')
    return render(request, 'signup.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


# ─── Dashboard ───────────────────────────────────────────────────────────────

@login_required
def dashboard(request):
    context = {
        'total_tables': Table.objects.count(),
        'available_tables': Table.objects.filter(status='available').count(),
        'active_orders': Order.objects.filter(status__in=['pending', 'preparing']).count(),
        'todays_reservations': Reservation.objects.filter(status='confirmed').count(),
        'recent_orders': Order.objects.order_by('-created_at')[:5],
    }
    return render(request, 'dashboard.html', context)


# ─── Menu ─────────────────────────────────────────────────────────────────────

@login_required
def menu(request):
    categories = Category.objects.all()
    cat_id = request.GET.get('category')
    items = MenuItem.objects.filter(is_available=True)
    if cat_id:
        items = items.filter(category_id=cat_id)
    return render(request, 'menu.html', {
        'items': items,
        'categories': categories,
        'selected_cat': cat_id,
    })


# ─── Tables ───────────────────────────────────────────────────────────────────

@login_required
def tables(request):
    all_tables = Table.objects.all().order_by('number')
    return render(request, 'tables.html', {'tables': all_tables})


@login_required
def table_update_status(request, pk):
    table = get_object_or_404(Table, pk=pk)
    if request.method == 'POST':
        table.status = request.POST.get('status', table.status)
        table.save()
        messages.success(request, f'Table {table.number} status updated.')
    return redirect('tables')


# ─── Orders ───────────────────────────────────────────────────────────────────

@login_required
def orders(request):
    status_filter = request.GET.get('status', '')
    all_orders = Order.objects.prefetch_related('orderitem_set__menu_item').order_by('-created_at')
    if status_filter:
        all_orders = all_orders.filter(status=status_filter)
    return render(request, 'orders.html', {
        'orders': all_orders,
        'status_filter': status_filter,
        'status_choices': Order.STATUS_CHOICES,
    })


@login_required
def order_create(request):
    tables_qs = Table.objects.filter(status='available')
    menu_items = MenuItem.objects.filter(is_available=True)

    if request.method == 'POST':
        table_id = request.POST.get('table')
        customer_name = request.POST.get('customer_name', '')
        notes = request.POST.get('notes', '')
        item_ids = request.POST.getlist('item_ids')
        quantities = request.POST.getlist('quantities')

        order = Order.objects.create(
            table_id=table_id if table_id else None,
            customer_name=customer_name,
            created_by=request.user,
            notes=notes,
        )

        for item_id, qty in zip(item_ids, quantities):
            try:
                qty = int(qty)
                if qty > 0:
                    menu_item = MenuItem.objects.get(pk=item_id)
                    OrderItem.objects.create(
                        order=order,
                        menu_item=menu_item,
                        quantity=qty,
                    )
            except (MenuItem.DoesNotExist, ValueError):
                continue

        # Mark table as occupied
        if table_id:
            Table.objects.filter(pk=table_id).update(status='occupied')

        messages.success(request, f'Order #{order.id} created successfully!')
        return redirect('orders')

    return render(request, 'order_create.html', {
        'tables': tables_qs,
        'menu_items': menu_items,
    })


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order, pk=pk)
    return render(request, 'order_detail.html', {'order': order})


@login_required
def order_update_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        order.status = request.POST.get('status', order.status)
        order.save()
        # Free up table if delivered/cancelled
        if order.status in ('delivered', 'cancelled') and order.table:
            order.table.status = 'available'
            order.table.save()
        messages.success(request, f'Order #{order.id} status updated to {order.status}.')
    return redirect('orders')


# ─── Reservations ─────────────────────────────────────────────────────────────

@login_required
def reservations(request):
    all_res = Reservation.objects.order_by('-date', '-time')
    return render(request, 'reservations.html', {'reservations': all_res})


@login_required
def reservation_create(request):
    form = ReservationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        reservation = form.save(commit=False)
        # Basic conflict check
        conflict = Reservation.objects.filter(
            table=reservation.table,
            date=reservation.date,
            time=reservation.time,
            status='confirmed'
        ).exists()
        if conflict:
            messages.error(request, 'That table is already reserved at that time.')
        else:
            reservation.save()
            # Mark table reserved
            if reservation.table:
                reservation.table.status = 'reserved'
                reservation.table.save()
            messages.success(request, 'Reservation created!')
            return redirect('reservations')
    return render(request, 'reservation_form.html', {'form': form, 'title': 'New Reservation'})


@login_required
def reservation_update(request, pk):
    res = get_object_or_404(Reservation, pk=pk)
    form = ReservationForm(request.POST or None, instance=res)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Reservation updated.')
        return redirect('reservations')
    return render(request, 'reservation_form.html', {'form': form, 'title': 'Edit Reservation'})


@login_required
def reservation_cancel(request, pk):
    res = get_object_or_404(Reservation, pk=pk)
    res.status = 'cancelled'
    res.save()
    if res.table:
        res.table.status = 'available'
        res.table.save()
    messages.success(request, 'Reservation cancelled.')
    return redirect('reservations')