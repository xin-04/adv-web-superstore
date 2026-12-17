from django.urls import path, include
from django.views.generic import TemplateView
from .views import home, CustomerViewSet, LocationViewSet, ProductViewSet, OrderViewSet, OrderItemViewSet

from rest_framework.routers import DefaultRouter

router = DefaultRouter()
router.register(r'customers', CustomerViewSet)
router.register(r'locations', LocationViewSet)
router.register(r'products', ProductViewSet)
router.register(r'orders', OrderViewSet)
router.register(r'order-items', OrderItemViewSet)

urlpatterns = [
    path("", home, name="home"),

    path("api/", include(router.urls)),

    path('customers/', TemplateView.as_view(template_name='customer_list.html'), name='customer-page'),
    path('locations/', TemplateView.as_view(template_name='location_list.html'), name='location-page'),
    path('products/', TemplateView.as_view(template_name='product_list.html'), name='product-page'),
    path('orders/', TemplateView.as_view(template_name='order_list.html'), name='order-page'),
    path('order-items/', TemplateView.as_view(template_name='order_item_list.html'), name='order-item-page'),
]