from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

# ['Row ID', 'Order ID', 'Order Date', 'Ship Date', 'Ship Mode', 
# 'Customer ID', 'Customer Name', 'Segment', 'Country', 'City', 
# 'State', 'Postal Code', 'Region', 'Product ID', 'Category', 
# 'Sub-Category', 'Product Name', 'Sales', 'Quantity', 'Discount', 'Profit']

# Create your models here.
class Customer(models.Model):
    class Segment(models.TextChoices):
        CONSUMER = 'Consumer'
        CORPORATE = "Corporate"
        HOME_OFFICE = "Home Office"

    customer_id = models.CharField(max_length=20, unique=True)
    customer_name = models.CharField(max_length=200, null=False, blank=False)
    segment = models.CharField(max_length=40, choices=Segment, default=Segment.CONSUMER)

    def __str__(self):
        return self.customer_name

class Location(models.Model):
    class Region(models.TextChoices):
        SOUTH = 'South'
        WEST = 'West'
        CENTRAL = 'Central'
        EAST = 'East'

    country = models.CharField(max_length=100, default='United States')
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=10)
    region = models.CharField(max_length=20, choices=Region, default=Region.SOUTH)

    class Meta:
        constraints=[
            models.UniqueConstraint(
                fields=['country','city','state','postal_code','region'],
                name='unique_location'
            )
        ]

    def __str__(self):
        return f'{self.city}, {self.state} {self.postal_code}'

class Product(models.Model):
    class Category(models.TextChoices):
        FURNITURE = 'Furniture'
        OFFICE_SUPPLIES = 'Office Supplies'
        TECHNOLOGY = 'Technology'

    product_id = models.CharField(max_length=50, db_index=True)
    category = models.CharField(max_length=100, choices=Category, default=Category.FURNITURE)
    sub_category = models.CharField(max_length=100)
    product_name = models.CharField(max_length=200, null=False, blank=False)

    class Meta:
        constraints=[
            models.UniqueConstraint(
                fields=['product_id','product_name'],
                name='unique_product'
            )
        ]

    def __str__(self):
        return self.product_name

class Order(models.Model):
    class ShipMode(models.TextChoices):
            SECOND_CLASS = 'Second Class'
            STANDARD_CLASS = 'Standard Class'
            FIRST_CLASS = 'First Class'
            SAME_DAY = 'Same Day'
    
    order_id = models.CharField(unique=True)
    order_date = models.DateField(null=False, blank=False)
    ship_date = models.DateField(null=False, blank=False)
    ship_mode = models.CharField(max_length=40, choices=ShipMode, default=ShipMode.FIRST_CLASS)

    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="order")
    location = models.ForeignKey(Location, on_delete=models.PROTECT, related_name="order")

    class Meta:
        constraints=[
            models.CheckConstraint(
                condition=models.Q(ship_date__gte=models.F('order_date')),
                name='ship_date_not_before_order_date'
            )
        ]

    def __str__(self):
        return self.order_id

class OrderItem(models.Model):
    # Keeping the source row number so i can trace back to the CSV
    row_id = models.IntegerField(unique=True)

    # Delete an Order will also remove the OrderItem
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items")

    sales = models.DecimalField(max_digits=10, decimal_places=4)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    discount = models.DecimalField(
        max_digits=5, 
        decimal_places=4,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)])
    profit = models.DecimalField(max_digits=10, decimal_places=4)

    class Meta:
        constraints=[
            models.CheckConstraint(
                condition=models.Q(discount__gte=0.0) & models.Q(discount__lte=1.0),
                name='discount_between_0_and_1'
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1),
                name='quantity_at_least_1'
            )
        ]

    def __str__(self):
        return f'{self.order} (row {self.row_id})'

# class OrderItemAttribute(models.Model):
#     key = models.CharField(max_length=100)
#     value = models.CharField(max_length=200)
#     orderItem = models.ManyToManyField(OrderItem, through='OrderItemAttributeLink')

#     def __str__(self):
#         return self.key + ":" + self.value

# class OrderItemAttributeLink(models.Model):
#     orderItem = models.ForeignKey(OrderItem, on_delete=models.DO_NOTHING)
#     attribute = models.ForeignKey(OrderItemAttribute, on_delete=models.DO_NOTHING)