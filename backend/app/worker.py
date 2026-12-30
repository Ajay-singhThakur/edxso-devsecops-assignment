from rq import Worker

from .queue import redis_connection, video_queue

if __name__ == "__main__":
    worker = Worker(
        [video_queue],
        connection=redis_connection,
    )

    worker.work()