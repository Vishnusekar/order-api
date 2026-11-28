import logging
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

logger = logging.getLogger("order-api")


@asynccontextmanager
async def lifespan(application: FastAPI):
    logger.info("application starting")
    yield
    logger.info("application shutdown initiated")


app = FastAPI(
    title="Order API",
    description="A minimal API for creating orders",
    version="1.0.0",
    lifespan=lifespan,
)


@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(request, exc):
    detail = [
        {
            "type": error["type"],
            "loc": list(error["loc"]),
            "msg": error["msg"],
        }
        for error in exc.errors()
    ]
    return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, content={"detail": detail})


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
    logger.info("health check passed")
    return {"status": "healthy"}


@app.post("/orders", status_code=status.HTTP_201_CREATED)
def create_order(order: OrderRequest):
    response = {
        "order_id": str(uuid4()),
        "product": order.product,
        "quantity": order.quantity,
        "status": "created",
    }
    logger.info("order creation succeeded")
    return response
