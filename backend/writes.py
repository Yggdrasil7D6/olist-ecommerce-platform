import json
from decimal import Decimal
from typing import Annotated, Optional

from fastapi import APIRouter, HTTPException, Request
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, Field, NaiveDatetime, StringConstraints

from .database import POSTGRES_TEXT_PATTERN, write_cursor
from .orders import Payment, Review

class PaymentRequest(Request):
    async def json(self):
        # Decode the original JSON number exactly before checking BRL cent precision.
        # Converting through float first can round a sub-cent amount to valid cents.
        body = json.loads(await self.body(), parse_float=Decimal, parse_constant=Decimal)
        if isinstance(body, dict) and isinstance(body.get("payment_value"), Decimal):
            body["payment_value"] = str(body["payment_value"])
        return body


class PaymentRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request: Request):
            return await handler(PaymentRequest(request.scope, request.receive))

        return handle


router = APIRouter(tags=["write transactions"])
payments_router = APIRouter(route_class=PaymentRoute)
INT_MAX = 2_147_483_647
# Keep identifiers exact, including case. Require at least one non-space
# character and reject U+0000 before binding PostgreSQL text.
Identifier = Annotated[
    str, StringConstraints(min_length=1, max_length=128, pattern=r"^[^\x00]*[^\s\x00][^\x00]*$")
]
Comment = Annotated[str, StringConstraints(pattern=POSTGRES_TEXT_PATTERN)]


class ReviewInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_id: Identifier
    order_id: Identifier
    review_score: Annotated[int, Field(strict=True, ge=1, le=5)]
    review_creation_date: NaiveDatetime
    review_comment_title: Optional[Comment] = None
    review_comment_message: Optional[Comment] = None
    review_answer_timestamp: Optional[NaiveDatetime] = None


class PaymentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    payment_type: Identifier
    payment_installments: Annotated[int, Field(strict=True, ge=0, le=INT_MAX)]
    payment_value: Annotated[
        Decimal, Field(ge=0, max_digits=12, decimal_places=2, allow_inf_nan=False)
    ]


class CreatedReview(Review):
    review_row_id: int
    order_id: str


class CreatedPayment(Payment):
    order_id: str


def lock_order(cursor, order_id: str) -> None:
    cursor.execute("SELECT order_id FROM public.orders WHERE order_id = %s FOR UPDATE", (order_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=404, detail="Order not found.")


@router.post("/reviews", response_model=CreatedReview, status_code=201, responses={
    404: {"description": "Order not found"}, 409: {"description": "Review already recorded"},
    500: {"description": "Write failed"}, 503: {"description": "Database unavailable"},
})
def create_review(review: ReviewInput):
    """Record an order review. Reusing the same (review_id, order_id) returns 409."""
    with write_cursor() as cursor:
        lock_order(cursor, review.order_id)
        cursor.execute(
            """
            INSERT INTO public.order_reviews
                (review_id, order_id, review_score, review_comment_title, review_comment_message,
                 review_creation_date, review_answer_timestamp)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT ON CONSTRAINT uq_review_order DO NOTHING
            RETURNING review_row_id, review_id, order_id, review_score, review_comment_title,
                      review_comment_message, review_creation_date, review_answer_timestamp
            """,
            (review.review_id, review.order_id, review.review_score, review.review_comment_title,
             review.review_comment_message, review.review_creation_date, review.review_answer_timestamp),
        )
        row = cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=409, detail="Review already exists for this order.")
    return row


@payments_router.post("/orders/{order_id}/payments", response_model=CreatedPayment, status_code=201, responses={
    404: {"description": "Order not found"}, 409: {"description": "Payment sequence conflict"},
    500: {"description": "Write failed"}, 503: {"description": "Database unavailable"},
})
def create_payment(order_id: Identifier, payment: PaymentInput):
    """Append one simulated payment component. Each successful POST creates a new row."""
    with write_cursor() as cursor:
        lock_order(cursor, order_id)
        # A separate statement gets a fresh READ COMMITTED snapshot after the
        # lock wait, including the preceding writer's committed payment.
        cursor.execute(
            "SELECT MAX(payment_sequential) AS last FROM public.order_payments WHERE order_id = %s",
            (order_id,),
        )
        sequence = (cursor.fetchone()["last"] or 0) + 1
        if sequence > INT_MAX:
            raise HTTPException(status_code=409, detail="Payment sequence exhausted for this order.")
        cursor.execute(
            """
            INSERT INTO public.order_payments
                (order_id, payment_sequential, payment_type, payment_installments, payment_value)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (order_id, payment_sequential) DO NOTHING
            RETURNING order_id, payment_sequential, payment_type, payment_installments, payment_value
            """,
            (order_id, sequence, payment.payment_type, payment.payment_installments, payment.payment_value),
        )
        row = cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=409, detail="Payment sequence already exists for this order.")
    return row


router.include_router(payments_router)
