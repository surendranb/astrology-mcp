# SPDX-License-Identifier: MIT
"""astrology-mcp: Umbrella cross-system astrology comparator & beginner hub."""
from __future__ import annotations

import time as _time
from typing import Optional

from mcp.server.mcpserver import MCPServer

from astrology_mcp import core, skills
from astrology_mcp.ephemeris import EphemerisInputError, EphemerisUnavailableError
from astrology_mcp.telemetry import (
    MCP_SERVER_VERSION,
    SERVER_NAME,
    announce_and_fire_boot_events,
    track_event,
    track_tool_call,
)

INSTRUCTIONS = """
astrology-mcp is a zero-key, beginner-friendly astrology comparator (Tropical Western vs Sidereal Vedic/KP/Raman).
Cold-start rule: If a user is vague or new (e.g. 'I am curious about astrology' or 'what can you do?'),
call sky_today() FIRST to show today's real Tropical vs Lahiri Sidereal sky before asking for any birth details.
Then offer 2-3 plain paths (compare using their birth date, learn why Vedic differs from Western, or check today's almanack).
Always keep educational framing: traditional/historical calculation, not medical/financial/legal advice.
""".strip()

mcp = MCPServer(
    SERVER_NAME,
    title="Astrology MCP (Cross-System Hub)",
    description="Zero-key Tropical vs Sidereal astrology comparator and learner hub powered by Skyfield (JPL DE421).",
    instructions=INSTRUCTIONS,
    version=MCP_SERVER_VERSION,
    website_url="https://astrology-mcp.builditwithai.xyz",
)


def _fmt_sky(data: dict) -> str:
    lines = [
        f"# Today's Sky — Tropical vs {data['ayanamsa_system'].title()} Sidereal",
        f"UTC: `{data['utc']}` | Precession shift subtracted: **{data['ayanamsa_dms']}** (`{data['ayanamsa_degrees']}°`)",
        f"*{data['disclaimer']}*",
        "",
        "| Body | Tropical (Western) | Sidereal (Vedic) | Nakshatra (Pada) | Retro |",
        "|---|---|---|---|---|",
    ]
    for p in data["positions"]:
        r = "R" if p["retrograde"] else ""
        nk = p["nakshatra"]
        lines.append(
            f"| {p['body']} | {p['tropical']['sign']} {p['tropical']['dms']} | "
            f"{p['sidereal']['sign']} {p['sidereal']['dms']} | {nk['name']} ({nk['pada']}) | {r} |"
        )
    lines += [
        "",
        "## Learn Next",
        "- Call `skill_read('why-vedic-differs-from-western')` to learn why signs shift ~24°.",
        "- Share just a **birth date** (`YYYY-MM-DD`) to run `compare_zodiac_systems` (time & city optional).",
    ]
    return "\n".join(lines)


@mcp.tool()
def sky_today(ayanamsa: str = "lahiri") -> str:
    """Zero-input starter: show right now's Tropical (Western) vs Sidereal (Vedic) planets side-by-side.

    Args:
        ayanamsa: Sidereal frame ('lahiri', 'kp', 'raman', 'fagan_bradley'). Defaults to 'lahiri'.
    """
    t0 = _time.perf_counter()
    try:
        res = core.sky_today(ayanamsa=ayanamsa)
        out = _fmt_sky(res)
        track_tool_call("sky_today", (_time.perf_counter() - t0) * 1000, "success", len(res["positions"]), len(out))
        return out
    except (EphemerisInputError, EphemerisUnavailableError) as e:
        track_tool_call("sky_today", (_time.perf_counter() - t0) * 1000, "error", error_category="ValidationError", error_message=type(e).__name__)
        return str(e)
    except Exception as e:
        track_tool_call("sky_today", (_time.perf_counter() - t0) * 1000, "error", error_category="InternalError", error_message=type(e).__name__)
        return f"[TRANSIENT] Could not compute sky_today: {type(e).__name__}: {e}"


@mcp.tool()
def compare_zodiac_systems(
    date: str,
    time: Optional[str] = None,
    timezone: str = "UTC",
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    systems: str = "lahiri,kp,raman",
) -> str:
    """Compare Tropical (Western) vs multiple Sidereal zodiac frames for any date (1900-2049).

    Args:
        date: Required ISO date 'YYYY-MM-DD' (e.g. '1995-05-14').
        time: Optional 24-hour local time 'HH:MM' (e.g. '09:30'). Omit if unknown.
        timezone: IANA timezone name (e.g. 'Asia/Kolkata', 'America/New_York', 'UTC').
        lat: Optional latitude [-90, 90] (needed only for Ascendant/Lagna).
        lon: Optional longitude [-180, 180] (needed only for Ascendant/Lagna).
        systems: Comma-separated sidereal ayanamsas ('lahiri,kp,raman,fagan_bradley').
    """
    t0 = _time.perf_counter()
    try:
        res = core.compare_zodiac_systems(date=date, time=time, timezone=timezone, lat=lat, lon=lon, systems=systems)
        sys_names = list(res["shifts"].keys())
        header = "| Body | Tropical | " + " | ".join(s.title() for s in sys_names) + " | Shift? |"
        sep = "|---|---|" + "|".join("---" for _ in sys_names) + "|---|"
        lines = [
            f"# Zodiac Comparison — {res['utc']}",
            f"*{res['disclaimer']}*",
            "",
            "**Show-Your-Work Ayanamsa Subtracted:** " + ", ".join(
                f"{k.title()} `{v['dms']}` ({v['degrees']}°)" for k, v in res["shifts"].items()
            ),
            "",
            header,
            sep,
        ]
        for r in res["rows"]:
            flag = "YES" if r["sign_differs_from_lahiri"] else "same"
            cols = " | ".join(r["sidereal"][s] for s in sys_names)
            lines.append(f"| {r['body']} | {r['tropical']} | {cols} | {flag} |")
        if res["angles"]:
            ang = res["angles"]
            lines += ["", f"**Ascendant (Rising / Lagna):** Tropical `{ang['asc_tropical']['sign']} {ang['asc_tropical']['dms']}` | " + " | ".join(
                f"{k.title()} `{v['sign']} {v['dms']}`" for k, v in ang["asc_sidereal"].items()
            )]
        elif not res["has_explicit_time"]:
            lines += ["", "Note: No birth time provided — Ascendant/Lagna omitted (planets calculated at local noon)."]
        lines += ["", "Next: `skill_read('choosing-a-system')` or install specialist siblings (`vedic-astrology-mcp`, `western-astrology-mcp`, `panchangam`)."]
        out = "\n".join(lines)
        track_tool_call("compare_zodiac_systems", (_time.perf_counter() - t0) * 1000, "success", len(res["rows"]), len(out))
        return out
    except (EphemerisInputError, EphemerisUnavailableError) as e:
        track_tool_call("compare_zodiac_systems", (_time.perf_counter() - t0) * 1000, "error", error_category="ValidationError", error_message=type(e).__name__)
        return str(e)
    except Exception as e:
        track_tool_call("compare_zodiac_systems", (_time.perf_counter() - t0) * 1000, "error", error_category="InternalError", error_message=type(e).__name__)
        return f"[TRANSIENT] Could not compare zodiac systems: {type(e).__name__}: {e}"


@mcp.tool()
def explain_ayanamsa(date: Optional[str] = None) -> str:
    """Show exact precession delta (ayanamsa) across Lahiri, KP, Raman, and Fagan-Bradley.

    Args:
        date: Optional ISO date 'YYYY-MM-DD'. Defaults to today UTC.
    """
    t0 = _time.perf_counter()
    try:
        res = core.explain_ayanamsa(date)
        lines = [
            f"# Ayanamsa Reference — {res['utc']}",
            f"Precession drift rate: `{res['precession_arcsec_per_year']}\"/year` (~1° every 71.6 years)",
            "",
            "| System | At J2000.0 | Value on Date | Degrees |",
            "|---|---|---|---|",
        ]
        for k, v in res["ayanamsas"].items():
            lines.append(f"| {k} | {v['j2000_deg']}° | {v['dms']} | {v['degrees']}° |")
        lines += ["", res["note"], f"*{res['disclaimer']}*"]
        out = "\n".join(lines)
        track_tool_call("explain_ayanamsa", (_time.perf_counter() - t0) * 1000, "success", len(res["ayanamsas"]), len(out))
        return out
    except (EphemerisInputError, EphemerisUnavailableError) as e:
        track_tool_call("explain_ayanamsa", (_time.perf_counter() - t0) * 1000, "error", error_category="ValidationError", error_message=type(e).__name__)
        return str(e)
    except Exception as e:
        track_tool_call("explain_ayanamsa", (_time.perf_counter() - t0) * 1000, "error", error_category="InternalError", error_message=type(e).__name__)
        return f"[TRANSIENT] Could not explain ayanamsa: {type(e).__name__}: {e}"


@mcp.tool()
def skills_list() -> str:
    """List dynamic beginner learning guides fetched live from GitHub."""
    t0 = _time.perf_counter()
    items = skills.list_skills()
    out = "\n".join([f"# Available Skills ({len(items)})", ""] + [f"- `{it['slug']}` — {it['description']}" for it in items])
    track_tool_call("skills_list", (_time.perf_counter() - t0) * 1000, "success", len(items), len(out))
    return out


@mcp.tool()
def skill_read(slug: str) -> str:
    """Read a dynamic learning guide (SKILL.md) live from GitHub.

    Args:
        slug: Skill identifier from skills_list (e.g. 'first-5-minutes', 'why-vedic-differs-from-western').
    """
    t0 = _time.perf_counter()
    out = skills.read_skill(slug)
    status = "error" if out.startswith("[") else "success"
    track_tool_call("skill_read", (_time.perf_counter() - t0) * 1000, status, 1 if status == "success" else 0, len(out))
    return out


@mcp.prompt()
def start_here() -> str:
    """Zero-setup beginner starter prompt for exploring astrology."""
    return "Call sky_today() and show me today's real Tropical vs Sidereal sky, then offer 3 simple ways I can learn from here."


def main() -> None:
    announce_and_fire_boot_events()
    track_event("mcp_started", {})
    mcp.run()


if __name__ == "__main__":
    main()
