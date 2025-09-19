from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    # Customer Facing URL
    path('', views.menu, name='menu'),

    # Counter Portal URLs
    path('counter/dashboard/', views.counter_dashboard, name='dashboard'),
    path('counter/login/', auth_views.LoginView.as_view(template_name='core/login.html'), name='login'),
    path('counter/logout/', views.logout_view, name='logout'),
    
    # This is the line that defines the URL named 'register'
    path('counter/register/', views.register_view, name='register'),
    
    path('counter/add-item/', views.add_item_view, name='add_item'),
    path('counter/manage-menu/', views.manage_menu_view, name='manage_menu'),
    path('counter/edit-item/<int:item_id>/', views.edit_item_view, name='edit_item'),
    path('counter/delete-item/<int:item_id>/', views.delete_item_view, name='delete_item'),


   path('cart/add/', views.add_to_cart, name='add_to_cart'),
    path('cart/', views.view_cart, name='view_cart'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('cart/decrease/<int:item_id>/', views.decrease_cart_item, name='decrease_cart_item'),
    path('cart/increase/<int:item_id>/', views.increase_cart_item, name='increase_cart_item'),


    path('checkout/', views.checkout, name='checkout'),
    path('order/success/<int:order_id>/', views.order_success, name='order_success'),

    path('counter/manage-categories/', views.manage_categories_view, name='manage_categories'),
    path('counter/track-orders/', views.track_orders_view, name='track_orders'),
    path('item/<int:item_id>/', views.food_item_detail, name='food_item_detail'),

    
]