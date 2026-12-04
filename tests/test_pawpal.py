import pytest

from pawpal_system import Owner, Pet, Scheduler, Task


@pytest.fixture
def sample_task():
    return Task(
        title="Morning walk",
        description="Walk the dog",
        time="08:00",
        duration=30,
        priority="High",
        frequency="Daily",
    )


def test_task_mark_complete_updates_completion_status(sample_task):
    assert sample_task.completed is False

    sample_task.mark_complete()

    assert sample_task.completed is True


def test_pet_add_task_adds_task_to_list(sample_task):
    pet = Pet(name="Bella", species="Dog")

    pet.add_task(sample_task)

    assert len(pet.tasks) == 1
    assert pet.tasks[0] is sample_task


def test_owner_add_pet_adds_pet_to_owner(sample_task):
    owner = Owner(name="Alex", preferences={"preferred_time": "morning"})
    pet = Pet(name="Bella", species="Dog")

    owner.add_pet(pet)

    assert len(owner.pets) == 1
    assert owner.pets[0] is pet


def test_owner_get_all_tasks_returns_combined_list():
    owner = Owner(name="Alex", preferences={"preferred_time": "morning"})
    dog = Pet(name="Bella", species="Dog")
    cat = Pet(name="Milo", species="Cat")

    walk = Task(
        title="Morning walk",
        description="Walk Bella",
        time="08:00",
        duration=30,
        priority="High",
        frequency="Daily",
    )
    feed = Task(
        title="Feed cat",
        description="Serve breakfast",
        time="07:30",
        duration=10,
        priority="High",
        frequency="Daily",
    )

    dog.add_task(walk)
    cat.add_task(feed)
    owner.add_pet(dog)
    owner.add_pet(cat)

    tasks = owner.get_all_tasks()

    assert tasks == [walk, feed]


def test_daily_task_mark_complete_creates_and_adds_next_occurrence():
    pet = Pet(name="Bella", species="Dog")
    task = Task(
        title="Morning walk",
        description="Walk Bella",
        time="08:00",
        duration=30,
        priority="High",
        frequency="Daily",
    )
    pet.add_task(task)

    next_task = task.mark_complete()

    assert task.completed is True
    assert next_task is not None
    assert next_task.completed is False
    assert next_task in pet.tasks
    assert len([item for item in pet.tasks if item.title == task.title and item.completed is False]) == 1


def test_weekly_task_mark_complete_creates_and_adds_next_occurrence():
    pet = Pet(name="Bella", species="Dog")
    task = Task(
        title="Vet visit",
        description="Check-up",
        time="10:00",
        duration=45,
        priority="Medium",
        frequency="Weekly",
    )
    pet.add_task(task)

    next_task = task.mark_complete()

    assert task.completed is True
    assert next_task is not None
    assert next_task.completed is False
    assert next_task in pet.tasks
    assert next_task.frequency == "Weekly"


def test_one_time_task_mark_complete_does_not_create_next_occurrence():
    pet = Pet(name="Bella", species="Dog")
    task = Task(
        title="Grooming",
        description="Brush coat",
        time="15:00",
        duration=20,
        priority="Low",
        frequency="Once",
    )
    pet.add_task(task)

    next_task = task.mark_complete()

    assert task.completed is True
    assert next_task is None
    assert len(pet.tasks) == 1


def test_original_task_stays_completed_after_recurring_task_creation():
    pet = Pet(name="Milo", species="Cat")
    task = Task(
        title="Feed cat",
        description="Serve breakfast",
        time="07:30",
        duration=10,
        priority="High",
        frequency="Daily",
    )
    pet.add_task(task)

    next_task = task.mark_complete()

    assert task.completed is True
    assert next_task is not None
    assert next_task is not task
    assert any(existing is task and existing.completed is True for existing in pet.tasks)


def test_detect_conflicts_same_pet_returns_warning():
    pet = Pet(name="Bella", species="Dog")
    task_a = Task(
        title="Morning walk",
        description="Walk Bella",
        time="08:00",
        duration=30,
        priority="High",
        frequency="Daily",
    )
    task_b = Task(
        title="Brush fur",
        description="Brush Bella",
        time="08:00",
        duration=20,
        priority="Medium",
        frequency="Daily",
    )
    pet.add_task(task_a)
    pet.add_task(task_b)

    warning = Scheduler().detect_conflicts(pet.tasks)

    assert warning is not None
    assert "Bella" in warning
    assert "08:00" in warning


def test_detect_conflicts_different_pets_returns_warning():
    bella = Pet(name="Bella", species="Dog")
    milo = Pet(name="Milo", species="Cat")
    task_a = Task(
        title="Morning walk",
        description="Walk Bella",
        time="09:00",
        duration=30,
        priority="High",
        frequency="Daily",
    )
    task_b = Task(
        title="Feed cat",
        description="Feed Milo",
        time="09:00",
        duration=10,
        priority="High",
        frequency="Daily",
    )
    bella.add_task(task_a)
    milo.add_task(task_b)

    warning = Scheduler().detect_conflicts([task_a, task_b])

    assert warning is not None
    assert "Bella" in warning and "Milo" in warning
    assert "09:00" in warning


def test_detect_conflicts_no_conflict_returns_none():
    pet = Pet(name="Bella", species="Dog")
    task_a = Task(
        title="Morning walk",
        description="Walk Bella",
        time="08:00",
        duration=30,
        priority="High",
        frequency="Daily",
    )
    task_b = Task(
        title="Feed dinner",
        description="Dinner for Bella",
        time="09:00",
        duration=15,
        priority="Medium",
        frequency="Daily",
    )
    pet.add_task(task_a)
    pet.add_task(task_b)

    warning = Scheduler().detect_conflicts(pet.tasks)

    assert warning is None


def test_sort_tasks_orders_by_time_ascending():
    task_a = Task(
        title="Dinner",
        description="Evening meal",
        time="18:00",
        duration=30,
        priority="Medium",
        frequency="Daily",
    )
    task_b = Task(
        title="Breakfast",
        description="Morning meal",
        time="07:30",
        duration=15,
        priority="High",
        frequency="Daily",
    )
    task_c = Task(
        title="Lunch",
        description="Midday meal",
        time="12:00",
        duration=20,
        priority="Medium",
        frequency="Daily",
    )

    ordered = Scheduler().sort_tasks([task_a, task_b, task_c])

    assert ordered == [task_b, task_c, task_a]


def test_filter_by_status_returns_only_matching_tasks():
    task_done = Task(
        title="Completed task",
        description="Already done",
        time="08:00",
        duration=10,
        priority="Low",
        frequency="Daily",
    )
    task_done.mark_complete()
    task_open = Task(
        title="Open task",
        description="Needs attention",
        time="09:00",
        duration=20,
        priority="High",
        frequency="Daily",
    )

    complete_tasks = Scheduler().filter_by_status([task_done, task_open], True)
    open_tasks = Scheduler().filter_by_status([task_done, task_open], False)

    assert complete_tasks == [task_done]
    assert open_tasks == [task_open]


def test_filter_by_pet_returns_only_that_pet_tasks():
    owner = Owner(name="Alex", preferences={"preferred_time": "morning"})
    dog = Pet(name="Bella", species="Dog")
    cat = Pet(name="Milo", species="Cat")

    dog_task = Task(
        title="Walk Bella",
        description="30-minute walk",
        time="08:00",
        duration=30,
        priority="High",
        frequency="Daily",
    )
    cat_task = Task(
        title="Feed Milo",
        description="Breakfast",
        time="07:30",
        duration=10,
        priority="High",
        frequency="Daily",
    )

    dog.add_task(dog_task)
    cat.add_task(cat_task)
    owner.add_pet(dog)
    owner.add_pet(cat)

    filtered = Scheduler().filter_by_pet(owner, "Bella")

    assert filtered == [dog_task]
    assert all(task.pet.name == "Bella" for task in filtered)


def test_detect_overlaps_identical_start_times():
    first = Task("Walk", "Walk the dog", "08:00", 30, "High", "Daily")
    second = Task("Feed", "Feed the dog", "08:00", 20, "High", "Daily")

    assert Scheduler().detect_overlaps([first, second]) == [(first, second)]


def test_detect_overlaps_partial_overlap():
    first = Task("Walk", "Walk the dog", "08:00", 60, "High", "Daily")
    second = Task("Feed", "Feed the dog", "08:30", 30, "High", "Daily")

    assert Scheduler().detect_overlaps([first, second]) == [(first, second)]


def test_detect_overlaps_contained_task():
    outer = Task("Appointment", "Vet appointment", "08:00", 60, "High", "Once")
    contained = Task("Check", "Quick check", "08:20", 20, "Medium", "Once")

    assert Scheduler().detect_overlaps([outer, contained]) == [(outer, contained)]


def test_detect_overlaps_adjacent_tasks_do_not_overlap():
    first = Task("Walk", "Walk the dog", "08:00", 30, "High", "Daily")
    second = Task("Feed", "Feed the dog", "08:30", 20, "High", "Daily")

    assert Scheduler().detect_overlaps([first, second]) == []


def test_detect_overlaps_returns_no_pairs_when_tasks_do_not_conflict():
    morning = Task("Walk", "Walk the dog", "08:00", 30, "High", "Daily")
    afternoon = Task("Dinner", "Feed the dog", "17:00", 20, "High", "Daily")

    assert Scheduler().detect_overlaps([morning, afternoon]) == []


def test_find_tasks_outside_availability_accepts_tasks_fully_inside_window():
    task = Task("Walk", "Walk the dog", "09:00", 30, "High", "Daily")

    assert Scheduler().find_tasks_outside_availability([task], "09:00", "17:00") == []


def test_find_tasks_outside_availability_finds_task_starting_before_window():
    task = Task("Walk", "Walk the dog", "08:30", 30, "High", "Daily")

    assert Scheduler().find_tasks_outside_availability([task], "09:00", "17:00") == [task]


def test_find_tasks_outside_availability_finds_task_ending_after_window():
    task = Task("Walk", "Walk the dog", "16:45", 30, "High", "Daily")

    assert Scheduler().find_tasks_outside_availability([task], "09:00", "17:00") == [task]


def test_find_tasks_outside_availability_finds_tasks_completely_outside_window():
    before = Task("Breakfast", "Feed the dog", "07:00", 30, "High", "Daily")
    after = Task("Dinner", "Feed the dog", "18:00", 30, "High", "Daily")

    assert Scheduler().find_tasks_outside_availability(
        [before, after], "09:00", "17:00"
    ) == [before, after]


def test_find_tasks_outside_availability_includes_tasks_overlapping_window_boundaries():
    starts_before = Task("Early walk", "Walk the dog", "08:45", 30, "High", "Daily")
    ends_after = Task("Late walk", "Walk the dog", "16:45", 30, "High", "Daily")

    assert Scheduler().find_tasks_outside_availability(
        [starts_before, ends_after], "09:00", "17:00"
    ) == [starts_before, ends_after]


def test_find_tasks_outside_availability_does_not_modify_tasks():
    task = Task("Late walk", "Walk the dog", "16:45", 30, "High", "Daily")
    original_values = (task.time, task.duration)

    Scheduler().find_tasks_outside_availability([task], "09:00", "17:00")

    assert (task.time, task.duration) == original_values


def test_generate_daily_plan_includes_priority_ranks_without_reordering_by_priority():
    low = Task("Evening walk", "Walk the dog", "15:00", 30, "Low", "Daily")
    high = Task("Morning walk", "Walk the dog", "09:00", 30, "High", "Daily")
    medium = Task("Midday walk", "Walk the dog", "12:00", 30, "Medium", "Daily")

    plan = Scheduler().generate_daily_plan([low, high, medium], "08:00", "17:00")

    assert [entry["task"] for entry in plan["scheduled_tasks"]] == [high, medium, low]
    assert [entry["priority_rank"] for entry in plan["scheduled_tasks"]] == [3, 2, 1]


def test_generate_daily_plan_keeps_tasks_in_chronological_order():
    late = Task("Dinner", "Feed the dog", "16:00", 20, "Medium", "Daily")
    early = Task("Breakfast", "Feed the dog", "08:00", 20, "Low", "Daily")

    plan = Scheduler().generate_daily_plan([late, early], "07:00", "17:00")

    assert [entry["time"] for entry in plan["scheduled_tasks"]] == ["08:00", "16:00"]


def test_generate_daily_plan_reports_availability_warnings():
    outside = Task("Early walk", "Walk the dog", "08:30", 30, "High", "Daily")

    plan = Scheduler().generate_daily_plan([outside], "09:00", "17:00")

    assert plan["availability_warnings"] == [
        {
            "task": outside,
            "message": (
                "Task 'Early walk' at 08:30 for 30 minutes falls outside "
                "the availability window 09:00-17:00."
            ),
        }
    ]


def test_generate_daily_plan_reports_overlap_warnings():
    walk = Task("Walk", "Walk the dog", "09:00", 45, "High", "Daily")
    feed = Task("Feed", "Feed the dog", "09:30", 20, "Medium", "Daily")

    plan = Scheduler().generate_daily_plan([walk, feed], "08:00", "17:00")

    assert plan["overlap_warnings"] == [
        {
            "tasks": (walk, feed),
            "message": "Tasks 'Walk' at 09:00 and 'Feed' at 09:30 overlap.",
        }
    ]


def test_generate_daily_plan_preserves_original_task_times():
    early = Task("Early walk", "Walk the dog", "08:30", 30, "High", "Daily")
    late = Task("Late walk", "Walk the dog", "16:45", 30, "Low", "Daily")
    original_times = [early.time, late.time]

    Scheduler().generate_daily_plan([early, late], "09:00", "17:00")

    assert [early.time, late.time] == original_times
