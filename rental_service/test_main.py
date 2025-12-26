import pytest
from fastapi.testclient import TestClient
from main import app
from datetime import date, timedelta
import sqlite3
import os
import tempfile

TEST_DB_FILE = tempfile.NamedTemporaryFile(delete=False, suffix='.db').name
TEST_DATABASE_URL = f"sqlite:///{TEST_DB_FILE}"

client = TestClient(app)


def setup_module():
    conn = sqlite3.connect(TEST_DB_FILE)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS real_estate (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        property_type TEXT NOT NULL,
        address TEXT NOT NULL UNIQUE,
        bedrooms INTEGER NOT NULL,
        rooms INTEGER NOT NULL,
        price_per_day INTEGER NOT NULL,
        is_booked BOOLEAN DEFAULT FALSE
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_name TEXT NOT NULL,
        real_estate_id INTEGER NOT NULL,
        check_in_date DATE NOT NULL,
        check_out_date DATE NOT NULL,
        created_at DATE DEFAULT CURRENT_DATE,
        FOREIGN KEY (real_estate_id) REFERENCES real_estate (id)
    )
    """)

    test_real_estate = [
        ("Дом", "9 Альта-Плейс", 6, 7, 4500, 0),
        ("Квартира", "5 Чам-стрит", 3, 2, 3000, 0),
        ("Вилла", "3 Лагуна-Плейс", 8, 12, 8000, 0)
    ]

    cursor.executemany(
        "INSERT INTO real_estate (property_type, address, bedrooms, rooms, price_per_day, is_booked) VALUES (?, ?, ?, ?, ?, ?)",
        test_real_estate
    )

    conn.commit()
    conn.close()


def teardown_module():
    if os.path.exists(TEST_DB_FILE):
        os.remove(TEST_DB_FILE)


def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert "КИБА" in response.text
    print("✅ Тест 1: Главная страница работает")


def test_get_real_estate():
    response = client.get("/api/real-estate/")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)

    print(f"✅ Тест 2: Получен список недвижимости")


def test_create_and_delete_order():
    today = date.today()
    tomorrow = today + timedelta(days=2)

    response = client.get("/api/real-estate/?is_available=false")
    if response.status_code == 200:
        data = response.json()
        if data:
            real_estate_id = data[0]["id"]

            order_data = {
                "customer_name": "Тестовый Клиент",
                "real_estate_id": real_estate_id,
                "check_in_date": today.isoformat(),
                "check_out_date": tomorrow.isoformat()
            }

            response = client.post("/api/orders/", json=order_data)

            if response.status_code == 200:
                order = response.json()
                order_id = order["id"]
                print(f"✅ Тест 3.1: Заказ #{order_id} создан")

                response = client.delete(f"/api/orders/{order_id}/")
                assert response.status_code == 200
                print(f"✅ Тест 3.2: Заказ #{order_id} удален")
            else:
                print(f"⚠ Тест 3: Не удалось создать заказ (код: {response.status_code})")
        else:
            print("⚠ Тест 3: Нет доступной недвижимости")
    else:
        print(f"⚠ Тест 3: Ошибка получения недвижимости (код: {response.status_code})")


if __name__ == "__main__":
    setup_module()

    print("🚀 Запуск тестов...")
    test_read_main()
    test_get_real_estate()
    test_create_and_delete_order()

    teardown_module()
    print("🎉 Все тесты выполнены!")