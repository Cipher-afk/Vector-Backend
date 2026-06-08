from fastapi import FastAPI
from db_config import init_db
from contextlib import asynccontextmanager
from auth.router import router as auth_router
from payment.router import router as payment_router
from middleware import register_middleware
from scheduler import scheduler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.requests import Request


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Server starting")
    await init_db()
    scheduler.start()
    yield
    print("Server Ending")
    scheduler.shutdown()


version = "v1"
app = FastAPI(title="Vector", lifespan=lifespan, version=version)

register_middleware(app=app)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc):
    print(f"VAlidation error: {exc.errors()}")
    return JSONResponse(status_code=422, content={"detail": exc.errors()})


app.include_router(auth_router, prefix=f"/auth/{version}")
app.include_router(payment_router, prefix=f"/payment/{version}")
