
import pandas as pd
import random
from datetime import datetime, timedelta


def generate_telemetry_data():
    products = ["Olive Oil", "Dates", "Tomatoes", "Wheat", "Potatoes"]
    governorates = ["Sfax", "Tunis", "Kebili", "Sousse", "Kairouan"]

    data = []
    start_date = datetime.now() - timedelta(days=29)

    for day in range(30):
        current_date = start_date + timedelta(days=day)

        for product in products:
            price = round(random.uniform(2, 15), 2)
            quantity = random.randint(100, 1000)

            if random.random() < 0.1:
                price = round(price * 1.35, 2)

            data.append({
                "date": current_date,
                "product": product,
                "governorate": random.choice(governorates),
                "price": price,
                "quantity": quantity
            })

    return pd.DataFrame(data)
