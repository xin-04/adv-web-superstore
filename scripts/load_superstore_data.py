import sys
import os
import csv

from datetime import datetime
from decimal import Decimal

from django.db import transaction
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'superstore.settings')
import django
django.setup()

from orders.models import (
    Customer,
    Location,
    Order,
    OrderItem,
    Product,
)

data_file = os.path.join(PROJECT_ROOT, 'scripts/superstore.csv')

# Expected column order:
# 0: Row ID, 1: Order ID, 2: Order Date, 3: Ship Date, 4: Ship Mode,
# 5: Customer ID, 6: Customer Name, 7: Segment, 8: Country, 9: City,
# 10: State, 11: Postal Code, 12: Region, 13: Product ID, 14: Category,
# 15: Sub-Category, 16: Product Name, 17: Sales, 18: Quantity,
# 19: Discount, 20: Profit

def parse_date(date_str: str):
    cleaned = date_str.strip()
    for fmt in ("%m/%d/%Y",):
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Unrecognized date format: {date_str!r}")

def load_csv_data(csv_path: str):
    customers = {}  # customer_id -> (customer_name, segment)
    locations = {}  # (country, city, state, postal_code, region) -> tuple key
    products = {}   # (product_id, product_name) -> (category, sub_category)
    order_rows = []

    # Open and read the CSV data row by row
    with open(data_file, mode='r', encoding='cp1252', newline='') as csv_file:
        csv_reader = csv.reader(csv_file,delimiter=',')
        next(csv_reader, None)
        
        for row in csv_reader:
            if not row or len(row) < 21:
                continue

            row_id = int(row[0].strip())
            order_id = row[1].strip()
            order_date = parse_date(row[2])
            ship_date = parse_date(row[3])
            ship_mode = row[4].strip()

            customer_id = row[5].strip()
            customer_name = row[6].strip()
            segment = row[7].strip()
            
            country = row[8].strip() or "United States"
            city = row[9].strip()
            state = row[10].strip()
            postal_code = row[11].strip()

            # Pads leading zero
            region = row[12].strip().zfill(5)

            product_id = row[13].strip()
            category = row[14].strip()
            sub_category = row[15].strip()
            product_name = row[16].strip()

            sales = Decimal(row[17].strip())
            quantity = int(float(row[18].strip()))
            discount = Decimal(row[19].strip())
            profit = Decimal(row[20].strip())

            loc_key = (country, city, state, postal_code, region)
            prod_key = (product_id, product_name)

            customers[customer_id] = (customer_name, segment)
            locations[loc_key] = loc_key
            products[prod_key] = (category, sub_category)

            order_rows.append({
                "row_id": row_id,
                "order_id": order_id,
                "order_date": order_date,
                "ship_date": ship_date,
                "ship_mode": ship_mode,
                "customer_id": customer_id,
                "loc_key": loc_key,
                "prod_key": prod_key,
                "sales": sales,
                "quantity": quantity,
                "discount": discount,
                "profit": profit,
            })

        return customers, locations, products, order_rows
            
        
# Delete existing records in dependency order
def clear_existing_data():
    Order.objects.all().delete()
    Customer.objects.all().delete()
    Product.objects.all().delete()
    Location.objects.all().delete()

def create_customers(customers_data: dict) -> dict:
    customer_objs = []
    for customer_id, details in customers_data.items():
        name, segment = details
        customer_objs.append(
            Customer(
                customer_id=customer_id,
                customer_name=name,
                segment=segment,
            )
        )

    Customer.objects.bulk_create(customer_objs, batch_size=500)
    return {c.customer_id: c for c in Customer.objects.all()}


def create_locations(locations_data: dict) -> dict:
    location_objs = []
    for country, city, state, postal_code, region in locations_data:
        location_objs.append(
            Location(
                country=country,
                city=city,
                state=state,
                postal_code=postal_code,
                region=region,
            )
        )

    Location.objects.bulk_create(location_objs, batch_size=500)

    location_map = {}
    for loc in Location.objects.all():
        key = (loc.country, loc.city, loc.state, loc.postal_code, loc.region)
        location_map[key] = loc
    return location_map


def create_products(products_data: dict) -> dict:
    product_objs = []
    for product_key, details in products_data.items():
        product_id, product_name = product_key
        category, sub_category = details
        product_objs.append(
            Product(
                product_id=product_id,
                product_name=product_name,
                category=category,
                sub_category=sub_category,
            )
        )

    Product.objects.bulk_create(product_objs, batch_size=500)

    product_map = {}
    for prod in Product.objects.all():
        key = (prod.product_id, prod.product_name)
        product_map[key] = prod
    return product_map


def create_orders(order_rows: list, customer_map: dict, location_map: dict):
    orders = {}
    for row in order_rows:
        # Several CSV rows share one order, so keep only the first
        orders.setdefault(
            row["order_id"], 
            Order(
                order_id=row["order_id"],
                order_date=row["order_date"],
                ship_date=row["ship_date"],
                ship_mode=row["ship_mode"],
                customer=customer_map[row["customer_id"]],
                location=location_map[row["loc_key"]],
        ))
        
    Order.objects.bulk_create(orders.values(), batch_size=500)
    return {o.order_id: o for o in Order.objects.all()}

def create_order_items(order_rows: list, product_map: dict, order_map: dict) -> int:
    order_item_objs = []
    for row in order_rows:
        order_item_objs.append(
            OrderItem(
                row_id=row["row_id"],
                order=order_map[row["order_id"]],
                product=product_map[row["prod_key"]],
                sales=row["sales"],
                quantity=row["quantity"],
                discount=row["discount"],
                profit=row["profit"],
            )
        )

    OrderItem.objects.bulk_create(order_item_objs, batch_size=500)
    return len(order_item_objs)


def run_import(csv_path: str):
    """Run the full CSV-to-SQLite3 import inside an atomic transaction."""
    customers, locations, products, order_rows = load_csv_data(csv_path)

    with transaction.atomic():
        clear_existing_data()
        customer_map = create_customers(customers)
        location_map = create_locations(locations)
        product_map = create_products(products)
        order_map = create_orders(order_rows, customer_map, location_map)
        created_count = create_order_items(order_rows, product_map, order_map)

    print(
        f"Imported {created_count} order items "
        f"({len(customer_map)} customers, {len(location_map)} locations, {len(product_map)} products, {len(order_map)} orders)."
    )


if __name__ == "__main__":
    run_import(data_file)