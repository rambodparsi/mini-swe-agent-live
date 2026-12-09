"""Check that Julian-calendar dates skip Gregorian-only arithmetic."""

import pytest

from pvlib.spa import julian_day_dt


class ObservedYear(int):
    """An integer year whose division operations can be observed."""

    def __new__(cls, value):
        obj = super().__new__(cls, value)
        obj.divisors = []
        return obj

    def __truediv__(self, other):
        self.divisors.append(other)
        return super().__truediv__(other)


@pytest.mark.parametrize(
    'year, month, day, hour',
    [(1000, 3, 1, 0), (1500, 6, 15, 12), (1582, 10, 4, 0),
     (1582, 10, 4, 12)],
)
def test_julian_dates_do_not_evaluate_gregorian_correction(year, month, day, hour):
    observed_year = ObservedYear(year)
    expected = julian_day_dt(year, month, day, hour, 0, 0, 0)
    result = julian_day_dt(observed_year, month, day, hour, 0, 0, 0)

    assert result == expected
    assert observed_year.divisors == []


def test_gregorian_dates_still_evaluate_correction():
    year = ObservedYear(2000)
    assert julian_day_dt(year, 3, 1, 12, 0, 0, 0) == 2451605.0
    assert year.divisors == [100]
