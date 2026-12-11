import pytest

from filings_lab.extract.risk_factors import validate_risks


def test_validate_risks_accepts_good_data():
    risks = [{"category": "legal", "title": "Patent lawsuits", "summary": "Lawsuits may cost money."}]
    assert validate_risks(risks) == risks       # good data comes back unchanged


def test_validate_risks_rejects_bad_category():
    risks = [{"category": "weather", "title": "Storms", "summary": "Storms may hit."}]
    with pytest.raises(ValueError):             # passes only if a ValueError is raised
        validate_risks(risks)