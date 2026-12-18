"""The demo clock.

By default ReadyChair pretends it is 7:45 AM today (morning huddle time), so the demo
looks the same whenever it is opened. Set READYCHAIR_REAL_CLOCK=1 to use the real time.
"""
import os
from datetime import date, datetime, time


def today() -> date:
    return date.today()


def now() -> datetime:
    if os.environ.get("READYCHAIR_REAL_CLOCK") == "1":
        return datetime.now().replace(second=0, microsecond=0)
    return datetime.combine(today(), time(7, 45))
