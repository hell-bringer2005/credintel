"""Monthly estimates, not transaction-level issuer quotes."""
import math
from fastapi import HTTPException

ALIASES = {"FOOD": "DINING", "BILLS": "UTILITIES", "GROCERY": "GROCERIES"}

def normalize_spending(spending):
    result = {}
    for category, amount in spending.items():
        if not math.isfinite(amount) or amount < 0 or amount > 1e8:
            raise HTTPException(status_code=422, detail="Spending must be finite and between 0 and 100 million INR.")
        key = category.strip().upper().replace(" ", "_")
        key = ALIASES.get(key, key)
        result[key] = result.get(key, 0) + amount
    return result

def excluded(version, category):
    return category in {ALIASES.get(e.category_name.upper().replace(" ", "_"), e.category_name.upper().replace(" ", "_")) for e in version.reward_exclusions}

def estimate(version, spending):
    spending = normalize_spending(spending)
    rp = version.reward_program
    rules = sorted(rp.rules, key=lambda r: (r.rule_type != "BASE", r.id or ""))
    # Aggregated spending does not establish online channel, partner, or transaction size.
    # Only base or unconditional category rules are applied.
    base = next((r for r in rules if r.category.upper() == "GENERAL" and r.rule_type == "BASE"), None)
    used = {}
    breakdown = {}
    for category, amount in sorted(spending.items()):
        rule = next((r for r in rules if r.category.upper() == category and r.channel == "ALL" and r.rule_type == "BASE"), base)
        blocked = excluded(version, category)
        points = 0.0
        if not blocked and rule:
            points = amount * max(0, rule.point_rate_percent) / 100
            if rule.cap_points is not None and rule.cap_period in ("MONTHLY", "CALENDAR_YEAR"):
                cap = rule.cap_points / (12 if rule.cap_period == "CALENDAR_YEAR" else 1)
                key = rule.id or id(rule)
                points = min(points, max(0, cap - used.get(key, 0)))
                used[key] = used.get(key, 0) + points
        value = points * rp.point_monetary_value_inr
        breakdown[category] = {"spend_inr": amount, "points_earned": round(points, 2), "monetary_value_inr": round(value, 2), "effective_rate_percent": round(value / amount * 100, 4) if amount else 0, "status": "EXCLUDED" if blocked else "ESTIMATED" if rule else "UNKNOWN"}
    points = sum(x["points_earned"] for x in breakdown.values())
    annual = points * rp.point_monetary_value_inr * 12
    annual_spend = sum(spending.values()) * 12
    # Waiver eligibility is issuer-specific; do not promise it from aggregate spend alone.
    eligible_spend = sum(a for c, a in spending.items() if not excluded(version, c)) * 12
    potential_waiver = bool(version.fee_waiver_spend_threshold and eligible_spend >= version.fee_waiver_spend_threshold)
    return {"monthly_points": points, "annual_reward": annual, "annual_spend": annual_spend, "effective_fee": version.annual_fee, "potential_waiver": potential_waiver, "breakdown": breakdown, "net": annual - version.annual_fee}

NOTICE = "Illustrative base-rate estimate using aggregate monthly spend. Transaction rounding, merchant/channel eligibility, taxes, surcharges, redemption fees, accelerated rewards and fee waivers are not guaranteed. Verify issuer terms."
