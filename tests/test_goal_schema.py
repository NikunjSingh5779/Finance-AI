from datetime import datetime, timezone

from app.schemas.goal import GoalOut


def _goal(created):
    return GoalOut(
        id=1,
        name="Emergency fund",
        target_amount=10000,
        current_amount=2500,
        target_date=None,
        category="Savings",
        progress_percent=25,
        remaining_amount=7500,
        monthly_required=None,
        months_remaining=None,
        status="active",
        created=created,
    )


def test_goal_out_normalizes_postgres_datetime():
    timestamp = datetime(2026, 11, 29, 14, 36, tzinfo=timezone.utc)

    goal = _goal(timestamp)

    assert goal.created == "2026-11-29T14:36:00+00:00"
    assert goal.model_dump(mode="json")["created"] == (
        "2026-11-29T14:36:00+00:00"
    )


def test_goal_out_preserves_sqlite_timestamp_string():
    timestamp = "2026-11-29 14:36:00"

    goal = _goal(timestamp)

    assert goal.created == timestamp
