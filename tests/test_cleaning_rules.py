from pathlib import Path

def test_rules_are_documented():
    text=Path("docs/CLEANING_RULES.md").read_text()
    assert "Missing-day fill" in text and "Sudden-jump" in text and "Idempotency" in text
