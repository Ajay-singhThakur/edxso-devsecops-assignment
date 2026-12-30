
import os
import time
import uuid

import requests


BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8081")


def register_user(username):
    response = requests.post(
        f"{BASE_URL}/api/auth/register",
        json={
            "username": username,
            "password": "TestPass123!",
        },
        timeout=10,
    )
    assert response.status_code == 200, response.text


def login_user(username):
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={
            "username": username,
            "password": "TestPass123!",
        },
        timeout=10,
    )

    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def get_credits(token):
    response = requests.get(
        f"{BASE_URL}/api/credits",
        headers={"Authorization": f"Bearer {token}"},
        timeout=10,
    )

    assert response.status_code == 200, response.text
    return response.json()


def submit_job(token, prompt, idempotency_key):
    response = requests.post(
        f"{BASE_URL}/api/generate",
        headers={
            "Authorization": f"Bearer {token}",
            "Idempotency-Key": idempotency_key,
        },
        json={"prompt": prompt},
        timeout=10,
    )

    assert response.status_code == 200, response.text
    return response.json()["job_id"]


def wait_for_job(token, job_id, expected_status, timeout=180):
    headers = {"Authorization": f"Bearer {token}"}
    deadline = time.time() + timeout

    while time.time() < deadline:
        response = requests.get(
            f"{BASE_URL}/api/jobs/{job_id}",
            headers=headers,
            timeout=10,
        )

        assert response.status_code == 200, response.text

        job = response.json()

        if job["status"] in ("succeeded", "failed"):
            assert job["status"] == expected_status, job
            return job

        time.sleep(1)

    raise AssertionError(f"Job {job_id} did not finish in time")


def test_complete_application_workflow():
    unique_id = uuid.uuid4().hex[:10]

    username_a = f"test_a_{unique_id}"
    username_b = f"test_b_{unique_id}"

    # 1. Register two independent users.
    register_user(username_a)
    register_user(username_b)

    # 2. Authenticate both users.
    token_a = login_user(username_a)
    token_b = login_user(username_b)

    # 3. Confirm unauthenticated requests are rejected.
    response = requests.get(
        f"{BASE_URL}/api/credits",
        timeout=10,
    )
    assert response.status_code == 401

    # 4. Verify starting credits.
    credits = get_credits(token_a)
    assert credits["available"] == 100
    assert credits["reserved"] == 0

    # 5. Submit a successful job.
    key = f"success-{unique_id}"

    job_id = submit_job(
        token_a,
        "Create a video about cloud computing",
        key,
    )

    # 6. Repeat the same request with the same idempotency key.
    repeated_job_id = submit_job(
        token_a,
        "Create a video about cloud computing",
        key,
    )

    assert repeated_job_id == job_id

    # 7. Verify successful background processing.
    wait_for_job(token_a, job_id, "succeeded")

    credits = get_credits(token_a)
    assert credits["available"] == 99
    assert credits["reserved"] == 0

    # 8. Submit a job that deliberately fails.
    failed_job_id = submit_job(
        token_a,
        "[fail] simulate a generation failure",
        f"failure-{unique_id}",
    )

    wait_for_job(token_a, failed_job_id, "failed")

    # 9. Confirm the failed job's credit was refunded.
    credits = get_credits(token_a)
    assert credits["available"] == 99
    assert credits["reserved"] == 0

    # 10. Confirm another user cannot access this user's job.
    response = requests.get(
        f"{BASE_URL}/api/jobs/{job_id}",
        headers={"Authorization": f"Bearer {token_b}"},
        timeout=10,
    )

    assert response.status_code == 404

    print("PASS: registration and login")
    print("PASS: authentication protection")
    print("PASS: successful background job")
    print("PASS: idempotency prevents duplicate charging")
    print("PASS: failed job credit refund")
    print("PASS: cross-user job access protection")
