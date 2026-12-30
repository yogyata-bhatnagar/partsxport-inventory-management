# parts/management/commands/seed.py

import os
import random
import pandas as pd
from django.core.management.base import BaseCommand
from django.conf import settings
from django.contrib.auth import get_user_model

from parts.models import Category, Vehicle, Part
from stores.models import Store, StoreInventory
from shipments.models import Shipment, ShipmentItem

User = get_user_model()


# ── The 5 parts that match P001–P005 in demand_forecasting_data.csv ──
DEMAND_PARTS = {
    'P001': {'name': 'Brake Pads',       'category': 'Brakes',        'price': 850},
    'P002': {'name': 'Radiator Cap',     'category': 'Cooling System','price': 320},
    'P003': {'name': 'Air Filter',       'category': 'Filters',       'price': 450},
    'P004': {'name': 'Brake Disc',       'category': 'Brakes',        'price': 1200},
    'P005': {'name': 'Engine Oil Filter','category': 'Filters',       'price': 280},
}

# ── Extra parts (not in demand CSV, but realistic for the portal) ──
EXTRA_PARTS = [
    {'part_id': 'P006', 'name': 'Spark Plug',         'category': 'Engine',     'price': 180,  'reorder_level': 30},
    {'part_id': 'P007', 'name': 'Alternator Belt',    'category': 'Engine',     'price': 650,  'reorder_level': 15},
    {'part_id': 'P008', 'name': 'Headlight Bulb',     'category': 'Electrical', 'price': 220,  'reorder_level': 25},
    {'part_id': 'P009', 'name': 'Windshield Wiper',   'category': 'Electrical', 'price': 390,  'reorder_level': 20},
    {'part_id': 'P010', 'name': 'Shock Absorber',     'category': 'Suspension', 'price': 2200, 'reorder_level': 10},
    {'part_id': 'P011', 'name': 'Clutch Plate',       'category': 'Drivetrain', 'price': 1800, 'reorder_level': 10},
    {'part_id': 'P012', 'name': 'Coolant Fluid',      'category': 'Cooling System', 'price': 420, 'reorder_level': 20},
    {'part_id': 'P013', 'name': 'Brake Fluid',        'category': 'Brakes',     'price': 310,  'reorder_level': 20},
    {'part_id': 'P014', 'name': 'Fuel Pump',          'category': 'Engine',     'price': 3200, 'reorder_level': 8},
    {'part_id': 'P015', 'name': 'Timing Belt',        'category': 'Engine',     'price': 980,  'reorder_level': 12},
]

# ── All categories we need ──
ALL_CATEGORIES = [
    'Brakes', 'Engine', 'Cooling System', 'Filters',
    'Electrical', 'Suspension', 'Drivetrain',
]

# ── Store names ──
STORE_DATA = [
    {'name': 'AutoParts Delhi',   'location': 'New Delhi'},
    {'name': 'AutoParts Mumbai',  'location': 'Mumbai'},
    {'name': 'AutoParts Chennai', 'location': 'Chennai'},
    {'name': 'AutoParts Kolkata', 'location': 'Kolkata'},
    {'name': 'AutoParts Pune',    'location': 'Pune'},
]


class Command(BaseCommand):
    help = 'Seeds the database with data from the 4 Kaggle CSVs'

    def handle(self, *args, **kwargs):
        self.stdout.write('🌱 Starting seed...\n')

        self.seed_categories()
        self.seed_vehicles()
        self.seed_parts()
        self.seed_users()
        self.seed_stores()
        self.seed_inventory()
        self.seed_shipments()

        self.stdout.write(self.style.SUCCESS('\n✅ Seed complete!'))

    # ────────────────────────────────────────────────────────────
    def seed_categories(self):
        self.stdout.write('→ Categories...')
        for name in ALL_CATEGORIES:
            Category.objects.get_or_create(name=name)
        self.stdout.write(f'  Created {len(ALL_CATEGORIES)} categories')

    # ────────────────────────────────────────────────────────────
    def seed_vehicles(self):
        self.stdout.write('→ Vehicles from Automobile_data.csv...')

        csv_path = os.path.join(settings.DATA_DIR, 'Automobile_data.csv')
        df = pd.read_csv(csv_path)

        # keep only needed columns, drop duplicates by make+body-style
        df = df[['make', 'fuel-type', 'body-style']].drop_duplicates(subset=['make', 'body-style'])
        df = df[df['make'] != '?']  # drop bad rows

        count = 0
        for _, row in df.iterrows():
            _, created = Vehicle.objects.get_or_create(
                make=row['make'].title(),
                body_style=row['body-style'],
                defaults={'fuel_type': row['fuel-type']}
            )
            if created:
                count += 1

        self.stdout.write(f'  Created {count} vehicles')

    # ────────────────────────────────────────────────────────────
    def seed_parts(self):
        self.stdout.write('→ Parts...')

        vehicles = list(Vehicle.objects.all())
        count = 0

        # Seed the 5 demand-forecast parts (P001–P005)
        for part_id, data in DEMAND_PARTS.items():
            cat = Category.objects.get(name=data['category'])
            vehicle = random.choice(vehicles) if vehicles else None
            _, created = Part.objects.get_or_create(
                part_id=part_id,
                defaults={
                    'name': data['name'],
                    'category': cat,
                    'price': data['price'],
                    'reorder_level': 20,
                    'compatible_vehicle': vehicle,
                }
            )
            if created:
                count += 1

        # Seed extra parts (P006–P015)
        for data in EXTRA_PARTS:
            cat = Category.objects.get(name=data['category'])
            vehicle = random.choice(vehicles) if vehicles else None
            _, created = Part.objects.get_or_create(
                part_id=data['part_id'],
                defaults={
                    'name': data['name'],
                    'category': cat,
                    'price': data['price'],
                    'reorder_level': data['reorder_level'],
                    'compatible_vehicle': vehicle,
                }
            )
            if created:
                count += 1

        self.stdout.write(f'  Created {count} parts')

    # ────────────────────────────────────────────────────────────
    def seed_users(self):
        self.stdout.write('→ Users (admin + suppliers + store managers)...')

        # 1 admin
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser(
                username='admin',
                password='admin123',
                email='admin@partsxport.com',
                role='admin'
            )

        # 3 suppliers
        suppliers = [
            ('supplier_raj',   'Raj Sharma',   'supplier'),
            ('supplier_priya', 'Priya Mehta',  'supplier'),
            ('supplier_ali',   'Ali Hassan',   'supplier'),
        ]
        for username, full_name, role in suppliers:
            if not User.objects.filter(username=username).exists():
                first, last = full_name.split()
                User.objects.create_user(
                    username=username,
                    password='pass1234',
                    first_name=first,
                    last_name=last,
                    role=role
                )

        # 5 store managers (one per store)
        managers = [
            ('mgr_delhi',   'Amit',    'Kumar'),
            ('mgr_mumbai',  'Sneha',   'Patil'),
            ('mgr_chennai', 'Ravi',    'Nair'),
            ('mgr_kolkata', 'Pooja',   'Das'),
            ('mgr_pune',    'Suresh',  'Joshi'),
        ]
        for username, first, last in managers:
            if not User.objects.filter(username=username).exists():
                User.objects.create_user(
                    username=username,
                    password='pass1234',
                    first_name=first,
                    last_name=last,
                    role='store_manager'
                )

        self.stdout.write('  Created admin + 3 suppliers + 5 store managers')

    # ────────────────────────────────────────────────────────────
    def seed_stores(self):
        self.stdout.write('→ Stores...')

        manager_usernames = [
            'mgr_delhi', 'mgr_mumbai', 'mgr_chennai', 'mgr_kolkata', 'mgr_pune'
        ]

        count = 0
        for i, store_data in enumerate(STORE_DATA):
            manager = User.objects.filter(username=manager_usernames[i]).first()
            _, created = Store.objects.get_or_create(
                name=store_data['name'],
                defaults={
                    'location': store_data['location'],
                    'manager': manager,
                }
            )
            if created:
                count += 1

        self.stdout.write(f'  Created {count} stores')

    # ────────────────────────────────────────────────────────────
    def seed_inventory(self):
        self.stdout.write('→ Store inventory...')

        stores = Store.objects.all()
        parts = Part.objects.all()
        count = 0

        for store in stores:
            for part in parts:
                # Give some parts intentionally low stock to trigger reorder alerts
                if random.random() < 0.25:
                    stock = random.randint(0, part.reorder_level - 1)   # LOW stock
                else:
                    stock = random.randint(part.reorder_level, part.reorder_level * 5)

                _, created = StoreInventory.objects.get_or_create(
                    store=store,
                    part=part,
                    defaults={'current_stock': stock}
                )
                if created:
                    count += 1

        self.stdout.write(f'  Created {count} inventory records')

    # ────────────────────────────────────────────────────────────
    def seed_shipments(self):
        self.stdout.write('→ Shipments from Container dataset...')

        csv_path = os.path.join(settings.DATA_DIR, 'Container Transporty new.csv')
        df = pd.read_csv(csv_path)

        # Pull unique country names from the dataset
        countries = df['Reference area'].dropna().unique().tolist()

        stores    = list(Store.objects.all())
        suppliers = list(User.objects.filter(role='supplier'))
        parts     = list(Part.objects.all())

        if not stores or not suppliers or not parts:
            self.stdout.write('  Skipping shipments — stores/suppliers/parts not found')
            return

        statuses = ['pending', 'in_transit', 'delivered', 'delivered', 'delivered']
        count = 0

        # Create 30 realistic shipments
        for i in range(1, 31):
            tracking_id = f'TRK-{2024}-{str(i).zfill(4)}'

            if Shipment.objects.filter(tracking_id=tracking_id).exists():
                continue

            shipment = Shipment.objects.create(
                tracking_id=tracking_id,
                supplier=random.choice(suppliers),
                destination_store=random.choice(stores),
                status=random.choice(statuses),
                origin_country=random.choice(countries),
            )

            # Each shipment has 2–5 parts
            shipment_parts = random.sample(parts, k=random.randint(2, 5))
            for part in shipment_parts:
                ShipmentItem.objects.create(
                    shipment=shipment,
                    part=part,
                    quantity=random.randint(10, 100)
                )

            count += 1

        self.stdout.write(f'  Created {count} shipments')