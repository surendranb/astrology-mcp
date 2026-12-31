import datetime as dt
import pytest
from astrology_mcp import core
from astrology_mcp.ephemeris import ayanamsa_degrees, body_tropical_longitude, get_ephemeris, compute_angles

@pytest.mark.live
def test_equinox_2026_sun_is_zero():
    ts, eph = get_ephemeris()
    lon = body_tropical_longitude(ts, eph, dt.datetime(2026, 3, 20, 14, 46, tzinfo=dt.timezone.utc), "sun")
    assert lon < 0.1 or lon > 359.9

def test_lahiri_ayanamsa_j2000_and_2026():
    assert abs(ayanamsa_degrees(2451545.0, "lahiri") - 23.857092) < 1e-4
    assert 24.1 < ayanamsa_degrees(2461120.0, "lahiri") < 24.3

@pytest.mark.live
def test_compare_zodiac_systems_date_only():
    res = core.compare_zodiac_systems("1995-05-14")
    assert len(res["rows"]) >= 9
    assert res["has_explicit_time"] is False
    assert res["angles"] is None
    sun = next(r for r in res["rows"] if r["body"] == "Sun")
    assert sun["tropical"].startswith("Taurus")
    assert sun["sidereal"]["lahiri"].startswith("Aries")

@pytest.mark.live
def test_equator_ascendant_quadrant():
    ang = compute_angles(dt.datetime(2026, 3, 20, 14, 46, tzinfo=dt.timezone.utc), 0.0, 0.0)
    assert 0.0 <= ang["asc_tropical"] < 360.0

@pytest.mark.live
def test_sky_today():
    s = core.sky_today()
    assert len(s["positions"]) >= 9
