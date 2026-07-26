import pytest
from fastapi.testclient import TestClient
from jfds_task.main import app


client = TestClient(app)


def test_tasks_range_query_endpoint_requires_dates(monkeypatch):
    monkeypatch.setattr("jfds_task.routes.tasks.execute_query", lambda *args, **kwargs: [])
    monkeypatch.setattr("jfds_task.routes.tasks.get_current_user", lambda: {"id": 1})

    response = client.get("/tasks/range?start_date=2026-07-20&end_date=2026-07-26")

    assert response.status_code == 200
    assert response.json()["success"] is True
