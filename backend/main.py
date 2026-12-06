from fastapi import FastAPI

from .analytics import router as analytics_router
from .orders import router as orders_router
from .products import router as products_router
from .writes import router as writes_router

app = FastAPI(title="Olist E-commerce API")
app.include_router(orders_router)
app.include_router(products_router)
app.include_router(analytics_router)
app.include_router(writes_router)


@app.get("/health")
def health():
    return {"status": "ok"}
