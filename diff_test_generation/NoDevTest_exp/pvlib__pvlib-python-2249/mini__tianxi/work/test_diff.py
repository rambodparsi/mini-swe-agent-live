import pytest

from pvlib.spa import julian_day_dt


@pytest.mark.parametrize('year,month,day,hour,minute,second,microsecond', [
    (1, 1, 1, 0, 0, 0, 0),
    (1000, 2, 28, 23, 59, 59, 999999),
    (1500, 2, 29, 12, 0, 0, 0),
    (1582, 10, 4, 0, 0, 0, 0),
    (1582, 10, 4, 12, 0, 0, 0),
    (1582, 10, 4, 12, 0, 1, 0),
    (1582, 10, 15, 0, 0, 0, 0),
    (1600, 1, 1, 0, 0, 0, 0),
    (1900, 3, 1, 6, 30, 15, 123456),
    (2000, 1, 1, 12, 0, 0, 0),
    (2024, 2, 29, 23, 59, 59, 999999),
    (9999, 12, 31, 23, 59, 59, 999999),
])
def test_julian_day_calendar_correction(year, month, day, hour, minute,
                                        second, microsecond):
    adjusted_year = year - (month <= 2)
    adjusted_month = month + (12 if month <= 2 else 0)
    fraction = (microsecond / 1e6 + second + minute * 60 + hour * 3600) / 86400
    uncorrected = (int(365.25 * (adjusted_year + 4716))
                   + int(30.6001 * (adjusted_month + 1))
                   + (day + fraction) - 1524.5)
    century = int(adjusted_year / 100)
    correction = 2 - century + int(century * 0.25)
    expected = uncorrected + (correction if uncorrected > 2299160.0 else 0)
    assert julian_day_dt(year, month, day, hour, minute, second,
                         microsecond) == pytest.approx(expected, abs=1e-9, rel=0)
