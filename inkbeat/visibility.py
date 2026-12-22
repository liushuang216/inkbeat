"""Shared frame intervals and visibility reports in the caller’s timebase."""


def intervals(values):
    ranges = []
    for value in values:
        try:
            first, last = map(int, value.split(":"))
        except ValueError:
            raise ValueError(f"Expected FIRST:LAST, got {value!r}") from None
        if first > last:
            raise ValueError(f"Reversed frame range {value!r}")
        ranges.append((first, last))
    return ranges


def record(events, frame, issue, *, allowed=False, blocker=None):
    """Coalesce adjacent samples. Report inclusive bounds in the caller's timebase."""
    info = dict(issue=issue, allowed=allowed)
    if blocker is not None:
        info["blocker"] = blocker
    if (
        events
        and events[-1]["end"] == frame - 1
        and all(events[-1].get(k) == v for k, v in info.items())
    ):
        events[-1]["end"] = frame
    else:
        events.append(dict(start=frame, end=frame, **info))
