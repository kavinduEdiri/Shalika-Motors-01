def seed_data(mongo, bcrypt):
    """Seed initial users and service types"""
    # Seed users
    if mongo.db.users.count_documents({}) == 0:
        users = [
            {
                'email': 'shalika@gmail.com',
                'name': 'Shalika',
                'password': bcrypt.generate_password_hash('1234').decode('utf-8'),
                'role': 'super_admin'
            },
            {
                'email': 'rasika@gmail.com',
                'name': 'Rasika',
                'password': bcrypt.generate_password_hash('1234').decode('utf-8'),
                'role': 'admin'
            }
        ]
        mongo.db.users.insert_many(users)
        print("✅ Default users seeded")

    # Seed service types
    if mongo.db.service_types.count_documents({}) == 0:
        service_types = [
            {'name': 'Bike Full Service', 'category': 'Bike', 'price': 2500},
            {'name': 'Bike Body Wash', 'category': 'Bike', 'price': 500},
            {'name': 'Bike Wash & Wax', 'category': 'Bike', 'price': 800},
            {'name': 'Car Full Service', 'category': 'Car', 'price': 8000},
            {'name': 'Car Body Wash', 'category': 'Car', 'price': 1500},
            {'name': 'Car Wash & Wax', 'category': 'Car', 'price': 2200},
            {'name': 'Three Wheeler Service', 'category': 'Three Wheeler', 'price': 3500},
        ]
        mongo.db.service_types.insert_many(service_types)
        print("✅ Service types seeded")

    # Seed EV charging prices
    if mongo.db.ev_prices.count_documents({}) == 0:
        ev_prices = [
            {'vehicle_type': 'E-Bike', 'price_per_unit': 35, 'unit': 'kWh'},
            {'vehicle_type': 'E-Car', 'price_per_unit': 40, 'unit': 'kWh'},
            {'vehicle_type': 'E-Three Wheeler', 'price_per_unit': 38, 'unit': 'kWh'},
            {'vehicle_type': 'E-Van', 'price_per_unit': 42, 'unit': 'kWh'},
        ]
        mongo.db.ev_prices.insert_many(ev_prices)
        print("✅ EV prices seeded")

    # Seed sample store items
    if mongo.db.store_items.count_documents({}) == 0:
        items = [
            {'name': 'Engine Oil 1L', 'unit_price': 850, 'qty': 50, 'max_order_level': 100, 'reorder_level': 10},
            {'name': 'Air Filter', 'unit_price': 650, 'qty': 8, 'max_order_level': 30, 'reorder_level': 5},
            {'name': 'Spark Plug', 'unit_price': 320, 'qty': 25, 'max_order_level': 50, 'reorder_level': 8},
            {'name': 'Brake Pad Set', 'unit_price': 1200, 'qty': 3, 'max_order_level': 20, 'reorder_level': 5},
            {'name': 'Chain Lubricant', 'unit_price': 450, 'qty': 15, 'max_order_level': 40, 'reorder_level': 5},
        ]
        mongo.db.store_items.insert_many(items)
        print("✅ Store items seeded")
