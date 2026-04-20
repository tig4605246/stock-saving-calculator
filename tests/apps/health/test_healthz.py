"""Tests for the /healthz endpoint."""

from unittest.mock import patch

import pytest


@pytest.mark.django_db
def test_healthz_returns_200_when_db_up(client):  # type: ignore[no-untyped-def]
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok"}


def test_healthz_returns_503_when_db_down(client):  # type: ignore[no-untyped-def]
    with patch("apps.health.views.connection") as mock_conn:
        mock_conn.cursor.side_effect = Exception("db down")
        response = client.get("/healthz")
    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "db": "down"}
