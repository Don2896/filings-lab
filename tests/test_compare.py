import pytest

from filings_lab.extract.compare import validate_comparison

OLDER = [{"category": "legal", "title": "Patent lawsuits", "summary": "x"}]
NEWER = [{"category": "regulatory", "title": "AI regulation", "summary": "y"}]


def test_validate_comparison_accepts_real_titles():
    result = {
        "new": [{"title": "AI regulation", "summary": "New AI laws."}],
        "removed": [{"title": "Patent lawsuits", "summary": "No longer listed."}],
        "changed": [],
    }
    assert validate_comparison(result, OLDER, NEWER) == result


def test_validate_comparison_rejects_invented_title():
    result = {
        "new": [{"title": "Alien invasion", "summary": "Made up."}],   # not in NEWER
        "removed": [],
        "changed": [],
    }
    with pytest.raises(ValueError):
        validate_comparison(result, OLDER, NEWER)