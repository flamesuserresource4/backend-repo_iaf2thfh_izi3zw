"""
Database Schemas for AWS Cloud Club Student Community Day 2025 - Ahmedabad

Each Pydantic model corresponds to a MongoDB collection (lowercased class name).
"""

from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List, Literal
from datetime import datetime


class Event(BaseModel):
    title: str = Field(..., description="Event title")
    subtitle: Optional[str] = Field(None, description="Tagline or subtitle")
    venue: str = Field(..., description="Venue name and address")
    city: str = Field(..., description="City name")
    date: str = Field(..., description="Event date (human readable)")
    start_time: Optional[str] = Field(None, description="Start time")
    end_time: Optional[str] = Field(None, description="End time")
    about: Optional[str] = Field(None, description="About the event")
    price_in_inr: int = Field(..., ge=0, description="Ticket price in INR")
    currency: Literal["INR"] = "INR"
    agenda: Optional[List[dict]] = Field(default_factory=list, description="Agenda items")
    speakers: Optional[List[dict]] = Field(default_factory=list, description="Speakers list")
    sponsors: Optional[List[dict]] = Field(default_factory=list, description="Sponsors list")


class Registration(BaseModel):
    name: str
    email: EmailStr
    phone: str = Field(..., min_length=8, max_length=15)
    college: str
    ticket_type: Literal["student", "faculty", "guest"] = "student"
    amount: int = Field(..., ge=0, description="Amount to be charged in paise")
    currency: Literal["INR"] = "INR"
    status: Literal["initiated", "paid", "failed"] = "initiated"
    order_id: Optional[str] = None
    payment_id: Optional[str] = None
    notes: Optional[dict] = Field(default_factory=dict)


class Payment(BaseModel):
    order_id: str
    payment_id: Optional[str] = None
    signature: Optional[str] = None
    status: Literal["created", "captured", "failed", "refunded"] = "created"
    amount: int
    currency: Literal["INR"] = "INR"
    email: Optional[EmailStr] = None
    name: Optional[str] = None
    created_at: Optional[datetime] = None
    meta: Optional[dict] = Field(default_factory=dict)
