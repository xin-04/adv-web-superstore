from django.urls import path
from django.views.generic import TemplateView
from .views import CustomerListAPIView

urlpatterns = [
    path('api/customers/', CustomerListAPIView.as_view(), name='customer-list'),
    path('customers/', TemplateView.as_view(template_name='customer_list.html'), name='customer-page'),
]