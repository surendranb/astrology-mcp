# SPDX-License-Identifier: MIT
"""Cross-system astrology comparison core (pure Python, zero MCP dependency)."""
from __future__ import annotations

import datetime as _dt
from typing import Any, Dict, Optional

from .ephemeris import (
    AYANAMSA_J2000,
    DISCLAIMER,
    ayanamsa_degrees,
    compute_angles,
    compute_planets,
    fmt_deg_full,
    parse_utc_datetime,
    sign_info,
)


def sky_today(ayanamsa: str = "lahiri") -> Dict[str, Any]:
    """Current UTC sky comparing Tropical (Western) vs Sidereal (Vedic) side-by-side."""
    now = _dt.datetime.now(_dt.timezone.utc)
    data = compute_planets(now, include_outer=False, ayanamsa_system=ayanamsa)
    return {
        "utc": data["utc"],
        "ayanamsa_system": data["ayanamsa_system"],
        "ayanamsa_degrees": data["ayanamsa_degrees"],
        "ayanamsa_dms": data["ayanamsa_dms"],
        "positions": data["positions"],
        "disclaimer": DISCLAIMER,
    }


def compare_zodiac_systems(
    date: str,
    time: Optional[str] = None,
    timezone: str = "UTC",
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    systems: str = "lahiri,kp,raman",
) -> Dict[str, Any]:
    """Compare Tropical vs one or more Sidereal ayanamsas for a given date/time."""
    utc_dt, has_time = parse_utc_datetime(date, time, timezone)
    sys_list = [s.strip().lower() for s in systems.split(",") if s.strip()] or ["lahiri"]
    base = compute_planets(utc_dt, include_outer=False, ayanamsa_system=sys_list[0])
    jd_ut = base["jd_ut"]

    shifts = {}
    for s in sys_list:
        deg = ayanamsa_degrees(jd_ut, s)
        shifts[s] = {"degrees": round(deg, 4), "dms": fmt_deg_full(deg)}

    rows = []
    for p in base["positions"]:
        trop_lon = p["tropical"]["longitude"]
        by_sys = {}
        for s in sys_list:
            sid_lon = (trop_lon - shifts[s]["degrees"]) % 360.0
            si = sign_info(sid_lon)
            by_sys[s] = f"{si['sign']} {si['dms']}"
        rows.append({
            "body": p["body"],
            "tropical": f"{p['tropical']['sign']} {p['tropical']['dms']}",
            "sidereal": by_sys,
            "retrograde": p["retrograde"],
            "sign_differs_from_lahiri": (
                p["tropical"]["sign"] != sign_info((trop_lon - ayanamsa_degrees(jd_ut, "lahiri")) % 360.0)["sign"]
            ),
        })

    angles = None
    if has_time and lat is not None and lon is not None:
        raw_ang = compute_angles(utc_dt, lat, lon)
        angles = {
            "asc_tropical": sign_info(raw_ang["asc_tropical"]),
            "asc_sidereal": {
                s: sign_info((raw_ang["asc_tropical"] - shifts[s]["degrees"]) % 360.0)
                for s in sys_list
            },
            "polar_warning": raw_ang["polar_warning"],
        }

    return {
        "utc": base["utc"],
        "has_explicit_time": has_time,
        "shifts": shifts,
        "rows": rows,
        "angles": angles,
        "disclaimer": DISCLAIMER,
    }


def explain_ayanamsa(date: Optional[str] = None) -> Dict[str, Any]:
    """Compare all supported mean ayanamsas for a given date (or today)."""
    utc_dt, _ = parse_utc_datetime(date, "12:00", "UTC")
    base = compute_planets(utc_dt, include_outer=False, ayanamsa_system="lahiri")
    jd_ut = base["jd_ut"]
    values = {}
    for k in sorted(AYANAMSA_J2000):
        deg = ayanamsa_degrees(jd_ut, k)
        values[k] = {"degrees": round(deg, 4), "dms": fmt_deg_full(deg), "j2000_deg": AYANAMSA_J2000[k]}
    return {
        "utc": base["utc"],
        "precession_arcsec_per_year": 50.290966,
        "ayanamsas": values,
        "note": "Mean ayanamsa (ignores tiny ~17-arcsec nutation ripple). Typical delta vs Swiss Ephemeris: +/-1-2'.",
        "disclaimer": DISCLAIMER,
    }
