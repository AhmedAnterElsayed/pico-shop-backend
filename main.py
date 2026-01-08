from fastapi import FastAPI, Request, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from datetime import datetime
import sqlite3
import os

# --- App setup ---
app = FastAPI(title="Pico Accessories Shop")

# Allow frontend from anywhere
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # allow all domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "sales.db")

# Create DB if not exists
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item TEXT NOT NULL,
    buy_price REAL NOT NULL,
    sell_price REAL NOT NULL,
    profit REAL NOT NULL,
    date TEXT NOT NULL
)
""")
conn.commit()
conn.close()

# Templates and static files
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

# --- Pydantic model ---
class Sale(BaseModel):
    item: str
    buy_price: float
    sell_price: float

# --- Routes ---
@app.get("/")
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/status")
async def status():
    return {"status": "Accessories shop backend running"}

@app.post("/add-sale")
async def add_sale(sale: Sale):
    profit = sale.sell_price - sale.buy_price
    date_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO sales (item, buy_price, sell_price, profit, date) VALUES (?, ?, ?, ?, ?)",
        (sale.item, sale.buy_price, sale.sell_price, profit, date_now)
    )
    conn.commit()
    conn.close()
    return {"profit": profit, "item": sale.item, "date": date_now}

@app.get("/sales")
async def get_sales():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, item, buy_price, sell_price, profit, date FROM sales")
    rows = cursor.fetchall()
    conn.close()
    sales_list = [
        {"id": r[0], "item": r[1], "buy_price": r[2], "sell_price": r[3], "profit": r[4], "date": r[5]}
        for r in rows
    ]
    return JSONResponse(content={"sales": sales_list})

@app.get("/total-profit")
async def total_profit():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT SUM(profit) FROM sales")
    total = cursor.fetchone()[0]
    conn.close()
    total = total if total else 0
    return {"total_profit": total}
