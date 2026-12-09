"""Regression coverage shared by both patches, not a distinguishing test.

Patch 1 calculates a and b eagerly; Patch 2 calculates them only when
jd > 2299160.0. For supported integer date components these calculations
have no side effects, and b affects the result in exactly the same branch.
The provisional-JD threshold behavior (including its discontinuity) is
therefore identical in both patches.
"""

import pytest

from pvlib.spa import julian_day_dt


@pytest.mark.parametrize(
    'components, expected',
    [
        ((1582, 10, 3, 12, 0, 0, 0), 2299159.0),
        ((1582, 10, 4, 0, 0, 0, 0), 2299159.5),
        ((1582, 10, 4, 6, 0, 0, 0), 2299159.75),
        ((1582, 10, 4, 12, 0, 0, 0), 2299160.0),
        # Both patches apply b=-10 once the provisional JD exceeds the
        # threshold, even though this precedes the historical reform date.
        ((1582, 10, 4, 18, 0, 0, 0), 2299150.25),
        ((1582, 10, 15, 0, 0, 0, 0), 2299160.5),
        ((1970, 1, 1, 0, 0, 0, 0), 2440587.5),
        ((2000, 1, 1, 12, 0, 0, 0), 2451545.0),
    ],
)
def test_shared_calendar_results(components, expected):
    assert julian_day_dt(*components) == expected


@pytest.mark.parametrize('year, month, day', [(1500, 1, 1), (1582, 10, 15),
                                             (2000, 2, 29)])
def test_shared_fractional_day(year, month, day):
    midnight = julian_day_dt(year, month, day, 0, 0, 0, 0)
    assert julian_day_dt(year, month, day, 6, 0, 0, 0) == midnight + 0.25
    assert julian_day_dt(year, month, day, 0, 0, 1, 500000) == (
        midnight + 1.5 / 86400
    )
