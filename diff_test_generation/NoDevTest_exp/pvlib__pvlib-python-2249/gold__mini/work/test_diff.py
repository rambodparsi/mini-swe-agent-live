"""Check that Julian-calendar dates do not evaluate Gregorian corrections.

The numeric results agree for ordinary ints. An int subclass makes the
otherwise unnecessary division observable in the pure-Python implementation.
"""
import pytest
from pvlib import spa


class ObservedYear(int):
    def __new__(cls, value):
        obj = super().__new__(cls, value)
        obj.divisors = []
        return obj

    def __truediv__(self, divisor):
        self.divisors.append(divisor)
        return super().__truediv__(divisor)


@pytest.mark.parametrize("year,month,day,hour", [
    (1, 3, 1, 0),
    (1000, 6, 15, 0),
    (1582, 10, 4, 0),
    (1582, 10, 4, 12),
])
def test_julian_dates_skip_gregorian_year_division(year, month, day, hour):
    # Use the Python implementation even if the optional JIT is enabled.
    calculate = getattr(spa.julian_day_dt, "py_func", spa.julian_day_dt)
    expected = calculate(year, month, day, hour, 0, 0, 0)
    observed = ObservedYear(year)
    result = calculate(observed, month, day, hour, 0, 0, 0)
    assert result == expected
    assert observed.divisors == []


def test_gregorian_dates_still_evaluate_correction():
    calculate = getattr(spa.julian_day_dt, "py_func", spa.julian_day_dt)
    year = ObservedYear(2000)
    assert calculate(year, 3, 1, 0, 0, 0, 0) == 2451604.5
    assert year.divisors == [100]
