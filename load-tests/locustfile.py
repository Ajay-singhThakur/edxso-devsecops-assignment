import os
import time
import uuid

import gevent
from locust import HttpUser, task, constant


class EDXSOUser(HttpUser):
    wait_time = constant(1)

    def on_start(self):
        token = os.getenv("LOAD_TEST_TOKEN")

        if not token:
            raise RuntimeError("LOAD_TEST_TOKEN environment variable is missing")

        self.user_id = uuid.uuid4().hex
        self.headers = {
            "Authorization": f"Bearer {token}"
        }

    @task
    def submit_and_track_job(self):
        response = self.client.post(
            "/api/generate",
            headers={
                **self.headers,
                "Idempotency-Key": f"load-{self.user_id}",
            },
            json={
                "prompt": "Create a fictional video about cloud computing"
            },
            name="/api/generate",
        )

        if response.status_code != 200:
            self.stop()
            return

        job_id = response.json()["job_id"]
        deadline = time.time() + 600

        while time.time() < deadline:
            status_response = self.client.get(
                f"/api/jobs/{job_id}",
                headers=self.headers,
                name="/api/jobs/[job_id]",
            )

            if status_response.status_code != 200:
                break

            status = status_response.json()["status"]

            if status in ("succeeded", "failed"):
                break

            gevent.sleep(1)

        self.stop()
