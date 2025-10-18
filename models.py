from sqlmodel import SQLModel, Field
from typing import Optional
import datetime

class Listing(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    source_id: str
    title: Optional[str]
    brand: Optional[str]
    price: Optional[float]
    shipping: Optional[float]
    currency: Optional[str]
    condition: Optional[str]
    size: Optional[str]
    location: Optional[str]
    url: Optional[str]
    image_url: Optional[str]
    image_hash: Optional[str]
    created_at: datetime.datetime = Field(default_factory=datetime.datetime.utcnow)
    updated_at: datetime.datetime = Field(default_factory=datetime.datetime.utcnow)
