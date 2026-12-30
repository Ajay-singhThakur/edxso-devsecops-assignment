
import time
import uuid

import gevent
from locust import HttpUser, task, constant


class EDXSOUser(HttpUser):
    wait_time = constant(1)

    def on_start(self):
        # Every simulated user receives a unique test account.
        self.username = "load_" + uuid.uuid4().hex[:12]
        self.password = "LoadTest123!"

        register = self.client.post(
            "/api/auth/register",
            json={
                "username": self.username,
                "password": self.password,
            },
            name="/api/auth/register",
        )

        if register.status_code != 200:
            self.environment.events.request.fire(
                request_type="SETUP",
                name="register_user",
                response_time=0,
                response_length=0,
                exception=Exception(register.text),
                context={},
            )
            self.stop()
            return

        login = self.client.post(
            "/api/auth/login",
            json={
                "username": self.username,
                "password": self.password,
            },
            name="/api/auth/login",
        )

        if login.status_code != 200:
            self.stop()
            return

        self.token = login.json()["access_token"]

        self.headers = {
            "Authorization": f"Bearer {self.token}"
        }

    @task
    def submit_and_track_job(self):
        if not hasattr(self, "token"):
            self.stop()
            return

        # Submit one job per simulated user.
        response = self.client.post(
            "/api/generate",
            headers={
                **self.headers,
                "Idempotency-Key": f"load-{self.username}",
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
        deadline = time.time() + 180

        # Poll until the worker finishes the job.
        while time.time() < deadline:
            status_response = self.client.get(
                f"/api/jobs/{job_id}",
                headers=self.headers,
                name="/api/jobs/[job_id]",
            )

            if status_response.status_code != 200:
                break

            status = status_response.json()["status"]

            if status == "succeeded":
                break

            if status == "failed":
                break

            gevent.sleep(1)

        self.stop()
