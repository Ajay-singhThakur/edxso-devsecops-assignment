import os
from datetime import datetime, timedelta, timezone

from .database import SessionLocal
from .models import VideoJob
from .queue import video_queue
from .tasks import finalize_job


def recover_abandoned_jobs():
    db = SessionLocal()

    try:
        timeout_minutes = int(os.getenv("JOB_STALE_MINUTES", "5"))
        cutoff = datetime.now(timezone.utc) - timedelta(
            minutes=timeout_minutes
        )

        stale_jobs = (
            db.query(VideoJob)
            .filter(
                VideoJob.status.in_(["queued", "processing"]),
                VideoJob.updated_at < cutoff,
            )
            .all()
        )

        recovered = 0
        failed = 0

        for job in stale_jobs:
            job_id = job.id

            try:
                rq_job = video_queue.fetch_job(job_id)

                if rq_job and rq_job.get_status() in (
                    "queued",
                    "started",
                    "deferred",
                ):
                    continue

                # Requeue only if the original RQ job is missing or failed.
                if rq_job is None or rq_job.get_status() == "failed":
                    job.status = "queued"
                    db.commit()

                    video_queue.enqueue(
                        "app.tasks.process_video_job",
                        job_id,
                        job_id=job_id,
                        result_ttl=3600,
                        failure_ttl=86400,
                    )
                    recovered += 1

            except Exception:
                db.rollback()

                try:
                    finalize_job(
                        db,
                        job_id,
                        success=False,
                        message="Job could not be recovered after worker interruption",
                    )
                    failed += 1
                except Exception:
                    db.rollback()

        return {
            "recovered": recovered,
            "failed": failed,
        }

    finally:
        db.close()


if __name__ == "__main__":
    print(recover_abandoned_jobs())