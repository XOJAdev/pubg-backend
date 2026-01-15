# main.py - PUBG UC Donation Backend (MVP)

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime
import sqlite3
from typing import List

# Create FastAPI app
app = FastAPI()

# Allow frontend to call this backend (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins (for development)
    allow_methods=["*"],  # Allow all methods (GET, POST, PUT, etc.)
    allow_headers=["*"],  # Allow all headers
)

# Database file name
DATABASE = "orders.db"


# ====================================
# DATABASE SETUP
# ====================================
def init_db():
    """Create the orders table if it doesn't exist"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # Create orders table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_id TEXT NOT NULL,
            server TEXT NOT NULL,
            uc_amount INTEGER NOT NULL,
            status TEXT DEFAULT 'Pending',
            created_at TEXT NOT NULL
        )
    """)
    
    conn.commit()
    conn.close()


# Run database setup when app starts
@app.on_event("startup")
def startup():
    init_db()


# ====================================
# DATA MODELS
# ====================================
class OrderCreate(BaseModel):
    """Data needed to create a new order"""
    player_id: str
    server: str
    uc_amount: int


class OrderUpdate(BaseModel):
    """Data needed to update order status"""
    status: str  # "Pending" or "Completed"


class Order(BaseModel):
    """Complete order information"""
    id: int
    player_id: str
    server: str
    uc_amount: int
    status: str
    created_at: str


# ====================================
# API ENDPOINTS
# ====================================

@app.post("/order", response_model=Order)
def create_order(order: OrderCreate):
    """
    Create a new UC order
    Frontend sends: player_id, server, uc_amount
    Backend saves it and returns the order with ID
    """
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # Get current time
    created_at = datetime.now().isoformat()
    
    # Insert new order into database
    cursor.execute("""
        INSERT INTO orders (player_id, server, uc_amount, status, created_at)
        VALUES (?, ?, ?, 'Pending', ?)
    """, (order.player_id, order.server, order.uc_amount, created_at))
    
    # Get the ID of the order we just created
    order_id = cursor.lastrowid
    
    conn.commit()
    conn.close()
    
    # Return the complete order information
    return Order(
        id=order_id,
        player_id=order.player_id,
        server=order.server,
        uc_amount=order.uc_amount,
        status="Pending",
        created_at=created_at
    )


@app.get("/orders", response_model=List[Order])
def get_all_orders():
    """
    Get all orders from database
    Admin uses this to see what orders need to be completed
    """
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # Get all orders
    cursor.execute("SELECT * FROM orders ORDER BY created_at DESC")
    rows = cursor.fetchall()
    
    conn.close()
    
    # Convert database rows into Order objects
    orders = []
    for row in rows:
        orders.append(Order(
            id=row[0],
            player_id=row[1],
            server=row[2],
            uc_amount=row[3],
            status=row[4],
            created_at=row[5]
        ))
    
    return orders


@app.put("/order/{order_id}", response_model=Order)
def update_order_status(order_id: int, order_update: OrderUpdate):
    """
    Update order status (Pending → Completed)
    Admin uses this after sending UC to the player
    """
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # Check if order exists
    cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
    row = cursor.fetchone()
    
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Update the status
    cursor.execute("""
        UPDATE orders SET status = ? WHERE id = ?
    """, (order_update.status, order_id))
    
    conn.commit()
    
    # Get updated order
    cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
    row = cursor.fetchone()
    
    conn.close()
    
    # Return updated order
    return Order(
        id=row[0],
        player_id=row[1],
        server=row[2],
        uc_amount=row[3],
        status=row[4],
        created_at=row[5]
    )


@app.get("/")
def root():
    """Simple message to check if backend is running"""
    return {"message": "PUBG UC Donation Backend is running!"}