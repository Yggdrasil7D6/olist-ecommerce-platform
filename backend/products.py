from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from psycopg2 import sql
from pydantic import BaseModel

from .database import POSTGRES_TEXT_PATTERN, read_cursor

router = APIRouter(prefix="/products", tags=["products"])

CATALOG_ROWS = sql.SQL("""
    SELECT p.product_id, p.product_category_name,
           replace(COALESCE(t.product_category_name_english,
                            p.product_category_name, 'Uncategorized'), '_', ' ') AS category_label
    FROM public.products AS p
    LEFT JOIN public.category_translation AS t
      ON t.product_category_name = p.product_category_name
""")


class Category(BaseModel):
    product_category_name: Optional[str]
    category_label: str


class Product(Category):
    product_id: str
    historical_min_price: Optional[Decimal]


class ProductsPage(BaseModel):
    products: list[Product]
    limit: int
    offset: int
    has_more: bool


@router.get("/categories", response_model=list[Category])
def list_categories():
    with read_cursor() as cursor:
        cursor.execute(sql.SQL("""
            SELECT DISTINCT product_category_name, category_label
            FROM ({rows}) AS catalog
            ORDER BY category_label, product_category_name NULLS LAST
        """).format(rows=CATALOG_ROWS))
        return cursor.fetchall()


@router.get("", response_model=ProductsPage)
def list_products(
    category: Optional[str] = Query(
        default=None, max_length=128, pattern=POSTGRES_TEXT_PATTERN,
        description="Source category key. Send an empty value for uncategorized products.",
    ),
    keyword: Optional[str] = Query(
        default=None, max_length=128, pattern=POSTGRES_TEXT_PATTERN,
        description="Case-insensitive substring of a product ID or category.",
    ),
    min_price: Optional[Decimal] = Query(default=None, ge=0, max_digits=12, decimal_places=2),
    max_price: Optional[Decimal] = Query(default=None, ge=0, max_digits=12, decimal_places=2),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=2_147_483_647),
):
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(status_code=422, detail="Minimum price must be less than or equal to maximum price.")

    filters = []
    values = []
    if category == "":
        filters.append(sql.SQL("c.product_category_name IS NULL"))
    elif category is not None:
        filters.append(sql.SQL("c.product_category_name = %s"))
        values.append(category)

    term = keyword.strip() if keyword else ""
    if term:
        filters.append(sql.SQL("""
            (strpos(lower(c.product_id), lower(%s)) > 0
             OR strpos(lower(c.category_label), lower(%s)) > 0
             OR strpos(lower(c.product_category_name), lower(%s)) > 0)
        """))
        values.extend((term, term, term))

    if min_price is not None:
        filters.append(sql.SQL("p.historical_min_price >= %s"))
        values.append(min_price)
    if max_price is not None:
        filters.append(sql.SQL("p.historical_min_price <= %s"))
        values.append(max_price)

    # Use the lowest recorded item price in BRL, without freight. Unpriced rows
    # stay in the catalog when no price filter is applied.
    statement = sql.SQL("""
        WITH catalog AS ({rows}), price_history AS (
            SELECT product_id, min(price) AS historical_min_price
            FROM public.order_items
            GROUP BY product_id
        )
        SELECT c.product_id, c.product_category_name, c.category_label, p.historical_min_price
        FROM catalog AS c
        LEFT JOIN price_history AS p ON p.product_id = c.product_id
        WHERE {filters}
        ORDER BY c.product_id
        LIMIT %s OFFSET %s
    """).format(rows=CATALOG_ROWS, filters=sql.SQL(" AND ").join(filters) if filters else sql.SQL("TRUE"))

    with read_cursor() as cursor:
        cursor.execute(statement, (*values, limit + 1, offset))
        products = cursor.fetchall()

    return {"products": products[:limit], "limit": limit, "offset": offset, "has_more": len(products) > limit}
