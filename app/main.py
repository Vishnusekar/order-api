from uuid import uuid4

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(
    title="Order API",
    description="A minimal API for creating orders",
    version="1.0.0",
)


class OrderRequest(BaseModel):
    product: str
    quantity: int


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
