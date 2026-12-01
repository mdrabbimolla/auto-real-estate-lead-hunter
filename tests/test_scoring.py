from src.scoring import score_lead

def test_hot_score_requires_multiple_signals():
    score, status, reasons = score_lead({
        "message": "আমি ফ্ল্যাট কিনতে চাই",
        "budget_min": 3000000,
        "preferred_area": "Rampura",
        "purchase_timeline": "within 1 month",
        "consent_to_contact": True,
        "property_type": "Land Share Apartment",
    })
    assert score == 100
    assert status == "hot"
    assert len(reasons) >= 5

def test_empty_lead_is_cold():
    score, status, _ = score_lead({})
    assert score == 0
    assert status == "cold"
