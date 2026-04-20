from django.urls import path
from . import views

urlpatterns = [
    # Auth
    path('login/', views.login_view, name='login'),
    path('', views.login_view, name='home'),
    path('signup/', views.signup_view, name='signup'),
    path('logout/', views.logout_view, name='logout'),

    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),

    # Menu
    path('menu/', views.menu, name='menu'),

    # Tables
    path('tables/', views.tables, name='tables'),
    path('tables/<int:pk>/status/', views.table_update_status, name='table_update_status'),

    # Orders
    path('orders/', views.orders, name='orders'),
    path('orders/new/', views.order_create, name='order_create'),
    path('orders/<int:pk>/', views.order_detail, name='order_detail'),
    path('orders/<int:pk>/status/', views.order_update_status, name='order_update_status'),

    # Reservations
    path('reservations/', views.reservations, name='reservations'),
    path('reservations/new/', views.reservation_create, name='reservation_create'),
    path('reservations/<int:pk>/edit/', views.reservation_update, name='reservation_update'),
    path('reservations/<int:pk>/cancel/', views.reservation_cancel, name='reservation_cancel'),
]