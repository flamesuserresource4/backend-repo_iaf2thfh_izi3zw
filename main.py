import os
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import hmac
import hashlib
import base64

from database import db, create_document, get_documents
from schemas import Event, Registration, Payment

app = FastAPI(title="AWS Cloud Club Student Community Day 2025 - Ahmedabad API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root():
    return {"message": "AWS Cloud Club Student Community Day 2025 - Ahmedabad Backend"}


@app.get("/test")
def test_database():
    response = {
        "backend": "✅ Running",
        "database": "❌ Not Available",
        "database_url": None,
        "database_name": None,
        "connection_status": "Not Connected",
        "collections": []
    }
    try:
        if db is not None:
            response["database"] = "✅ Available"
            response["database_url"] = "✅ Set" if os.getenv("DATABASE_URL") else "❌ Not Set"
            response["database_name"] = os.getenv("DATABASE_NAME") or "❓ Unknown"
            try:
                collections = db.list_collection_names()
                response["collections"] = collections[:10]
                response["database"] = "✅ Connected & Working"
                response["connection_status"] = "Connected"
            except Exception as e:
                response["database"] = f"⚠️  Connected but Error: {str(e)[:80]}"
        else:
            response["database"] = "⚠️  Available but not initialized"
    except Exception as e:
        response["database"] = f"❌ Error: {str(e)[:80]}"
    return response


# Seed a default event if not present
@app.post("/api/event/seed")
def seed_event():
    existing = get_documents("event", {}, limit=1)
    if existing:
        return {"status": "ok", "message": "Event already exists"}

    event = Event(
        title="AWS Cloud Club Student Community Day 2025",
        subtitle="Ahmedabad",
        venue="[Your College], Ahmedabad",
        city="Ahmedabad",
        date="2025-02-15",
        start_time="09:00 AM",
        end_time="05:00 PM",
        about="A community-driven day of talks, workshops, and networking around AWS & Cloud.",
        price_in_inr=299,
        agenda=[
            {"time": "09:00", "title": "Registration & Breakfast"},
            {"time": "10:00", "title": "Keynote"},
        ],
        speakers=[
            {"name": "To Be Announced", "title": ""}
        ],
        sponsors=[
            {"name": "Sponsor 1"}
        ],
    )
    create_document("event", event)
    return {"status": "ok", "message": "Event seeded"}


@app.get("/api/event")
def get_event():
    docs = get_documents("event", {}, limit=1)
    if not docs:
        raise HTTPException(status_code=404, detail="Event not configured")
    # convert ObjectId
    doc = docs[0]
    if "_id" in doc:
        doc["_id"] = str(doc["_id"])
    return doc


class CreateOrderRequest(BaseModel):
    name: str
    email: str
    phone: str
    college: str
    ticket_type: str = "student"


@app.post("/api/registration/create-order")
def create_order(payload: CreateOrderRequest):
    # amount in paise for Razorpay
    from math import floor

    event_docs = get_documents("event", {}, limit=1)
    if not event_docs:
        raise HTTPException(status_code=400, detail="Event not configured")
    event = event_docs[0]
    price_in_inr = int(event.get("price_in_inr", 0))
    amount_paise = price_in_inr * 100

    key_id = os.getenv("RAZORPAY_KEY_ID")
    key_secret = os.getenv("RAZORPAY_KEY_SECRET")
    if not key_id or not key_secret:
        raise HTTPException(status_code=500, detail="Razorpay keys not configured")

    # Create order via Razorpay Orders API
    import requests
    auth = (key_id, key_secret)
    order_payload = {
        "amount": amount_paise,
        "currency": "INR",
        "payment_capture": 1,
        "notes": {
            "email": payload.email,
            "name": payload.name,
            "ticket_type": payload.ticket_type,
            "college": payload.college
        }
    }
    r = requests.post("https://api.razorpay.com/v1/orders", auth=auth, json=order_payload, timeout=15)
    if r.status_code != 200 and r.status_code != 201:
        raise HTTPException(status_code=502, detail=f"Failed to create order: {r.text}")
    order = r.json()

    reg = Registration(
        name=payload.name,
        email=payload.email,
        phone=payload.phone,
        college=payload.college,
        ticket_type=payload.ticket_type,
        amount=amount_paise,
        status="initiated",
        order_id=order.get("id"),
        notes=order.get("notes", {})
    )
    create_document("registration", reg)

    return {
        "order_id": order.get("id"),
        "amount": amount_paise,
        "currency": "INR",
        "razorpay_key": key_id,
        "name": payload.name,
        "email": payload.email,
        "phone": payload.phone,
    }


class VerifyPaymentRequest(BaseModel):
    order_id: str
    payment_id: str
    signature: str


@app.post("/api/registration/verify-payment")
def verify_payment(payload: VerifyPaymentRequest):
    key_secret = os.getenv("RAZORPAY_KEY_SECRET")
    if not key_secret:
        raise HTTPException(status_code=500, detail="Razorpay keys not configured")

    body = f"{payload.order_id}|{payload.payment_id}".encode()
    expected_signature = hmac.new(key_secret.encode(), body, hashlib.sha256).hexdigest()

    if expected_signature != payload.signature:
        raise HTTPException(status_code=400, detail="Invalid payment signature")

    # Save payment success
    payment = Payment(
        order_id=payload.order_id,
        payment_id=payload.payment_id,
        signature=payload.signature,
        status="captured",
        amount=0,
    )
    create_document("payment", payment)

    return {"status": "success"}


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
