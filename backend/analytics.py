from datetime import date
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from psycopg2.errors import UndefinedTable
from pydantic import BaseModel

from .database import read_cursor

router = APIRouter(tags=["analytics"])


class Headline(BaseModel):
    order_count: int
    payment_value: Decimal


class CategorySales(BaseModel):
    sales_rank: int
    category_key: Optional[str]
    category_label: str
    order_count: int
    merchandise_value: Decimal


class SellerSales(BaseModel):
    sales_rank: int
    seller_id: str
    seller_city: str
    seller_state: str
    order_count: int
    merchandise_value: Decimal


class CustomerValue(BaseModel):
    customer_unique_id: str
    order_count: int
    payment_value: Decimal


class MonthlyTrend(BaseModel):
    month_start: date
    is_boundary_month: bool
    order_count: int
    order_item_total: Decimal
    payment_value: Decimal


class DeliveryMetric(BaseModel):
    metric_name: str
    metric_unit: str
    delivered_order_count: int
    valid_count: int
    missing_count: int
    negative_count: int
    excluded_count: int
    mean_duration: Optional[Decimal]
    on_time_count: Optional[int]
    on_time_rate_pct: Optional[Decimal]


class ReviewBin(BaseModel):
    review_score: int
    review_count: int
    review_pct: Optional[Decimal]


class DeliveryReviewGroup(BaseModel):
    delivery_group: str
    review_count: int
    avg_review_score: Optional[Decimal]


class AnalyticsSnapshot(BaseModel):
    headline: Headline
    categories: list[CategorySales]
    sellers: list[SellerSales]
    buyers: list[CustomerValue]
    monthly: list[MonthlyTrend]
    delivery: list[DeliveryMetric]
    reviews: list[ReviewBin]
    reviews_by_delivery: list[DeliveryReviewGroup]


LEADERBOARDS = {
    "categories": """
        SELECT sales_rank, category_key, category_label, order_count, merchandise_value
        FROM public.v_m5_category_sales
        ORDER BY sales_rank, category_key NULLS LAST
        LIMIT %s
    """,
    "sellers": """
        SELECT sales_rank, seller_id, seller_city, seller_state, order_count, merchandise_value
        FROM public.v_m5_seller_sales
        ORDER BY sales_rank, seller_id
        LIMIT %s
    """,
    "buyers": """
        SELECT customer_unique_id, order_count, payment_value
        FROM public.v_m5_customer_value
        ORDER BY payment_value DESC, customer_unique_id
        LIMIT %s
    """,
}

REPORTS = {
    "monthly": """
        SELECT month_start, is_boundary_month, order_count, order_item_total, payment_value
        FROM public.v_m5_monthly_trends
        ORDER BY month_start
    """,
    "delivery": """
        SELECT metric_name, metric_unit, delivered_order_count, valid_count, missing_count,
               negative_count, excluded_count, mean_duration, on_time_count, on_time_rate_pct
        FROM public.v_m5_delivery_performance
        ORDER BY metric_name
    """,
    "reviews": """
        SELECT review_score, review_count, review_pct
        FROM public.v_m5_review_distribution
        ORDER BY review_score
    """,
    "reviews_by_delivery": """
        SELECT delivery_group, review_count, avg_review_score
        FROM public.v_m5_reviews_by_delivery
        ORDER BY delivery_group
    """,
}


@router.get("/analytics", response_model=AnalyticsSnapshot)
def analytics_snapshot(top: int = Query(default=10, ge=1, le=25)):
    results = {}
    try:
        with read_cursor() as cursor:
            for name, query in LEADERBOARDS.items():
                cursor.execute(query, (top,))
                results[name] = cursor.fetchall()
            for name, query in REPORTS.items():
                cursor.execute(query)
                results[name] = cursor.fetchall()
    except UndefinedTable as error:
        raise HTTPException(status_code=503, detail="Set up the analytics views with db/analytics_views.sql.") from error

    monthly = results["monthly"]
    results["headline"] = {
        "order_count": sum(month["order_count"] for month in monthly),
        "payment_value": sum((month["payment_value"] for month in monthly), Decimal("0.00")),
    }
    return results
