import pytest
from astrology_mcp import server

pytestmark = pytest.mark.live

def test_all_server_tools_no_time_shadow():
    assert "Today's Sky" in server.sky_today()
    assert "Zodiac Comparison" in server.compare_zodiac_systems("1985-03-22", timezone="Asia/Kolkata")
    assert "Zodiac Comparison" in server.compare_zodiac_systems("1985-03-22", time="09:30", timezone="Asia/Kolkata", lat=10.7725, lon=79.6366)
    assert "Ayanamsa Reference" in server.explain_ayanamsa("2027-03-22")
