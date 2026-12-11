from datetime import date, timedelta

import pandas as pd

from .models import Driver

AREAS = ["Downtown", "Airport", "University District", "Riverfront", "Midtown", "Northside"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
HISTORY_COLUMNS = ["Date", "Day", "Area", "Hour", "Hours", "Earnings", "Per hour"]
DRIVERS = [
    Driver(driver_id=f"D{i:03}", name=name, home_area=area, joined="2025-03-12")
    for i, (name, area) in enumerate(
        [
            ("Sam Patel", "Airport"), ("Jordan Lee", "University District"),
            ("Alex Morgan", "Downtown"), ("Taylor Kim", "Riverfront"),
            ("Casey Rivera", "Downtown"), ("Riley Chen", "Airport"),
            ("Avery Singh", "University District"), ("Jamie Chen", "Riverfront"),
            ("Morgan Davis", "Downtown"), ("Drew Thompson", "Airport"),
        ], start=1
    )
]


def driver_by_id(driver_id: str) -> Driver:
    try:
        return next(d for d in DRIVERS if d.driver_id == driver_id)
    except StopIteration as exc:
        raise ValueError(f"Unknown demo driver: {driver_id}") from exc


def earnings_history(driver_id: str) -> pd.DataFrame:
    """Reproducible synthetic shift history for the selected demo driver."""
    driver_by_id(driver_id)  # Fail closed for unknown IDs.
    if driver_id == "D008":
        return pd.DataFrame(columns=HISTORY_COLUMNS)
    if driver_id == "D003":
        end = date.today() - timedelta(days=(date.today().weekday() + 1) % 7)
        shifts = [
            (0, "Airport", 6.0, 162.0, 18),
            (2, "Midtown", 7.0, 210.0, 19),
            (4, "Midtown", 5.0, 126.0, 17),
            (6, "Northside", 6.0, 150.0, 11),
        ]
        rows = []
        for days_ago, area, hours, earnings, hour in shifts:
            shift_date = end - timedelta(days=days_ago)
            rows.append({
                "Date": shift_date, "Day": shift_date.strftime("%A"), "Area": area,
                "Hour": hour, "Hours": hours, "Earnings": earnings, "Per hour": round(earnings / hours, 2),
            })
        return pd.DataFrame(rows)
    seed = int(driver_id[1:])
    rows = []
    base = date.today() - timedelta(days=28)
    for i in range(28):
        day = base + timedelta(days=i)
        if day.weekday() == 0:
            continue
        # Profile characteristics are keyed to weekday and driver, so the same
        # demo profile stays consistent as the rolling date range advances.
        weekday = day.weekday()
        hours = 3.5 + ((weekday * 7 + seed) % 7) * 0.55
        area = AREAS[(weekday + seed) % len(AREAS)]
        hour = 7 + ((weekday * 5 + seed * 3) % 14)
        hourly = 20 + ((weekday * 11 + seed * 3) % 17) * 0.85 + (5 if weekday >= 4 else 0)
        rows.append({"Date": day, "Day": day.strftime("%A"), "Area": area, "Hour": hour,
                     "Hours": round(hours, 1), "Earnings": round(hours * hourly, 2),
                     "Per hour": round(hourly, 2)})
    return pd.DataFrame(rows)


def demand_profile(day: str = "Friday", area: str | None = None) -> pd.DataFrame:
    """Deterministic synthetic hourly demand and surge for a day and area."""
    if day not in DAYS:
        raise ValueError(f"day must be one of: {', '.join(DAYS)}")
    if area is not None and area not in AREAS:
        raise ValueError(f"area must be one of: {', '.join(AREAS)}")
    rows = []
    for hour in range(6, 24):
        peak = 0.86 if day in ("Friday", "Saturday") else (0.69 if day == "Sunday" else 0.58)
        area_index = AREAS.index(area) if area else 0
        commute_peak = 0.60 if 7 <= hour <= 9 or 16 <= hour <= 19 else 0.27
        local_variation = ((hour * 7 + area_index * 3 + DAYS.index(day) * 5) % 11) / 10
        area_bonus = [0.05, 0.03, 0.00, 0.01, 0.025, -0.01][area_index]
        demand = max(0.18, min(0.98, 0.25 + peak * commute_peak + 0.16 * local_variation + area_bonus))
        surge = 1 + max(0, demand - 0.55) * 0.9
        rows.append({"Day": day, "Area": area or "All areas", "Hour": f"{hour:02}:00",
                     "Demand": round(demand * 100), "Surge": round(surge, 2)})
    return pd.DataFrame(rows)
