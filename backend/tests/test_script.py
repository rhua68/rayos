from app.ai.script import check_numbers, facts_for, template, write_script
from app.engine.huddle import build_huddle


def test_number_guard_rejects_invented_numbers():
    facts = {"patient_pays": "$625", "start_time": "11:00 AM", "tooth": "19"}
    assert check_numbers("Your part is $625 at 11:00 AM for tooth #19.", facts) == []
    assert check_numbers("Your part is $600, and 95% of patients love it.", facts) == ["600", "95"]


def test_template_uses_only_fact_numbers(ctx, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    h = build_huddle(ctx)
    for m in h["matches"]:
        f = facts_for(m)
        text = template(f)
        assert check_numbers(text, f) == [], text
        out = write_script(m)
        assert out["source"] == "template"
