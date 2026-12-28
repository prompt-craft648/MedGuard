"""FastAPI application entry point."""

import logging
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.database import Base, SessionLocal, engine
from app.routers import dashboard, inventory, medicines, members, safety
from app.seed import init_db_and_seed

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        init_db_and_seed(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="MedGuard 家庭智能药箱 API",
    version="2.2.0",
    description="家庭药箱防过期与四阶确定性药物成分冲突检测后端服务",
    lifespan=lifespan,
)

app.add_middleware(GZipMiddleware, minimum_size=500)


@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=[],
    allow_origin_regex=(
        r"^https?://(localhost|127\.0\.0\.1|"
        r"192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+|"
        r"172\.(1[6-9]|2\d|3[01])\.\d+\.\d+)(:\d+)?$"
    ),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Process-Time-Ms"],
)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail,
            "error": {
                "code": f"HTTP_{exc.status_code}",
                "message": str(exc.detail),
                "path": request.url.path,
            },
        },
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    raw_errors = []
    for err in exc.errors():
        cleaned = dict(err)
        if isinstance(cleaned.get("ctx"), dict):
            cleaned["ctx"] = {
                k: str(v) if isinstance(v, Exception) else v
                for k, v in cleaned["ctx"].items()
            }
        raw_errors.append(cleaned)
    encoded_errors = jsonable_encoder(raw_errors)
    first_msg = (
        encoded_errors[0].get("msg", "请求参数校验失败")
        if encoded_errors
        else "请求参数校验失败"
    )
    return JSONResponse(
        status_code=422,
        content={
            "detail": encoded_errors,
            "error": {
                "code": "VALIDATION_ERROR",
                "message": first_msg,
                "path": request.url.path,
            },
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, _exc: Exception):
    logger.exception("Unhandled server error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "服务器内部异常，请稍后重试",
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "服务器内部异常，请稍后重试",
                "path": request.url.path,
            },
        },
    )


app.include_router(dashboard.router)
app.include_router(members.router)
app.include_router(medicines.router)
app.include_router(inventory.router)
app.include_router(safety.router)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "medbox-safety-api"}
