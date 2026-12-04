from datetime import datetime
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, HTTPException, Path, Query
from pydantic import BaseModel

from .database import POSTGRES_TEXT_PATTERN, read_cursor

router = APIRouter(prefix="/orders", tags=["orders"])


class OrderSummary(BaseModel):
    order_id: str
    order_status: str
    order_purchase_timestamp: datetime


class OrdersPage(BaseModel):
    orders: list[OrderSummary]
    limit: int
    offset: int
    has_more: bool


class OrderItem(BaseModel):
    order_item_id: int
    product_id: str
    category_label: str
    seller_id: str
    shipping_limit_date: datetime
    price: Decimal
    freight_value: Decimal


class Payment(BaseModel):
    payment_sequential: int
    payment_type: str
    payment_installments: int
    payment_value: Decimal


class Review(BaseModel):
    review_id: str
    review_score: int
    review_comment_title: Optional[str]
    review_comment_message: Optional[str]
    review_creation_date: datetime
    review_answer_timestamp: Optional[datetime]


class OrderDetail(OrderSummary):
    customer_unique_id: str
    customer_city: str
    customer_state: str
    order_approved_at: Optional[datetime]
    order_delivered_carrier_date: Optional[datetime]
    order_delivered_customer_date: Optional[datetime]
    order_estimated_delivery_date: Optional[datetime]
    items: list[OrderItem]
    payments: list[Payment]
    reviews: list[Review]


@router.get("", response_model=OrdersPage)
def list_orders(
    customer_unique_id: str = Query(min_length=1, max_length=128, pattern=POSTGRES_TEXT_PATTERN),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=2_147_483_647),
):
    buyer_id = customer_unique_id.strip()
    if not buyer_id:
        raise HTTPException(status_code=422, detail="Enter a buyer ID.")

    with read_cursor() as cursor:
        cursor.execute(
            """
            SELECT o.order_id, o.order_status, o.order_purchase_timestamp
            FROM public.customers AS c
            JOIN public.orders AS o ON o.customer_id = c.customer_id
            WHERE c.customer_unique_id = %s
            ORDER BY o.order_purchase_timestamp DESC, o.order_id ASC
            LIMIT %s OFFSET %s
            """,
            (buyer_id, limit + 1, offset),
        )
        rows = cursor.fetchall()

    return {"orders": rows[:limit], "limit": limit, "offset": offset, "has_more": len(rows) > limit}


@router.get("/{order_id}", response_model=OrderDetail)
def get_order(order_id: str = Path(min_length=1, max_length=128, pattern=POSTGRES_TEXT_PATTERN)):
    with read_cursor() as cursor:
        cursor.execute(
            """
            SELECT o.order_id, o.order_status, o.order_purchase_timestamp,
                   o.order_approved_at, o.order_delivered_carrier_date,
                   o.order_delivered_customer_date, o.order_estimated_delivery_date,
                   c.customer_unique_id, c.customer_city, c.customer_state
            FROM public.orders AS o
            JOIN public.customers AS c ON c.customer_id = o.customer_id
            WHERE o.order_id = %s
            """,
            (order_id,),
        )
        order = cursor.fetchone()
        if order is None:
            raise HTTPException(status_code=404, detail="Order not found.")

        # Read each child collection independently to preserve its original row count.
        cursor.execute(
            """
            SELECT i.order_item_id, i.product_id, i.seller_id, i.shipping_limit_date,
                   i.price, i.freight_value,
                   COALESCE(ct.product_category_name_english,
                            p.product_category_name, 'Uncategorized') AS category_label
            FROM public.order_items AS i
            JOIN public.products AS p ON p.product_id = i.product_id
            LEFT JOIN public.category_translation AS ct
              ON ct.product_category_name = p.product_category_name
            WHERE i.order_id = %s
            ORDER BY i.order_item_id
            """,
            (order_id,),
        )
        order["items"] = cursor.fetchall()

        cursor.execute(
            """
            SELECT payment_sequential, payment_type, payment_installments, payment_value
            FROM public.order_payments
            WHERE order_id = %s
            ORDER BY payment_sequential
            """,
            (order_id,),
        )
        order["payments"] = cursor.fetchall()

        cursor.execute(
            """
            SELECT review_id, review_score, review_comment_title, review_comment_message,
                   review_creation_date, review_answer_timestamp
            FROM public.order_reviews
            WHERE order_id = %s
            ORDER BY review_creation_date, review_row_id
            """,
            (order_id,),
        )
        order["reviews"] = cursor.fetchall()

    return order
