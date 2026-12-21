"""Tests for trace parsing, ordering, exclusions, and error extraction."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock

from homeassistant.exceptions import HomeAssistantError

from custom_components.ha_monitoring.helpers import trace as trace_helper


def test_parse_trace_datetime_accepts_datetime_and_iso_string():
    value = datetime(2026, 12, 20, tzinfo=UTC)
    assert trace_helper._parse_trace_datetime(value) == value
    assert trace_helper._parse_trace_datetime(value.isoformat()) == value
    assert trace_helper._parse_trace_datetime(None) is None
    assert trace_helper._parse_trace_datetime("invalid") is None


def test_trace_timestamp_prefers_finish_then_start():
    assert trace_helper._get_trace_timestamp({}) is None
    assert trace_helper._get_trace_timestamp({"timestamp": {}}) is None
    start = "2026-12-20T09:00:00+00:00"
    finish = "2026-12-20T10:00:00+00:00"
    trace_with_start = {"timestamp": {"start": start}}
    assert trace_helper._get_trace_timestamp(trace_with_start).isoformat() == start
    trace_with_both = {"timestamp": {"start": start, "finish": finish}}
    assert trace_helper._get_trace_timestamp(trace_with_both).isoformat() == finish


def test_latest_trace_comparison_handles_missing_and_equal_timestamps():
    older = {"timestamp": {"finish": "2026-12-19T10:00:00+00:00"}}
    newer = {"timestamp": {"finish": "2026-12-20T10:00:00+00:00"}}
    missing = {}
    assert trace_helper._is_latest_trace(newer, older) is True
    assert trace_helper._is_latest_trace(older, newer) is False
    assert trace_helper._is_latest_trace(missing, older) is False
    assert trace_helper._is_latest_trace(newer, missing) is True


def test_trace_exclusions_normalize_whitespace_and_empty_values():
    assert trace_helper._normalize_exclusions(None) == set()
    assert trace_helper._normalize_exclusions([" one ", "", "two"]) == {"one", "two"}


def test_trace_entity_id_uses_first_real_trigger_entity():
    fallback = "automation.fallback"
    assert trace_helper._get_trace_entity_id({}, fallback) == fallback
    trigger = {"changed_variables": {"this": {"entity_id": "automation.real"}}}
    trace = {"trace": {"trigger": [trigger]}}
    assert trace_helper._get_trace_entity_id(trace, fallback) == "automation.real"
    empty_trigger = {"changed_variables": {"this": {"entity_id": ""}}}
    fallback_trace = {"trace": {"trigger": [empty_trigger]}}
    assert trace_helper._get_trace_entity_id(fallback_trace, fallback) == fallback


def test_trace_alias_uses_non_empty_config_alias():
    fallback = "automation.fallback"
    assert trace_helper._get_trace_alias({}, fallback) == fallback
    named_trace = {"config": {"alias": "  Kitchen lights  "}}
    assert trace_helper._get_trace_alias(named_trace, fallback) == "Kitchen lights"
    empty_alias_trace = {"config": {"alias": "  "}}
    assert trace_helper._get_trace_alias(empty_alias_trace, fallback) == fallback


def test_element_errors_combine_regular_and_template_errors():
    assert trace_helper._format_template_errors([" first ", "", "second"]) == "first | second"
    assert trace_helper._get_element_error({}) is None
    assert trace_helper._get_element_error({"error": "  "}) is None
    assert trace_helper._get_element_error({"template_errors": ["", "  "]}) is None
    combined_error = {
        "error": "failure",
        "template_errors": ["template one", "template two"],
    }
    assert trace_helper._get_element_error(combined_error) == (
        "failure | template one | template two"
    )


def test_latest_trace_error_chooses_most_recent_step_or_global_error():
    trace = {
        "error": "global failure",
        "timestamp": {"finish": "2026-12-20T12:00:00+00:00"},
        "trace": {
            "action/0": [
                {"timestamp": "2026-12-20T11:00:00+00:00", "error": "early"},
                {"timestamp": "2026-12-20T13:00:00+00:00", "template_errors": ["late template"]},
            ]
        },
    }
    error, timestamp = trace_helper._get_latest_trace_error(trace)
    assert error == "late template"
    assert timestamp.isoformat() == "2026-12-20T13:00:00+00:00"
    assert trace_helper._get_latest_trace_error({}) is None


async def test_error_trace_details_uses_trigger_entity_and_alias(hass, monkeypatch):
    trigger = {"changed_variables": {"this": {"entity_id": "automation.real"}}}
    action = {"timestamp": "2026-12-20T13:00:00+00:00", "error": "failure"}
    extended = {
        "config": {"alias": "Kitchen"},
        "trace": {"trigger": [trigger], "action": [action]},
    }
    monkeypatch.setattr(trace_helper, "async_get_trace", AsyncMock(return_value=extended))
    monkeypatch.setattr(trace_helper, "format_date_local", lambda value: "2026-12-20")
    result = await trace_helper._get_error_trace_details(
        hass,
        {"domain": "automation", "item_id": "fallback", "run_id": "run"},
    )
    assert result == (
        "Kitchen",
        "automation.real",
        "failure",
        datetime(2026, 12, 20, 13, tzinfo=UTC),
    )


async def test_error_trace_details_handles_missing_and_unavailable(hass, monkeypatch):
    assert await trace_helper._get_error_trace_details(hass, {"domain": "automation"}) is None
    for error in (KeyError("missing"), HomeAssistantError("unavailable")):
        monkeypatch.setattr(trace_helper, "async_get_trace", AsyncMock(side_effect=error))
        trace_reference = {"domain": "automation", "item_id": "test", "run_id": "run"}
        result = await trace_helper._get_error_trace_details(hass, trace_reference)
        assert result is None


async def test_get_trace_errors_rejects_unsupported_domain_and_empty_result(hass, monkeypatch):
    assert await trace_helper.get_trace_errors(hass, "sensor") == []
    monkeypatch.setattr(trace_helper, "async_list_traces", AsyncMock(return_value=[]))
    assert await trace_helper.get_trace_errors(hass, "automation") == []


async def test_get_trace_errors_uses_latest_trace_and_exclusions(hass, monkeypatch):
    traces = [
        {
            "domain": "automation",
            "item_id": "one",
            "run_id": "old",
            "timestamp": {"finish": "2026-12-19T10:00:00+00:00"},
        },
        {
            "domain": "automation",
            "item_id": "one",
            "run_id": "new",
            "timestamp": {"finish": "2026-12-20T10:00:00+00:00"},
        },
        {
            "domain": "automation",
            "item_id": "two",
            "run_id": "ignored",
            "not_triggered": True,
        },
        {
            "domain": "automation",
            "item_id": "three",
            "run_id": "excluded",
            "timestamp": {"finish": "2026-12-20T10:00:00+00:00"},
        },
    ]
    monkeypatch.setattr(trace_helper, "async_list_traces", AsyncMock(return_value=traces))
    async_get_trace = AsyncMock(
        return_value={
            "error": "new failure",
            "timestamp": {"finish": "2026-12-20T10:00:00+00:00"},
            "config": {"alias": "One"},
        }
    )
    monkeypatch.setattr(trace_helper, "async_get_trace", async_get_trace)
    monkeypatch.setattr(trace_helper, "format_date_local", lambda value: "2026-12-20")
    result = await trace_helper.get_trace_errors(hass, "automation", excluded=["automation.three"])
    assert len(result) == 1
    assert result[0]["entity_id"] == "automation.one"
    assert result[0]["error"] == "new failure"
    assert async_get_trace.await_count == 1
    assert async_get_trace.await_args.args[1:] == ("automation.one", "new")
