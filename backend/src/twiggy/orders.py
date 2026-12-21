from datetime import UTC, datetime, timedelta

STATUSES = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
STEP_SECONDS = 30


def utc_now() -> datetime:
    return datetime.now(UTC)


def step_delta(steps: int) -> timedelta:
    return timedelta(seconds=STEP_SECONDS * steps)


def status_at(created_at: datetime, now: datetime | None = None) -> str:
    current = now if now is not None else utc_now()
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=UTC)
    elapsed = max(0, int((current - created_at).total_seconds()))
    index = min(len(STATUSES) - 1, elapsed // STEP_SECONDS)
    return STATUSES[index]
