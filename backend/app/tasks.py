import os
import time
import random

from datetime import datetime, timezone
from sqlalchemy.orm import Session

from .database import SessionLocal
from .models import User, VideoJob, CreditTransaction


def finalize_job(db: Session, job_id: str, success: bool, message: str):
    job = (
        db.query(VideoJob)
        .filter(VideoJob.id == job_id)
        .with_for_update()
        .first()
    )

    if job is None or job.status in ("succeeded", "failed"):
        return

    user = (
        db.query(User)
        .filter(User.id == job.user_id)
        .with_for_update()
        .first()
    )

    if user is None:
        raise RuntimeError("Job owner does not exist")

    if success:
        event = "charged"
        job.status = "succeeded"
        job.result = message
        job.error_message = None
    else:
        event = "released"
        job.status = "failed"
        job.error_message = message
        user.credits_available += 1

    existing = (
        db.query(CreditTransaction)
        .filter(
            CreditTransaction.job_id == job_id,
            CreditTransaction.event == event,
        )
        .first()
    )

    if existing is None:
        user.credits_reserved -= 1

        db.add(
            CreditTransaction(
                user_id=user.id,
                job_id=job_id,
                event=event,
                amount=1,
            )
        )

    job.completed_at = datetime.now(timezone.utc)
    db.commit()


def process_video_job(job_id: str):
    db = SessionLocal()

    try:
        job = (
            db.query(VideoJob)
            .filter(VideoJob.id == job_id)
            .with_for_update()
            .first()
        )

        # Only one worker may claim a queued job.
        # The row lock prevents simultaneous claims.
        if job is None or job.status != "queued":
            db.rollback()
            return

        job.status = "processing"
        job.updated_at = datetime.now(timezone.utc)
        db.commit()

        minimum = int(os.getenv("JOB_DURATION_MIN", "30"))
        maximum = int(os.getenv("JOB_DURATION_MAX", "90"))

        if minimum < 1 or maximum < minimum:
            raise ValueError("Invalid job duration configuration")

        time.sleep(random.randint(minimum, maximum))

        # Deterministic failure case for testing credit refunds.
        if job.prompt.startswith("[fail]"):
            raise RuntimeError("Simulated video generation failure")

        finalize_job(
            db,
            job_id,
            success=True,
            message="Video generated successfully (simulated output).",
        )

    except Exception as exc:
        db.rollback()

        try:
            finalize_job(
                db,
                job_id,
                success=False,
                message=str(exc)[:500],
            )
        except Exception:
            db.rollback()
            raise

    finally:
        db.close()