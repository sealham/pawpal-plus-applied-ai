from pathlib import Path

from streamlit.testing.v1 import AppTest

import ai_explainer
from pawpal_system import Task


APP_PATH = Path(__file__).parents[1] / "app.py"


def test_app_requests_explanation_only_after_click_and_displays_it(monkeypatch):
    received_plans = []

    def fake_explain_daily_plan(plan):
        received_plans.append(plan)
        return "The walk is high priority."

    monkeypatch.setattr(ai_explainer, "explain_daily_plan", fake_explain_daily_plan)

    app = AppTest.from_file(str(APP_PATH)).run()
    assert received_plans == []
    assert not any(
        button.key == "explain_daily_plan" for button in app.button
    )

    app.session_state.pet.add_task(
        Task("Morning walk", "Walk the dog", "09:00", 20, "high", "Daily")
    )
    app.button(key="generate_schedule").click().run()
    assert received_plans == []

    app.button(key="explain_daily_plan").click().run()

    assert len(received_plans) == 1
    entry = received_plans[0]["scheduled_tasks"][0]
    assert entry["task"].title == "Morning walk"
    assert entry["time"] == "09:00"
    assert entry["priority"] == "high"
    assert app.info[-1].value == "The walk is high priority."

    app.run()
    assert len(received_plans) == 1


def test_app_displays_daily_plan_explanation_errors(monkeypatch):
    def fail_explanation(plan):
        raise ai_explainer.DailyPlanExplanationError("Gemini is unavailable.")

    monkeypatch.setattr(ai_explainer, "explain_daily_plan", fail_explanation)

    app = AppTest.from_file(str(APP_PATH)).run()
    app.button(key="generate_schedule").click().run()
    app.button(key="explain_daily_plan").click().run()

    assert "We couldn't generate an AI explanation." in app.error[-1].value
    assert "Gemini is unavailable." in app.error[-1].value
