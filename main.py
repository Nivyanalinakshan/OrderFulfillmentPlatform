from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import Session

from database import engine, Base, SessionLocal

app = FastAPI(title="Order Fulfillment Platform")


# FRONTEND

@app.get("/app")
def frontend():
    return FileResponse("index.html")


# ORDER INPUT

class Order(BaseModel):
    customer_name: str
    product_name: str
    quantity: int


# DATABASE MODELS

class OrderDB(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_name = Column(String(100))
    product_name = Column(String(100))
    quantity = Column(Integer)
    status = Column(String(50))


class InventoryDB(Base):
    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, unique=True)
    name = Column(String(100))
    stock = Column(Integer)


# CREATE TABLES

Base.metadata.create_all(bind=engine)


# INITIAL INVENTORY

db = SessionLocal()

try:
    if db.query(InventoryDB).count() == 0:
        db.add_all([
            InventoryDB(product_id=1, name="Laptop", stock=10),
            InventoryDB(product_id=2, name="Mouse", stock=25),
            InventoryDB(product_id=3, name="Keyboard", stock=15)
        ])
        db.commit()
finally:
    db.close()


# DATABASE SESSION

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# HOME

@app.get("/")
def home():
    return {
        "message": "Welcome to Order Fulfillment Platform",
        "features": [
            "Order Management",
            "Picking Process",
            "Packing Process",
            "Shipping Management",
            "Delivery Tracking",
            "Fulfillment Analytics",
            "Inventory Sync",
            "Return Management"
        ]
    }


# CREATE ORDER

@app.post("/orders")
def create_order(order: Order, db: Session = Depends(get_db)):

    if order.quantity <= 0:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be positive"
        )

    product = db.query(InventoryDB).filter(
        InventoryDB.name.ilike(order.product_name)
    ).first()

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    if product.stock < order.quantity:
        raise HTTPException(
            status_code=400,
            detail="Insufficient stock"
        )

    product.stock -= order.quantity

    new_order = OrderDB(
        customer_name=order.customer_name,
        product_name=product.name,
        quantity=order.quantity,
        status="Pending"
    )

    db.add(new_order)
    db.commit()
    db.refresh(new_order)

    return {
        "order_id": new_order.id,
        "customer_name": new_order.customer_name,
        "product_name": new_order.product_name,
        "quantity": new_order.quantity,
        "status": new_order.status
    }


# VIEW ALL ORDERS

@app.get("/orders")
def get_orders(db: Session = Depends(get_db)):
    return db.query(OrderDB).all()


# VIEW SINGLE ORDER

@app.get("/orders/{order_id}")
def get_order(order_id: int, db: Session = Depends(get_db)):

    order = db.query(OrderDB).filter(
        OrderDB.id == order_id
    ).first()

    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")

    return order


# INVENTORY

@app.get("/inventory")
def get_inventory(db: Session = Depends(get_db)):
    return db.query(InventoryDB).all()


# UPDATE ORDER STATUS

def change_status(order_id, expected_status, new_status, db):

    order = db.query(OrderDB).filter(
        OrderDB.id == order_id
    ).first()

    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")

    if order.status != expected_status:
        raise HTTPException(
            status_code=400,
            detail=f"Order must be {expected_status} before this step"
        )

    order.status = new_status
    db.commit()
    db.refresh(order)

    return order


# PICKING

@app.post("/orders/{order_id}/pick")
def pick_order(order_id: int, db: Session = Depends(get_db)):
    return change_status(order_id, "Pending", "Picked", db)


# PACKING

@app.post("/orders/{order_id}/pack")
def pack_order(order_id: int, db: Session = Depends(get_db)):
    return change_status(order_id, "Picked", "Packed", db)


# SHIPPING

@app.post("/orders/{order_id}/ship")
def ship_order(order_id: int, db: Session = Depends(get_db)):
    return change_status(order_id, "Packed", "Shipped", db)


# DELIVERY

@app.post("/orders/{order_id}/deliver")
def deliver_order(order_id: int, db: Session = Depends(get_db)):
    return change_status(order_id, "Shipped", "Delivered", db)


# RETURN MANAGEMENT

@app.post("/orders/{order_id}/return")
def return_order(order_id: int, db: Session = Depends(get_db)):
    return change_status(order_id, "Delivered", "Return Requested", db)


# DELIVERY TRACKING

@app.get("/delivery/{order_id}")
def track_delivery(order_id: int, db: Session = Depends(get_db)):

    order = db.query(OrderDB).filter(
        OrderDB.id == order_id
    ).first()

    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")

    return {
        "order_id": order.id,
        "customer_name": order.customer_name,
        "product_name": order.product_name,
        "delivery_status": order.status
    }


# FULFILLMENT ANALYTICS

@app.get("/analytics")
def get_analytics(db: Session = Depends(get_db)):

    return {
        "total_orders": db.query(OrderDB).count(),
        "pending_orders": db.query(OrderDB).filter(
            OrderDB.status == "Pending"
        ).count(),
        "picked_orders": db.query(OrderDB).filter(
            OrderDB.status == "Picked"
        ).count(),
        "packed_orders": db.query(OrderDB).filter(
            OrderDB.status == "Packed"
        ).count(),
        "shipped_orders": db.query(OrderDB).filter(
            OrderDB.status == "Shipped"
        ).count(),
        "delivered_orders": db.query(OrderDB).filter(
            OrderDB.status == "Delivered"
        ).count(),
        "return_requested": db.query(OrderDB).filter(
            OrderDB.status == "Return Requested"
        ).count()
    }