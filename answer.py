import os
import re
import time
import sqlite3
import requests
import openai
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from models import (
    Products, FetchKnowledge, SearchProducts,
    CreateOrder, TrackOrder, UpdateOrder, CancelOrder, WebSearch,
)
from ingest import retriever

load_dotenv()

db_name = "sqlite3.db"
model_id = os.getenv("GEMINI_MODEL")
number_of_products = 10

model = ChatGoogleGenerativeAI(
    model=model_id,
    google_api_key=os.getenv("GOOGLE_API_KEY"),
)


sqlite_conn = sqlite3.connect(db_name)
sqlite_cursor = sqlite_conn.cursor()

sqlite_cursor.execute("""
CREATE TABLE IF NOT EXISTS products (
    product_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    price REAL NOT NULL,
    image_url TEXT,
    link TEXT
)
""")

sqlite_cursor.execute("""
CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(4)))),
    customer_name TEXT NOT NULL,
    customer_email TEXT NOT NULL,
    customer_phone TEXT NOT NULL,
    order_date TEXT DEFAULT CURRENT_TIMESTAMP,
    order_status TEXT DEFAULT 'pending'
)
""")

sqlite_cursor.execute("""
CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
)
""")

sqlite_cursor.execute("SELECT COUNT(*) FROM products")
if sqlite_cursor.fetchone()[0] == 0:
    create_products_prompt = f"""
        You are a helpful ecommerce assistant
        You are able to create ${number_of_products} products and return them as a list of product objects
        try as much as possible to create unique products and use real images
    """
    output = model.with_structured_output(Products).invoke(create_products_prompt)

    for product in output.products:
        sqlite_cursor.execute(
            "INSERT INTO products (name, description, price, image_url, link) VALUES (?, ?, ?, ?, ?)",
            (product.name, product.description, product.price, product.image_url, product.link)
        )

    sqlite_conn.commit()


def fetch_knowledge(queries):
    results = []
    for query in queries:
        results.extend(retriever.invoke(query))
    return "\n\n".join(doc.page_content for doc in results)


def search_products(query: str = '', product_id: int | None = None):
    conn = sqlite3.connect(db_name)
    try:
        cursor = conn.cursor()
        if product_id is not None:
            cursor.execute("SELECT * FROM products WHERE product_id = ?", (product_id,))
        elif query and query.lower() not in ('all', 'all products', ''):
            cursor.execute("SELECT * FROM products WHERE name LIKE ?", (f"%{query}%",))
        else:
            cursor.execute("SELECT * FROM products")
        return cursor.fetchall()
    finally:
        conn.close()


def create_order(customer_name: str, customer_email: str, customer_phone: str, items: list[dict]):
    conn = sqlite3.connect(db_name)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO orders (customer_name, customer_email, customer_phone) VALUES (?, ?, ?)",
            (customer_name, customer_email, customer_phone)
        )
        cursor.execute("SELECT order_id FROM orders ORDER BY rowid DESC LIMIT 1")
        order_id = cursor.fetchone()[0]
        for item in items:
            cursor.execute(
                "INSERT INTO order_items (order_id, product_id, quantity) VALUES (?, ?, ?)",
                (order_id, item["product_id"], item["quantity"])
            )
        conn.commit()
        return {"message": "Order created successfully", "order_id": order_id, "status": "pending"}
    finally:
        conn.close()


def track_order(order_id: str):
    conn = sqlite3.connect(db_name)
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                o.order_id, o.customer_name, o.customer_email, o.customer_phone,
                o.order_date, o.order_status,
                p.product_id, p.name, p.description, p.price, p.image_url, p.link,
                oi.quantity
            FROM orders o
            LEFT JOIN order_items oi ON o.order_id = oi.order_id
            LEFT JOIN products p ON oi.product_id = p.product_id
            WHERE o.order_id = ?
        """, (order_id,))
        rows = cursor.fetchall()
    finally:
        conn.close()

    if not rows:
        return {"error": "Order not found"}

    order_data = {
        "order_id": rows[0][0],
        "customer_name": rows[0][1],
        "customer_email": rows[0][2],
        "customer_phone": rows[0][3],
        "order_date": rows[0][4],
        "order_status": rows[0][5],
        "order_items": [],
    }
    for row in rows:
        if row[6] is not None:
            order_data["order_items"].append({
                "product_id": row[6], "name": row[7], "description": row[8],
                "price": row[9], "image": row[10], "link": row[11], "quantity": row[12],
            })
    return order_data


def update_order(order_id: str, customer_email: str, customer_phone: str):
    conn = sqlite3.connect(db_name)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE orders SET customer_email = ?, customer_phone = ? WHERE order_id = ?",
            (customer_email, customer_phone, order_id)
        )
        conn.commit()
    finally:
        conn.close()
    return track_order(order_id)


def cancel_order(order_id: str):
    conn = sqlite3.connect(db_name)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE orders SET order_status = 'cancelled' WHERE order_id = ?",
            (order_id,)
        )
        conn.commit()
    finally:
        conn.close()
    return track_order(order_id)


def web_search(query: str, num_results: int = 5) -> str:
    api_key = os.getenv("SERPAPI_KEY")
    if not api_key:
        return "Error: SERPAPI_KEY environment variable is not set."

    url = "https://serpapi.com/search.json"
    params = {"q": query, "engine": "google", "api_key": api_key, "num": num_results}

    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        if "error" in data:
            return f"Search error: {data['error']}"
        organic = data.get("organic_results", [])
        if not organic:
            return "No search results found."
        parts = []
        for i, r in enumerate(organic, 1):
            parts.append(f"{i}. {r.get('title', '')}\n   {r.get('link', '')}\n   {r.get('snippet', '')}")
        return "\n\n".join(parts)
    except Exception as e:
        return f"Search failed: {e}"


tools = [
    SearchProducts, CreateOrder, TrackOrder, UpdateOrder,
    CancelOrder, WebSearch, FetchKnowledge,
]

tools_dict = {
    "SearchProducts": search_products,
    "CreateOrder": create_order,
    "TrackOrder": track_order,
    "UpdateOrder": update_order,
    "CancelOrder": cancel_order,
    "WebSearch": web_search,
    "FetchKnowledge": fetch_knowledge,
}

model_with_tools = model.bind_tools(tools)
