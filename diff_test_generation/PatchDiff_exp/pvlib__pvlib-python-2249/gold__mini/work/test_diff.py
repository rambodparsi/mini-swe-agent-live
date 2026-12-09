"""Regression checks for the shared behavior of both proposed patches.

Patch 1 computes the Gregorian correction only when needed; patch 2 computes
it eagerly. For integer date components this does not change the returned JD.
These tests document equivalence, not a claimed distinguishing behavior.
"""
import pytest

from pvlib.spa import julian_day_dt


@pytest.mark.parametrize(
    'components, expected',
    [
        ((2000, 1, 1, 12, 0, 0, 0), 2451545.0),
        ((1970, 1, 1, 0, 0, 0, 0), 2440587.5),
        ((1582, 10, 15, 0, 0, 0, 0), 2299160.5),
        ((1582, 10, 4, 0, 0, 0, 0), 2299159.5),
        ((1582, 10, 4, 12, 0, 0, 0), 2299160.0),
        # Both patches compare the uncorrected JD, not the calendar date.
        ((1582, 10, 4, 18, 0, 0, 0), 2299150.25),
    ],
)
def test_known_dates_and_cutoff(components, expected):
    assert julian_day_dt(*components) == expected


@pytest.mark.parametrize('year', [-2000, -499, 0, 1, 1000, 1500, 1582, 1600, 2000])
@pytest.mark.parametrize('month', [1, 2, 3, 10, 12])
def test_shared_calendar_formula(year, month):
    adjusted_year = year - (month <= 2)
    adjusted_month = month + (12 if month <= 2 else 0)
    fraction = (123456 / 1e6 + (56 + 34 * 60 + 12 * 3600)) / 86400
    uncorrected = (
        int(365.25 * (adjusted_year + 4716))
        + int(30.6001 * (adjusted_month + 1))
        + (3 + fraction)
        - 1524.5
    )
    expected = uncorrected
    if uncorrected > 2299160.0:
        century = int(adjusted_year / 100)
        expected += 2 - century + int(century * 0.25)
    assert julian_day_dt(year, month, 3, 12, 34, 56, 123456) == expected
