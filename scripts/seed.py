"""
Скрипт заполнения БД тестовыми данными для Москвы.

Запуск: python scripts/seed.py
"""
import asyncio
import random
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import httpx

BASE_URL = "http://localhost:8000/api"

WAREHOUSES = [
    {"name": "Склад Север",  "address": "Дмитровское ш., 100",   "lat": 55.896, "lng": 37.529},
    {"name": "Склад Восток", "address": "Шоссе Энтузиастов, 56", "lat": 55.762, "lng": 37.803},
    {"name": "Склад Юг",     "address": "Варшавское ш., 125",    "lat": 55.634, "lng": 37.621},
    {"name": "Склад Запад",  "address": "Можайское ш., 68",      "lat": 55.741, "lng": 37.356},
    {"name": "Склад Центр",  "address": "Нагатинская ул., 1",    "lat": 55.700, "lng": 37.630},
]

PRODUCTS = [
    {"name": "Ноутбук ASUS 15",        "price": 65990, "category": "Электроника",    "weight_kg": 2.0},
    {"name": "Смартфон Samsung A55",    "price": 34990, "category": "Электроника",    "weight_kg": 0.2},
    {"name": "Наушники Sony WH-1000",   "price": 22990, "category": "Электроника",    "weight_kg": 0.3},
    {"name": "Кресло офисное",          "price": 12990, "category": "Мебель",         "weight_kg": 15.0},
    {"name": "Стол письменный",         "price": 8990,  "category": "Мебель",         "weight_kg": 25.0},
    {"name": "Кофемашина Delonghi",     "price": 18990, "category": "Бытовая техника","weight_kg": 4.5},
    {"name": "Пылесос Dyson",           "price": 42990, "category": "Бытовая техника","weight_kg": 3.2},
    {"name": "Кроссовки Nike Air",      "price": 9990,  "category": "Одежда",         "weight_kg": 0.8},
    {"name": "Куртка зимняя",           "price": 7490,  "category": "Одежда",         "weight_kg": 1.5},
    {"name": "Книга «Мастер и Маргарита»","price": 590, "category": "Книги",          "weight_kg": 0.5},
    {"name": "Набор инструментов",      "price": 4990,  "category": "Инструменты",    "weight_kg": 5.0},
    {"name": "Велосипед городской",     "price": 24990, "category": "Спорт",          "weight_kg": 12.0},
]

USERS = [
    {"email": "admin@courier.ru",    "password": "admin123",   "name": "Сергей Иванов",  "role": "admin"},
    {"email": "courier1@courier.ru", "password": "courier123", "name": "Алексей Петров", "role": "courier"},
    {"email": "courier2@courier.ru", "password": "courier123", "name": "Мария Сидорова", "role": "courier"},
    {"email": "courier3@courier.ru", "password": "courier123", "name": "Дмитрий Козлов", "role": "courier"},
    {"email": "user1@courier.ru",    "password": "user123",    "name": "Анна Смирнова",  "role": "user"},
    {"email": "user2@courier.ru",    "password": "user123",    "name": "Иван Новиков",   "role": "user"},
    {"email": "user3@courier.ru",    "password": "user123",    "name": "Ольга Морозова", "role": "user"},
]

MOSCOW_ADDRESSES = [
    ("Тверская ул., 12",         55.764, 37.607),
    ("Арбат ул., 25",            55.750, 37.591),
    ("Ленинский просп., 45",     55.706, 37.564),
    ("Проспект Мира, 78",        55.790, 37.635),
    ("Кутузовский просп., 32",   55.737, 37.527),
    ("Садовая-Кудринская, 5",    55.765, 37.589),
    ("Новый Арбат, 15",          55.752, 37.582),
    ("Красная Пресня, 28",       55.762, 37.561),
    ("Волгоградский просп., 50", 55.723, 37.681),
    ("Рязанский просп., 30",     55.724, 37.752),
    ("Профсоюзная ул., 100",     55.660, 37.548),
    ("Ломоносовский просп., 18", 55.696, 37.537),
    ("Беговая ул., 22",          55.776, 37.547),
    ("Ростокинская ул., 9",      55.819, 37.669),
    ("Бутырская ул., 56",        55.805, 37.590),
    ("Таганская ул., 1",         55.741, 37.655),
    ("Маросейка ул., 11",        55.753, 37.634),
    ("Яузская ул., 5",           55.748, 37.649),
    ("Большая Якиманка, 38",     55.730, 37.610),
    ("Нагорный проезд, 7",       55.667, 37.608),
    ("Каширское ш., 61",         55.643, 37.652),
    ("Лесная ул., 5",            55.779, 37.591),
    ("Хорошёвское ш., 30",       55.780, 37.532),
    ("Щёлковское ш., 79",        55.794, 37.803),
    ("Митинская ул., 40",        55.828, 37.361),
]


def check(r: httpx.Response, label: str) -> dict:
    """Печатает статус и возвращает JSON. Падает с понятным сообщением при ошибке."""
    try:
        body = r.json()
    except Exception:
        body = r.text
    print(f"  {label}: {r.status_code}")
    if r.status_code >= 400:
        print(f"    ERROR: {body}")
        raise SystemExit(f"Stopped at: {label}")
    return body


async def seed():
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=30) as client:

        print("=== Регистрация пользователей ===")
        for u in USERS:
            r = await client.post("/auth/register", json=u)
            # 400 = уже зарегистрирован (повторный запуск seed), это нормально
            if r.status_code not in (200, 201, 400):
                check(r, u["name"])
            else:
                status = "ok" if r.status_code in (200, 201) else "already exists"
                print(f"  {u['name']} ({u['role']}): {r.status_code} ({status})")

        # admin токен
        r = await client.post("/auth/token", data={
            "username": "admin@courier.ru",
            "password": "admin123",
        })
        token_data = check(r, "admin login")
        admin_headers = {"Authorization": f"Bearer {token_data['access_token']}"}

        print("\n=== Создание складов ===")
        wh_ids = []
        for wh in WAREHOUSES:
            r = await client.post("/warehouses/", json=wh, headers=admin_headers)
            if r.status_code in (200, 201):
                wh_ids.append(r.json()["id"])
                print(f"  {wh['name']}: {r.status_code}")
            else:
                # Может уже существовать — пробуем получить список
                print(f"  {wh['name']}: {r.status_code} — {r.json()}")

        if not wh_ids:
            r = await client.get("/warehouses/", headers=admin_headers)
            wh_ids = [w["id"] for w in r.json()]
            print(f"  Получены существующие склады: {wh_ids}")

        print("\n=== Создание товаров ===")
        prod_ids = []
        for p in PRODUCTS:
            r = await client.post("/products/", json=p, headers=admin_headers)
            if r.status_code in (200, 201):
                prod_ids.append(r.json()["id"])
                print(f"  {p['name']}: {r.status_code}")
            else:
                print(f"  {p['name']}: {r.status_code} — {r.json()}")

        if not prod_ids:
            r = await client.get("/products/")
            prod_ids = [p["id"] for p in r.json()]
            print(f"  Получены существующие товары: {prod_ids}")

        print("\n=== Заполнение складов товарами ===")
        for wh_id in wh_ids:
            for prod_id in prod_ids:
                qty = random.randint(5, 50)
                await client.put(
                    f"/warehouses/{wh_id}/stock",
                    json={"product_id": prod_id, "quantity": qty},
                    headers=admin_headers,
                )
            print(f"  Склад {wh_id}: заполнен")

        print("\n=== Создание заказов ===")
        user_creds = [
            ("user1@courier.ru", "user123"),
            ("user2@courier.ru", "user123"),
            ("user3@courier.ru", "user123"),
        ]
        user_tokens = []
        for email, pwd in user_creds:
            r = await client.post("/auth/token", data={"username": email, "password": pwd})
            user_tokens.append(r.json()["access_token"])

        for i, (address, lat, lng) in enumerate(MOSCOW_ADDRESSES):
            token = user_tokens[i % 3]
            user_headers = {"Authorization": f"Bearer {token}"}
            items = [
                {"product_id": random.choice(prod_ids), "quantity": random.randint(1, 3)}
                for _ in range(random.randint(1, 3))
            ]
            order = {
                "delivery_lat": lat + random.uniform(-0.003, 0.003),
                "delivery_lng": lng + random.uniform(-0.003, 0.003),
                "delivery_address": address,
                "items": items,
            }
            r = await client.post("/orders/", json=order, headers=user_headers)
            print(f"  Заказ {i + 1} ({address}): {r.status_code}")
            if r.status_code >= 400:
                print(f"    ERROR: {r.json()}")

        print("\n=== Готово! ===")
        print("Логины:")
        for u in USERS:
            print(f"  {u['role']:8} | {u['email']} / {u['password']}")


if __name__ == "__main__":
    asyncio.run(seed())
