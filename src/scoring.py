"""Transparent, explainable buyer-intent scoring."""
from typing import Any

def score_lead(lead: dict[str, Any]) -> tuple[int, str, list[str]]:
    score = 0
    reasons: list[str] = []
    text = " ".join(str(lead.get(k) or "") for k in ("message", "buyer_type", "property_type")).lower()

    if any(term in text for term in ("buy", "purchase", "কিনতে", "ক্রয়", "ফ্ল্যাট", "জমি", "প্লট", "বিনিয়োগ")):
        score += 25
        reasons.append("Expressed property purchase/investment interest")
    if lead.get("budget_min") or lead.get("budget_max"):
        score += 20
        reasons.append("Budget provided")
    if lead.get("preferred_area"):
        score += 15
        reasons.append("Preferred area provided")
    if lead.get("purchase_timeline"):
        score += 15
        reasons.append("Purchase timeline provided")
    if lead.get("consent_to_contact"):
        score += 15
        reasons.append("Contact consent recorded")
    if lead.get("property_type"):
        score += 10
        reasons.append("Property type specified")

    score = min(score, 100)
    status = "hot" if score >= 80 else "warm" if score >= 50 else "cold"
    return score, status, reasons
