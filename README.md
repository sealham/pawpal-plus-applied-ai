# PawPal+ Daily Pet-Care Planner

## Original project: PawPal+ (Module 2 Project)

The original Module 2 project asked me to design a pet-care task planner for busy owners: capture basic owner and pet information, organize care tasks around details such as time and priority, and show a useful daily plan. Its purpose was to help owners stay consistent with walks, feeding, grooming, and similar routines, with an explanation of the plan when possible.

## Project summary

PawPal+ is a Python and Streamlit prototype for entering tasks for the current pet, selecting an availability window, and generating a chronological daily plan. The scheduler records priority ranks and reports availability and overlap warnings, but does not choose, move, or reprioritize tasks. An optional Gemini feature explains the structured plan when the owner clicks its button; it does not write changes back to the schedule.

The UI currently supports one active pet at a time and keeps data in the Streamlit session. It does not provide task editing, deletion, or database persistence.

## Architecture overview

The owner enters pet-care tasks and an availability window in the Streamlit application. Python scheduling code produces the plan; only after an explicit click does the app send that plan to Gemini for an explanation. The app displays a successful explanation or handles a `DailyPlanExplanationError`. The owner reviews the explanation alongside the original schedule.

See the [Mermaid architecture source](./diagrams/architecture.mmd). The [existing UML diagrams](./diagrams/uml_final.mmd) describe the core classes.

## Setup and run

Use Python 3.10 or later.

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
```

Gemini explanations require a Google AI Studio API key. Set it in the environment; do not put a real key in source code or commit it:

```bash
export GEMINI_API_KEY="your-api-key"  # macOS/Linux
# PowerShell:
$env:GEMINI_API_KEY = "your-api-key"
```

The scheduling UI works without a key. An explanation request without a configured key displays an error.

```bash
python -m streamlit run app.py
```

To run the command-line demo and tests:

```bash
python main.py
python -m pytest -q
```

## Sample interactions

These are representative, deterministic scheduler outputs. The AI example is explicitly marked as a mocked test result, not a live Gemini response.

1. **A task inside the availability window.** Enter a 09:00, 20-minute, High-priority morning walk and choose 09:00–17:00. The UI shows the task at 09:00. The structured result from `Scheduler.generate_daily_plan()` records `priority_rank: 3` and has no availability or overlap warnings.

2. **A task outside the availability window.** Enter evening grooming at 18:00 for 20 minutes and choose 09:00–17:00. The scheduler keeps the task at 18:00 and returns: `Task 'Evening grooming' at 18:00 for 20 minutes falls outside the availability window 09:00-17:00.` The current UI does not show availability warnings as a separate alert; the warning is part of the structured plan passed to Gemini if the owner requests an explanation.

3. **An on-demand AI explanation.** Generate a plan, then click **Explain My Daily Plan with AI**. In the mocked `AppTest`, the display output is `The walk is high priority.` This is the fake response configured by the test. The test verifies that the app passes a scheduler-produced plan to the explainer only after the click; it is not evidence of a live plan explanation.

## Design decisions and tradeoffs

- `Scheduler.generate_daily_plan()` sorts by scheduled time and attaches a rank (Low = 1, Medium = 2, High = 3). Priority is reported, not used to reorder tasks or decide which tasks to omit.
- The scheduler preserves the times supplied by the owner. It returns availability and interval-overlap warnings rather than resolving them.
- The UI’s existing `detect_conflicts()` warning checks tasks that have the exact same start time. The structured daily plan separately detects duration overlaps, including tasks with different start times.
- Gemini receives a serialized plan only on button click. Its output is displayed as explanatory text and is never applied to tasks or scheduling state. This keeps scheduling deterministic, but generated text can still be inaccurate and should be reviewed.
- The UI currently focuses on one active pet and does not persist data outside the session. Owner preferences are stored but are not used by the scheduler.

## Testing and reliability

Verified with `python -m pytest -q`: **43 passed**. The suite covers task/owner behavior, sorting, priority ranks, availability and overlap warnings, recurring tasks, API error formatting and key redaction, and the Streamlit explanation interaction.

The Gemini integration and UI tests use mocks. They verify the request shape, API-error handling, and that the explanation function is invoked only on the explicit button click; they do not prove that every live Gemini request will succeed. Separately, a one-off live smoke request during development sent only `Reply with OK only.` to `gemini-3.5-flash-lite` and returned nonempty text. That check did not send a daily plan or test a complete live UI explanation.

## Reproducible execution evidence

`python main.py` builds an owner with Bella and Milo and prints actual sorting, filtering, conflict, and recurring-task results. The captured output included:

```text
Sorted tasks by time:
07:30 - Feed cat (Milo)
08:00 - Morning walk (Bella)
09:00 - Play fetch (Bella)
09:00 - Vet appointment (Bella)
18:00 - Brush fur (Bella)

Conflict check:
Warning: Scheduling conflict at 09:00: Bella have tasks scheduled at the same time (Play fetch, Vet appointment).

Marking a daily task complete:
Original completed: True
Next occurrence added: Morning walk at 08:00 for Bella
Pet task count: 5
```

The availability and overlap examples above were run with `Scheduler.generate_daily_plan()` using the stated task times and a 09:00–17:00 window. For the overlap case, a 09:00 30-minute walk and 09:15 10-minute breakfast task produced `Tasks 'Morning walk' at 09:00 and 'Breakfast' at 09:15 overlap.` The separate same-start conflict check returned `None`, since those start times differ.

The latest full test command and result were:

```text
$ python -m pytest -q
...........................................                              [100%]
43 passed in 1.94s
```

That result includes mocked Gemini tests. The one-off live smoke check is not part of pytest and must be repeated with a valid `GEMINI_API_KEY` and network access to confirm current API availability.

## Brief reflection

The project helped me separate the scheduler’s decisions from the AI’s wording. The scheduler and its tests are the source of truth for task times and warnings; Gemini is useful as an optional explanation, but the owner still needs to check it. A useful next improvement would be surfacing all structured plan warnings directly in the UI and adding task editing.

## Backend behavior reference

| Feature | Method | Current behavior |
|---|---|---|
| Daily plan | `Scheduler.generate_daily_plan()` | Returns chronological tasks with priority ranks, availability warnings, and interval-overlap warnings; does not move tasks. |
| Task sorting | `Scheduler.sort_tasks()` | Orders tasks by `HH:MM`. |
| Task filtering | `Scheduler.filter_by_status()`, `Scheduler.filter_by_pet()` | Filters by completion state or pet name. |
| Duration limit | `Scheduler.filter_tasks()` | Selects tasks in input order while their combined duration fits the supplied limit. |
| Availability | `Scheduler.find_tasks_outside_availability()` | Flags tasks not fully inside a supplied time window. |
| Same-start conflicts | `Scheduler.detect_conflicts()` | Warns when tasks share an exact start time. |
| Interval overlaps | `Scheduler.detect_overlaps()` | Returns pairs of tasks whose time ranges overlap. |
| Recurrence | `Task.mark_complete()` | Creates the next daily or weekly occurrence when applicable. |
