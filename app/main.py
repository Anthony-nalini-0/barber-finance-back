from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.routes import auth, users, transactions, barbers, dashboard, reports

limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="barber finance API",
    description="Sistema de gestão financeira e operacional para barbearias",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://barber-finance-front.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"error": "rate_limit_exceeded", "message": "Muitas requisições. Tente novamente mais tarde."},
    )


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(barbers.router)
app.include_router(transactions.router)
app.include_router(dashboard.router)
app.include_router(reports.router)


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "product": "Aureum Barber API", "version": "1.0.0"}
