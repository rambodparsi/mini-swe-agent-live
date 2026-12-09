"""Regression checks: both patches have identical integer-date semantics.

Patch 1 computes the Gregorian correction only when needed; Patch 2 computes
it eagerly. Neither changes the inputs to the shared Julian-day calculation
or the condition under which the correction is applied.
"""

import pytest
from pvlib.spa import julian_day_dt


@pytest.mark.parametrize(
    'parts, expected',
    [
        ((2000, 1, 1, 12, 0, 0, 0), 2451545.0),
        ((1970, 1, 1, 0, 0, 0, 0), 2440587.5),
        ((1582, 10, 4, 0, 0, 0, 0), 2299159.5),
        ((1582, 10, 4, 12, 0, 0, 0), 2299160.0),
        # Both patches test the uncorrected JD, not the civil date.
        ((1582, 10, 4, 18, 0, 0, 0), 2299150.25),
        ((1582, 10, 15, 0, 0, 0, 0), 2299160.5),
        ((1582, 10, 15, 12, 0, 0, 0), 2299161.0),
        ((837, 4, 10, 7, 12, 0, 0), 2026871.8),
        ((333, 1, 27, 12, 0, 0, 0), 1842713.0),
    ],
)
def test_calendar_reference_values(parts, expected):
    assert julian_day_dt(*parts) == pytest.approx(expected, rel=0, abs=1e-9)


@pytest.mark.parametrize('microsecond', [1, 1000, 123456, 999999])
@pytest.mark.parametrize('date', [(1500, 2, 28), (1582, 10, 4), (2000, 2, 29)])
def test_fractional_seconds(date, microsecond):
    base = julian_day_dt(*date, 0, 0, 0, 0)
    actual = julian_day_dt(*date, 0, 0, 0, microsecond)
    assert actual == pytest.approx(
        base + microsecond / 86400000000, rel=0, abs=1e-9
    )
