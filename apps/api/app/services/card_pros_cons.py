"""
Card Pros/Cons Database
Manual data for top cards + Gemini AI fallback
"""

# Manual pros/cons for popular cards (works without Gemini)
CARD_PROS_CONS = {
    "hdfc-infinia-metal": {
        "pros": [
            "Unlimited domestic & international lounge access",
            "3.33% base reward rate (1 point per ₹30 spent)",
            "16.65% reward rate on travel via SmartBuy (cap 10k pts/mo)",
            "Lowest 2% forex markup among premium cards",
            "100% fee waiver on ₹10L annual spend",
            "Complimentary Priority Pass membership"
        ],
        "cons": [
            "High ₹12,500 annual fee (waived only at ₹10L spend)",
            "Reward points capped at 10,000/month on accelerated categories",
            "Rent, fuel, wallet load transactions earn zero rewards",
            "1% surcharge on rent transactions (MCC 6513)",
            "₹99 + GST fee per reward redemption",
            "Minimum salary requirement: ₹2.5L/month"
        ],
        "best_for": "High-income travelers who spend ₹10L+ annually",
        "not_for": "Budget users or those who can't spend ₹10L/year",
        "verdict": "Best premium travel card if you spend enough for fee waiver"
    },
    "icici-amazon-pay": {
        "pros": [
            "Zero annual fee and joining fee — completely free",
            "5% cashback on Amazon for Prime members",
            "2% cashback on Amazon for non-Prime members",
            "1% cashback on all other spends",
            "Fuel surcharge waiver",
            "No minimum spend requirement"
        ],
        "cons": [
            "Amazon-only rewards — limited use elsewhere",
            "Cashback credited as Amazon Pay balance, not statement credit",
            "No lounge access",
            "No milestone benefits",
            "3.5% forex markup (standard)",
            "Not accepted at some merchants (RuPay network)"
        ],
        "best_for": "Amazon shoppers wanting a free card",
        "not_for": "Non-Amazon users or international travelers",
        "verdict": "Best free card for Amazon loyalists, useless otherwise"
    },
    "sbi-cashback-card": {
        "pros": [
            "5% cashback on all online spends (up to ₹5,000/mo)",
            "1% cashback on offline spends",
            "₹999 annual fee (waived at ₹2L spend)",
            "IRCTC, utility bills, fuel included",
            "No reward point expiry",
            "Cashback auto-credited to statement"
        ],
        "cons": [
            "5% cashback capped at ₹10,000 online spend per month",
            "No lounge access",
            "No accelerated rewards on travel/dining",
            "3.5% forex markup",
            "Rent and wallet transactions excluded",
            "Lower reward rate than premium cards"
        ],
        "best_for": "Online shoppers wanting simple cashback",
        "not_for": "Travelers or high spenders seeking premium benefits",
        "verdict": "Great value for moderate online spenders"
    },
    "axis-atlas-credit-card": {
        "pros": [
            "5 EDGE Miles per ₹100 on travel bookings via Axis Travel",
            "2 EDGE Miles per ₹100 on other spends",
            "8 complimentary domestic lounge visits/year",
            "4 international lounge visits/year",
            "Milestone bonuses: 5,000 miles at ₹7.5L spend",
            "Transfer miles to 4 airline partners"
        ],
        "cons": [
            "₹5,000 annual fee + ₹5,000 joining fee",
            "Lounge access requires ₹50,000 quarterly spend",
            "Miles devalue over time",
            "Limited transfer partners vs Amex/HDFC",
            "3.5% forex markup",
            "Fee waiver threshold very high (₹15L)"
        ],
        "best_for": "Frequent travelers booking via Axis portal",
        "not_for": "Casual travelers or those who don't hit ₹50K/quarter",
        "verdict": "Best for Axis Travel portal users, otherwise consider Magnus"
    },
    "axis-magnus": {
        "pros": [
            "2.4% reward rate on all spends (uncapped base)",
            "24% reward rate on travel via TravelEdge",
            "Unlimited domestic lounge access",
            "8 international lounge visits/year",
            "Low 2% forex markup",
            "₹12,500 fee waived at ₹15L spend"
        ],
        "cons": [
            "₹12,500 annual fee (very high)",
            "Requires ₹15L spend for fee waiver",
            "Rent, fuel, wallet excluded from rewards",
            "1% surcharge on rent (MCC 6513)",
            "Minimum salary: ₹1.5L/month",
            "Reward points expire in 3 years"
        ],
        "best_for": "High-income users spending ₹15L+ annually",
        "not_for": "Users who can't meet high spend thresholds",
        "verdict": "Powerful if you spend enough, expensive otherwise"
    },
    "amex-platinum-travel": {
        "pros": [
            "4X reward points on travel bookings",
            "1X on all other spends",
            "Welcome gift: 10,000 points (worth ₹4,000)",
            "4 complimentary domestic lounge visits/year",
            "Zero forex markup on international spends",
            "Points transferable to 6 airline partners"
        ],
        "cons": [
            "Limited acceptance in India (Amex network)",
            "₹5,000 annual fee + ₹5,000 joining fee",
            "No milestone benefits",
            "Reward redemption options limited",
            "Not accepted at many online merchants",
            "Lower reward rate than competitors"
        ],
        "best_for": "Amex loyalists and frequent travelers",
        "not_for": "Users needing wide merchant acceptance",
        "verdict": "Good travel rewards but limited acceptance hurts"
    },
    "hdfc-diners-black": {
        "pros": [
            "3.33% base reward rate on all spends",
            "10X reward points on dining, travel, groceries",
            "Complimentary Priority Pass (6 intl visits/year)",
            "Domestic lounge access via Priority Pass",
            "Low 2% forex markup",
            "100% fee waiver on ₹8L spend"
        ],
        "cons": [
            "₹10,000 annual fee (high for non-metal)",
            "10X rewards capped at 2,000 points per transaction",
            "Rent, fuel, wallet earn zero rewards",
            "1% surcharge on rent (MCC 6513)",
            "Minimum salary: ₹2.5L/month",
            "Diners Club acceptance limited vs Visa/Mastercard"
        ],
        "best_for": "High spenders who value dining and travel rewards",
        "not_for": "Users who can't spend ₹8L/year",
        "verdict": "Strong rewards but limited acceptance is a drawback"
    },
    "hdfc-regalia-gold": {
        "pros": [
            "Up to 6.25% reward rate on dining/travel/groceries",
            "4 complimentary domestic lounge visits/year",
            "Welcome gift: 2,500 reward points",
            "Low 2% forex markup",
            "100% fee waiver on ₹4L spend",
            "Good reward rate for mid-tier card"
        ],
        "cons": [
            "₹2,500 annual fee (waived at ₹4L spend)",
            "Accelerated rewards capped per category",
            "Rent, fuel, wallet excluded",
            "1% surcharge on rent (MCC 6513)",
            "Minimum salary: ₹1.5L/month",
            "Reward points expire in 2 years"
        ],
        "best_for": "Mid-tier users wanting good rewards without high fee",
        "not_for": "Ultra-premium seekers or low spenders",
        "verdict": "Best mid-tier card with solid all-rounder rewards"
    },
    "hdfc-millennia": {
        "pros": [
            "5% cashback on Amazon, Flipkart, Swiggy, Zomato",
            "2.5% cashback on online spends",
            "1% cashback on offline spends",
            "8 complimentary domestic lounge visits/year",
            "₹1,000 annual fee (waived at ₹1L spend)",
            "Low entry barrier"
        ],
        "cons": [
            "5% cashback capped at ₹1,000/month",
            "No accelerated rewards on travel",
            "3.5% forex markup",
            "Rent, fuel, wallet excluded",
            "Minimum salary: ₹35,000/month",
            "Lower cashback than dedicated cashback cards"
        ],
        "best_for": "Young professionals with moderate online spending",
        "not_for": "High spenders or frequent travelers",
        "verdict": "Good starter premium card with solid cashback"
    },
    "idfc-first-wealth": {
        "pros": [
            "Zero annual fee — completely free",
            "Up to 1.25% reward rate on all spends",
            "4 complimentary domestic lounge visits/year",
            "1 complimentary international lounge visit/year",
            "Low 1.5% forex markup",
            "No minimum spend for fee waiver (no fee!)"
        ],
        "cons": [
            "Lower reward rate than premium cards",
            "Limited transfer partners",
            "Rent, fuel, wallet earn base rate only",
            "IDFC brand less recognized",
            "Lounge access requires minimum spend per quarter",
            "Fewer milestone benefits"
        ],
        "best_for": "Users wanting lounge access without annual fee",
        "not_for": "High reward seekers or international travelers",
        "verdict": "Best free card with lounge access — unbeatable value"
    },
    "kotak-white-reserve": {
        "pros": [
            "3% reward rate on all spends (uncapped)",
            "Unlimited domestic lounge access",
            "4 international lounge visits/year",
            "Low 2% forex markup",
            "No accelerated categories — flat rate simplicity",
            "Milestone bonus: 10,000 points at ₹5L spend"
        ],
        "cons": [
            "₹12,500 annual fee (waived at ₹10L spend)",
            "Rent, fuel, wallet earn base rate only",
            "1% surcharge on rent (MCC 6513)",
            "Minimum salary requirement high",
            "Kotak rewards redemption limited",
            "Card acceptance issues at some merchants"
        ],
        "best_for": "Users wanting flat uncapped rewards",
        "not_for": "Users who can't spend ₹10L/year",
        "verdict": "Simple flat-rate rewards but high fee"
    }
}

def get_card_pros_cons(card_slug: str, card_data: dict = None) -> dict:
    """Summarize only catalogue facts; do not serve stale hand-written claims."""
    d = card_data or {}
    fees = d.get("fees") or d
    annual = fees.get("annual_fee")
    pros, cons = [], []
    if annual == 0:
        pros.append("The catalogue lists no annual fee.")
    elif isinstance(annual, (int, float)):
        cons.append(f"Catalogue annual fee: INR {annual:,.0f}, before applicable taxes.")
    forex = fees.get("forex_markup_percent")
    if isinstance(forex, (int, float)) and forex >= 0:
        (pros if forex < 2 else cons).append(f"Catalogue forex markup: {forex}%; verify issuer terms.")
    else:
        cons.append("Forex markup is unknown.")
    exclusions = d.get("exclusions") or []
    if exclusions:
        cons.append("Recorded exclusions: " + ", ".join(str(x.get("category", "Unknown")) for x in exclusions))
    if d.get("lounges"):
        pros.append("Lounge access rules are recorded; check qualifying spend and airports.")
    return {"pros": pros, "cons": cons, "best_for": "Compare against your actual spending", "not_for": "Unverified eligibility or benefits", "verdict": "Catalogue-based summary; verify current issuer terms.", "source": "catalogue"}
