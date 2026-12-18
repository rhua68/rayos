"""The front-desk script for an offer.

Rules decide; AI only explains. The engine has already worked out the time, the price and
whether everything is ready. Claude turns those facts into a short, warm script. Any number
in its answer that is not in the facts (a price, a time, a percentage) gets the answer
rejected, and the plain template is used instead. With no API key the template is used.
"""
from __future__ import annotations

import os
import re
from datetime import datetime

MODEL = os.environ.get("READYCHAIR_MODEL", "claude-haiku-5-5")
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")

PLAIN_NAMES = {
    "D2740": "crown", "D2962": "veneer", "D9944": "night guard", "D8680": "retainer",
}

SYSTEM = """You write what a dental front-desk coordinator says to a patient, in a friendly, plain way.
Rules:
- 3 to 5 short sentences. No lists, no headings, no emojis.
- Use only the facts given. Never add a price, time, percentage, statistic or clinical claim that is not in the facts.
- Write every number exactly as it appears in the facts.
- Do not pressure the patient. End by asking whether they would like to do it.
- Do not mention software, AI or "the system"."""


def _fmt_time(iso: str) -> str:
    t = datetime.fromisoformat(iso)
    return t.strftime("%I:%M %p").lstrip("0")


def _fmt_day(iso: str) -> str:
    return datetime.fromisoformat(iso).strftime("%A, %B %d").replace(" 0", " ")


def facts_for(match: dict) -> dict:
    est = match["estimate"]
    code = match["procedure"]["code"]
    f = {
        "patient_first_name": match["patient"]["name"].split()[0],
        "treatment": PLAIN_NAMES.get(code, match["procedure"]["name"].lower()),
        "tooth": match["procedure"]["tooth"],
        "diagnosed_on": _fmt_day(match["diagnosed_on"] + "T00:00"),
        "office_fee": f"${match['procedure']['fee']:,.0f}",
        "patient_pays": f"${est['patient_pays']:,.0f}",
        "insurance_pays": f"${est['insurance_pays']:,.0f}" if est["plan"] else None,
        "insurance_plan": est["plan"],
        "benefits_expire": "December 31" if any(t["kind"] == "benefits" for t in match["tags"]) else None,
        "benefits_remaining": f"${est['benefits_remaining']:,.0f}" if any(t["kind"] == "benefits" for t in match["tags"]) else None,
    }
    if match["same_day"]:
        sd = match["same_day"]
        f["option"] = "today"
        f["start_time"] = _fmt_time(sd["start"])
        f["visit_minutes"] = match["procedure"]["chair_minutes"]
        f["dentist"] = sd["provider_name"]
    elif match["later_slots"]:
        f["option"] = "later"
        f["next_dates"] = [f"{_fmt_day(s['start'])} at {_fmt_time(s['start'])}" for s in match["later_slots"]]
        f["visit_minutes"] = match["procedure"]["chair_minutes"]
    return {k: v for k, v in f.items() if v not in (None, [], "")}


def template(f: dict) -> str:
    what = f["treatment"] + (f" on tooth #{f['tooth']}" if f.get("tooth") else "")
    lines = [f"Hi {f['patient_first_name']}, the doctor recommended a {what} back on {f['diagnosed_on']}, "
             "and we never got it on the calendar."]
    if f.get("option") == "today":
        lines.append(f"Good news: we can make it right here in the office and finish it today. {f['dentist']} has an opening at {f['start_time']}, and it takes about {f['visit_minutes']} minutes.")
    elif f.get("option") == "later":
        lines.append(f"We make it right here in the office, so it's done in one visit. The next openings are {' or '.join(f['next_dates'][:2])}.")
    if f.get("insurance_plan"):
        lines.append(f"With your {f['insurance_plan']}, your part would be about {f['patient_pays']}.")
    else:
        lines.append(f"Your cost would be {f['patient_pays']}.")
    if f.get("benefits_expire"):
        lines.append(f"You also have {f['benefits_remaining']} in benefits that expire on {f['benefits_expire']}.")
    lines.append("Would you like to take care of it " + ("today?" if f.get("option") == "today" else "on one of those days?"))
    return " ".join(lines)


def _allowed_numbers(f: dict) -> set[str]:
    text = " ".join(str(v) for v in f.values())
    return {n.replace(",", "") for n in NUMBER.findall(text)}


def check_numbers(text: str, f: dict) -> list[str]:
    """Numbers in `text` that do not appear in the facts."""
    allowed = _allowed_numbers(f)
    found = {n.replace(",", "") for n in NUMBER.findall(text)}
    return sorted(n for n in found if n not in allowed and n.rstrip("0").rstrip(".") not in allowed)


def write_script(match: dict) -> dict:
    f = facts_for(match)
    fallback = template(f)
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return {"script": fallback, "source": "template", "facts": f}
    try:
        import anthropic

        client = anthropic.Anthropic(api_key=key)
        msg = client.messages.create(
            model=MODEL, max_tokens=300, system=SYSTEM,
            messages=[{"role": "user", "content": f"Facts:\n{f}\n\nWrite the script."}],
        )
        text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip()
    except Exception as e:  # network, auth, model name: never block the front desk
        return {"script": fallback, "source": "template", "facts": f, "note": f"AI unavailable ({type(e).__name__})"}
    bad = check_numbers(text, f)
    if bad or not text:
        return {"script": fallback, "source": "template", "facts": f,
                "note": f"AI answer rejected: it used numbers not in the facts ({', '.join(bad)})"}
    return {"script": text, "source": "ai", "facts": f}
