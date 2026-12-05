import datetime

import streamlit as st

from ai_explainer import DailyPlanExplanationError, explain_daily_plan
from pawpal_system import Owner, Pet, Scheduler, Task

st.set_page_config(page_title="PawPal+", page_icon="🐾", layout="centered")

st.title("🐾 PawPal+")

st.markdown(
    """
Welcome to the PawPal+ starter app.

This file is intentionally thin. It gives you a working Streamlit app so you can start quickly,
but **it does not implement the project logic**. Your job is to design the system and build it.

Use this app as your interactive demo once your backend classes/functions exist.
"""
)

with st.expander("Scenario", expanded=True):
    st.markdown(
        """
**PawPal+** is a pet care planning assistant. It helps a pet owner plan care tasks
for their pet(s) based on constraints like time, priority, and preferences.

You will design and implement the scheduling logic and connect it to this Streamlit UI.
"""
    )

with st.expander("What you need to build", expanded=True):
    st.markdown(
        """
At minimum, your system should:
- Represent pet care tasks (what needs to happen, how long it takes, priority)
- Represent the pet and the owner (basic info and preferences)
- Build a plan/schedule for a day that chooses and orders tasks based on constraints
- Explain the plan (why each task was chosen and when it happens)
"""
    )

if "owner" not in st.session_state:
    st.session_state.owner = Owner("Jordan", {"preferred_time": "morning"})

st.divider()

st.subheader("Quick Demo Inputs (UI only)")
owner_name = st.text_input("Owner name", value="Jordan")
pet_name = st.text_input("Pet name", value="Mochi")
species = st.selectbox("Species", ["dog", "cat", "other"])

if owner_name != st.session_state.owner.name:
    st.session_state.owner.name = owner_name

if "pet" not in st.session_state or st.session_state.pet.name != pet_name or st.session_state.pet.species != species:
    st.session_state.pop("generated_schedule", None)
    st.session_state.pet = Pet(pet_name, species)
    st.session_state.owner.pets = [st.session_state.pet]

st.markdown("### Tasks")
st.caption("Add a few tasks. In your final version, these should feed into your scheduler.")

col1, col2, col3, col4 = st.columns(4)
with col1:
    task_title = st.text_input("Task title", value="Morning walk")
with col2:
    duration = st.number_input("Duration (minutes)", min_value=1, max_value=240, value=20)
with col3:
    priority = st.selectbox("Priority", ["low", "medium", "high"], index=2)
with col4:
    task_time = st.time_input("Task time", value=datetime.time(9, 0))

if st.button("Add task"):
    task_time_value = task_time.strftime("%H:%M")
    new_task = Task(
        title=task_title,
        description=f"{task_title} for {st.session_state.pet.name}",
        time=task_time_value,
        duration=int(duration),
        priority=priority,
        frequency="Daily",
    )
    st.session_state.pet.add_task(new_task)
    st.session_state.pop("generated_schedule", None)

if st.session_state.pet.tasks:
    st.write("Current tasks:")
    st.table(
        [
            {
                "title": task.title,
                "description": task.description,
                "time": task.time,
                "duration": task.duration,
                "priority": task.priority,
                "frequency": task.frequency,
                "completed": task.completed,
            }
            for task in st.session_state.pet.tasks
        ]
    )
else:
    st.info("No tasks yet. Add one above.")

st.divider()

st.subheader("Build Schedule")
st.caption("Set your availability window, then generate a schedule without moving tasks.")

availability_col1, availability_col2 = st.columns(2)
with availability_col1:
    available_start = st.time_input(
        "Available from", value=datetime.time(9, 0), key="available_start"
    )
with availability_col2:
    available_end = st.time_input(
        "Available until", value=datetime.time(17, 0), key="available_end"
    )

if st.button("Generate schedule", key="generate_schedule"):
    st.session_state.pop("generated_schedule", None)
    if available_end <= available_start:
        st.error("Your availability end time must be later than the start time.")
    else:
        scheduler = Scheduler()
        all_tasks = st.session_state.owner.get_all_tasks()
        plan = scheduler.generate_daily_plan(
            all_tasks,
            available_start.strftime("%H:%M"),
            available_end.strftime("%H:%M"),
        )
        st.session_state.generated_schedule = {
            "plan": plan,
            "incomplete_tasks": scheduler.filter_by_status(all_tasks, False),
            "conflict_warning": scheduler.detect_conflicts(all_tasks),
        }

generated_schedule = st.session_state.get("generated_schedule")
if generated_schedule is not None:
    plan = generated_schedule["plan"]
    scheduled_tasks = [entry["task"] for entry in plan["scheduled_tasks"]]
    incomplete_tasks = generated_schedule["incomplete_tasks"]
    conflict_warning = generated_schedule["conflict_warning"]

    if scheduled_tasks:
        st.success("Generated schedule:")
        st.table(
            [
                {
                    "time": task.time,
                    "title": task.title,
                    "pet": task.pet.name if hasattr(task, "pet") and task.pet is not None else "Unknown",
                    "priority": task.priority,
                    "duration": task.duration,
                    "completed": task.completed,
                }
                for task in scheduled_tasks
            ]
        )
    else:
        st.info("No tasks available for the schedule yet.")

    if incomplete_tasks:
        st.subheader("Incomplete tasks")
        st.table(
            [
                {
                    "time": task.time,
                    "title": task.title,
                    "pet": task.pet.name if hasattr(task, "pet") and task.pet is not None else "Unknown",
                    "priority": task.priority,
                    "duration": task.duration,
                }
                for task in incomplete_tasks
            ]
        )

    if conflict_warning:
        st.warning(conflict_warning)
    else:
        st.success("No scheduling conflicts detected.")

    st.subheader("AI Explanation")
    st.caption(
        "Gemini explains this plan without changing tasks, priorities, times, or scheduling decisions."
    )
    if st.button("Explain My Daily Plan with AI", key="explain_daily_plan"):
        try:
            generated_schedule["explanation"] = explain_daily_plan(plan)
            generated_schedule.pop("explanation_error", None)
        except DailyPlanExplanationError as exc:
            generated_schedule.pop("explanation", None)
            generated_schedule["explanation_error"] = str(exc)

    if "explanation_error" in generated_schedule:
        st.error(
            "We couldn't generate an AI explanation. "
            f"{generated_schedule['explanation_error']}"
        )
    elif "explanation" in generated_schedule:
        st.info(generated_schedule["explanation"])
