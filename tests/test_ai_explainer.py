import json
from types import SimpleNamespace

import pytest
from google.genai import errors

import ai_explainer
from pawpal_system import Scheduler, Task


@pytest.fixture
def daily_plan():
    walk = Task("Morning walk", "Walk the dog", "08:00", 30, "High", "Daily")
    feed = Task("Breakfast", "Feed the dog", "08:15", 10, "Medium", "Daily")
    return Scheduler().generate_daily_plan([walk, feed], "09:00", "17:00")


def test_explain_daily_plan_sends_serialized_plan_and_guardrails(
    daily_plan, monkeypatch
):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    captured = {}

    class FakeModels:
        def generate_content(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(text="  Your walk is high priority.  ")

    class FakeClient:
        def __init__(self, *, api_key):
            captured["api_key"] = api_key
            self.models = FakeModels()

    monkeypatch.setattr(ai_explainer.genai, "Client", FakeClient)

    result = ai_explainer.explain_daily_plan(daily_plan)

    assert result == "Your walk is high priority."
    assert captured["api_key"] == "test-key"
    assert captured["model"] == ai_explainer.MODEL
    plan_data = json.loads(captured["contents"].split("\n", 1)[1])
    assert plan_data["scheduled_tasks"][0] == {
        "title": "Morning walk",
        "description": "Walk the dog",
        "time": "08:00",
        "duration": 30,
        "priority": "High",
        "priority_rank": 3,
    }
    assert "Never change or suggest different task times" in captured[
        "config"
    ].system_instruction
    assert "availability_warnings" in plan_data
    assert "overlap_warnings" in plan_data


def test_explain_daily_plan_reports_missing_api_key(daily_plan, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(ai_explainer.DailyPlanExplanationError, match="GEMINI_API_KEY"):
        ai_explainer.explain_daily_plan(daily_plan)


@pytest.mark.parametrize("api_key", ["", "   "])
def test_explain_daily_plan_reports_empty_api_key(daily_plan, monkeypatch, api_key):
    monkeypatch.setenv("GEMINI_API_KEY", api_key)

    with pytest.raises(ai_explainer.DailyPlanExplanationError, match="empty"):
        ai_explainer.explain_daily_plan(daily_plan)


def test_explain_daily_plan_wraps_gemini_api_errors(daily_plan, monkeypatch):
    api_key = "private-test-key"
    monkeypatch.setenv("GEMINI_API_KEY", api_key)

    class FakeModels:
        def generate_content(self, **kwargs):
            raise errors.APIError(
                503,
                {
                    "error": {
                        "status": "UNAVAILABLE",
                        "message": f"service unavailable for {api_key}",
                    }
                },
            )

    class FakeClient:
        def __init__(self, *, api_key):
            self.models = FakeModels()

    monkeypatch.setattr(ai_explainer.genai, "Client", FakeClient)

    with pytest.raises(
        ai_explainer.DailyPlanExplanationError,
        match=r"\(HTTP 503, UNAVAILABLE\): service unavailable for \[REDACTED\]",
    ) as exc_info:
        ai_explainer.explain_daily_plan(daily_plan)

    assert api_key not in str(exc_info.value)
    assert exc_info.value.__cause__ is None


def test_explain_daily_plan_strips_api_key_whitespace(daily_plan, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "  test-key  ")

    class FakeModels:
        def generate_content(self, **kwargs):
            return SimpleNamespace(text="Plan explanation")

    class FakeClient:
        def __init__(self, *, api_key):
            assert api_key == "test-key"
            self.models = FakeModels()

    monkeypatch.setattr(ai_explainer.genai, "Client", FakeClient)

    assert ai_explainer.explain_daily_plan(daily_plan) == "Plan explanation"

@pytest.mark.parametrize("response_text", [None, "", "   ", 42])
def test_explain_daily_plan_rejects_invalid_gemini_responses(
    daily_plan, monkeypatch, response_text
):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    class FakeModels:
        def generate_content(self, **kwargs):
            return SimpleNamespace(text=response_text)

    class FakeClient:
        def __init__(self, *, api_key):
            self.models = FakeModels()

    monkeypatch.setattr(ai_explainer.genai, "Client", FakeClient)

    with pytest.raises(
        ai_explainer.DailyPlanExplanationError, match="empty or invalid"
    ):
        ai_explainer.explain_daily_plan(daily_plan)


def test_explain_daily_plan_rejects_invalid_plan_shape():
    with pytest.raises(ValueError, match="three daily-plan lists"):
        ai_explainer.explain_daily_plan({})
