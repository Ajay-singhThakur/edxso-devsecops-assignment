import logging
import json
import uuid

from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from prometheus_client import Counter, Histogram, make_asgi_app

from .database import Base, engine, get_db
from .models import User, VideoJob, CreditTransaction
from .schemas import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    GenerateRequest,
    JobResponse,
)
from .security import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
)
from .queue import video_queue
from .tasks import finalize_job


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("edxso-api")

app = FastAPI(
    title="EDXSO AI Video Platform API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
)

REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration",
    ["method", "path"],
)

app.mount("/metrics", make_asgi_app())


@app.middleware("http")
async def request_monitoring(request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))

    import time
    start = time.perf_counter()

    try:
        response = await call_next(request)
    except Exception:
        logger.exception(
            json.dumps({"event": "request_error", "request_id": request_id})
        )
        raise

    duration = time.perf_counter() - start

    route = request.scope.get("route")
    path = getattr(route, "path", request.url.path)

    REQUEST_COUNT.labels(
        request.method,
        path,
        str(response.status_code),
    ).inc()

    REQUEST_DURATION.labels(request.method, path).observe(duration)

    response.headers["X-Request-ID"] = request_id

    logger.info(
        json.dumps(
            {
                "event": "http_request",
                "request_id": request_id,
                "method": request.method,
                "path": path,
                "status": response.status_code,
                "duration_seconds": round(duration, 4),
            }
        )
    )

    return response


@app.on_event("startup")
def startup():
    # Convenient for this local assignment demo.
    # Use Alembic migrations for production deployments.
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/api/auth/register")
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.username == data.username).first()

    if existing:
        raise HTTPException(status_code=409, detail="Username already exists")

    user = User(
        username=data.username,
        password_hash=hash_password(data.password),
        credits_available=100,
        credits_reserved=0,
    )

    db.add(user)

    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Username already exists")

    return {
        "message": "Registration successful",
        "username": user.username,
        "starting_credits": user.credits_available,
    }


@app.post("/api/auth/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == data.username).first()

    if user is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer",
    }


@app.post("/api/generate", response_model=JobResponse)
def generate_video(
    data: GenerateRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if idempotency_key and len(idempotency_key) > 100:
        raise HTTPException(status_code=400, detail="Idempotency key is too long")

    if idempotency_key:
        existing = (
            db.query(VideoJob)
            .filter(
                VideoJob.user_id == current_user.id,
                VideoJob.idempotency_key == idempotency_key,
            )
            .first()
        )

        if existing:
            return {
                "job_id": existing.id,
                "status": existing.status,
                "message": "Existing job returned for this idempotency key",
            }

    user = (
        db.query(User)
        .filter(User.id == current_user.id)
        .with_for_update()
        .first()
    )

    if user.credits_available < 1:
        raise HTTPException(status_code=402, detail="Insufficient credits")

    user.credits_available -= 1
    user.credits_reserved += 1

    job = VideoJob(
        user_id=user.id,
        prompt=data.prompt,
        idempotency_key=idempotency_key,
        status="queued",
    )

    db.add(job)
    db.flush()

    db.add(
        CreditTransaction(
            user_id=user.id,
            job_id=job.id,
            event="reserved",
            amount=1,
        )
    )

    job_id = job.id
    db.commit()

    try:
        video_queue.enqueue(
            "app.tasks.process_video_job",
            job_id,
            job_id=job_id,
            result_ttl=3600,
            failure_ttl=86400,
        )
    except Exception:
        db.rollback()
        finalize_job(
            db,
            job_id,
            success=False,
            message="Unable to add job to the processing queue",
        )
        raise HTTPException(status_code=503, detail="Queue is unavailable")

    return {
        "job_id": job_id,
        "status": "queued",
        "message": "Video generation job accepted",
    }


@app.get("/api/jobs/{job_id}")
def get_job_status(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = (
        db.query(VideoJob)
        .filter(
            VideoJob.id == job_id,
            VideoJob.user_id == current_user.id,
        )
        .first()
    )

    if job is None:
        # Do not disclose whether another user's job exists.
        raise HTTPException(status_code=404, detail="Job not found")

    return {
        "job_id": job.id,
        "status": job.status,
        "result": job.result,
        "error": job.error_message,
        "created_at": job.created_at,
        "completed_at": job.completed_at,
    }


@app.get("/api/credits")
def get_credits(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == current_user.id).first()

    return {
        "available": user.credits_available,
        "reserved": user.credits_reserved,
    }