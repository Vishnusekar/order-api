from uuid import uuid4

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field, field_validator

app = FastAPI(
    title="Order API",
    description="A minimal API for creating orders",
    version="1.0.0",
)


class OrderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    product: str
    quantity: int = Field(strict=True, gt=0)

    @field_validator("product", mode="before")
    @classmethod
    def normalize_product(cls, value):
        if not isinstance(value, str):
            return value

        normalized = value.strip()
        if not normalized:
            raise ValueError("product must not be empty")
        return normalized


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/orders")
def create_order(order: OrderRequest):
    return {
        "order_id": str(uuid4()),
        "product": order.product,
        "quantity": order.quantity,
        "status": "created",
    }
