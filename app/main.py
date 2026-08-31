import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.database import init_db
from app.messages.router import router as messages_router
from app.messages.schemas import MessageError
from app.messages.service import RulesValidationError

from slowapi import  _rate_limit_exceeded_handler
from app.core.rate_limiter import limiter
from slowapi.errors import RateLimitExceeded

logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

logger = logging.getLogger("ne_bot")

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

app = FastAPI(title="NE Bot Messages API", version="1.0.0", lifespan=lifespan)
app.state.limiter = limiter

app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    error = exc.detail if isinstance(exc.detail, dict) else {
        "code": "ERROR",
        "message": str(exc.detail),
        "details": str(exc.detail),
    }
    return JSONResponse(status_code=exc.status_code, content=MessageError(error=error).model_dump())


@app.exception_handler(RulesValidationError)
async def message_validation_error_handler(request: Request, exc: RulesValidationError):
    error = {"code": "INVALID_FORMAT", "message": str(exc), "details": str(exc)}
    return JSONResponse(status_code=422, content=MessageError(error=error).model_dump())


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    details = "; ".join(f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}" for err in exc.errors())
    error = {"code": "INVALID_REQUEST", "message": "Formato de mensaje inválido", "details": details}
    return JSONResponse(status_code=400, content=MessageError(error=error).model_dump())


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error while processing %s %s", request.method, request.url.path)
    error = {"code": "INTERNAL_SERVER_ERROR", "message": "Error interno del servidor", "details": None }
    return JSONResponse(status_code=500, content=MessageError(error=error).model_dump())

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def log_requests(request: Request, call_next):
    response = await call_next(request)
    logger.info("%s %s -> %s", request.method, request.url.path, response.status_code)
    return response

app.include_router(messages_router, prefix="/api")

@app.get("/")
def read_root():
    return {"message": "NE Bot API is running"}


@app.get("/health")
def health_check():
    return {"status": "ok"}
