"""Tests for how the homepage weather cache read reports failure.

Both a Redis fault and a cached payload that no longer matches WeatherOut leave
the homepage without weather, so the two are only distinguishable in the log.
"""
import logging
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.routers import journey


def _client(get_result):
    client = MagicMock()
    client.set = AsyncMock()
    client.get = AsyncMock(**get_result)
    return client


@pytest.mark.asyncio
async def test_valid_payload_is_returned(caplog):
    payload = (
        '{"current": {"temp": 72, "label": "Cloudy"}, "forecast": [], '
        '"unit": "fahrenheit"}'
    )
    with (
        patch.object(journey, "_redis", return_value=_client({"return_value": payload})),
        caplog.at_level(logging.WARNING),
    ):
        out = await journey._cached_weather_and_publish_coords(None)
    assert out is not None
    assert out.current.temp == 72
    assert caplog.text == ""


@pytest.mark.asyncio
async def test_drifted_payload_is_reported_as_a_schema_mismatch(caplog):
    # Valid JSON, but not a WeatherOut: the shape refresh_weather would write
    # after a field rename.
    with (
        patch.object(
            journey, "_redis", return_value=_client({"return_value": '{"temperature": 72}'})
        ),
        caplog.at_level(logging.WARNING),
    ):
        out = await journey._cached_weather_and_publish_coords(None)
    assert out is None
    assert "does not match WeatherOut" in caplog.text
    assert "Weather cache read failed" not in caplog.text


@pytest.mark.asyncio
async def test_redis_fault_is_reported_as_a_cache_read_failure(caplog):
    with (
        patch.object(
            journey,
            "_redis",
            return_value=_client({"side_effect": ConnectionError("redis is down")}),
        ),
        caplog.at_level(logging.WARNING),
    ):
        out = await journey._cached_weather_and_publish_coords(None)
    assert out is None
    assert "Weather cache read failed" in caplog.text
    assert "does not match WeatherOut" not in caplog.text
