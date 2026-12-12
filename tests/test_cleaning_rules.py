"""Checks that the documented cleaning contract retains key pipeline rules."""

from pathlib import Path

def test_rules_are_documented():
    """Require the cleaning guide to describe gap filling, jumps, and idempotency."""
    text=Path("docs/CLEANING_RULES.md").read_text()
    assert "Missing-day fill" in text and "Sudden-jump" in text and "Idempotency" in text
