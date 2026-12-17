from django.shortcuts import render

from rest_framework.viewsets import ModelViewSet

from .models import Customer, Location, Product, Order, OrderItem
from .serializers import CustomerSerializer, LocationSerializer, ProductSerializer, OrderSerializer, OrderItemSerializer

# Create your views here.
def home(request):
    return HttpResponse("Welcome to Order Management System.")

class CustomerViewSet(ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer

class LocationViewSet(ModelViewSet):
    queryset = Location.objects.all()
    serializer_class = LocationSerializer

class ProductViewSet(ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer

class OrderViewSet(ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer

class OrderItemViewSet(ModelViewSet):
    queryset = OrderItem.objects.all()
    serializer_class = OrderItemSerializer

