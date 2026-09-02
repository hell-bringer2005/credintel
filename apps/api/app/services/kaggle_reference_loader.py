"""
Kaggle Reference Dataset Loader Service
Ingests and analyzes Kaggle 'Credit Card Spending Habits in India' reference dataset
to build category spend profiles, tier distribution benchmarks, and recommendation test profiles.
"""

import csv
import os
from typing import Dict, List, Any
from pathlib import Path


class KaggleReferenceLoader:
    def __init__(self, csv_path: str = None):
        if csv_path is None:
            # Look up path relative to project root
            root_dir = Path(__file__).resolve().parents[4]
            csv_path = str(root_dir / "data" / "reference" / "kaggle_indian_credit_card_spending.csv")
            if not os.path.exists(csv_path):
                # Fallback to local cwd relative path
                csv_path = "data/reference/kaggle_indian_credit_card_spending.csv"
        self.csv_path = csv_path

    def load_raw_data(self) -> List[Dict[str, Any]]:
        """Loads all transaction rows from the CSV."""
        if not os.path.exists(self.csv_path):
            raise FileNotFoundError(f"Kaggle reference CSV not found at {self.csv_path}")

        records = []
        with open(self.csv_path, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                records.append({
                    "index": int(row.get("index", 0)),
                    "city": row.get("City", "").replace(", India", "").strip(),
                    "date": row.get("Date", "").strip(),
                    "card_type": row.get("Card Type", "").strip(),
                    "exp_type": row.get("Exp Type", "").strip(),
                    "gender": row.get("Gender", "").strip(),
                    "amount": float(row.get("Amount", 0.0))
                })
        return records

    def generate_spending_profile_benchmarks(self) -> Dict[str, Any]:
        """Calculates spending distribution percentages by expense type and card tier."""
        records = self.load_raw_data()
        
        category_totals: Dict[str, float] = {}
        tier_totals: Dict[str, float] = {}
        city_totals: Dict[str, float] = {}
        total_volume = 0.0

        for r in records:
            amt = r["amount"]
            cat = r["exp_type"]
            tier = r["card_type"]
            city = r["city"]

            category_totals[cat] = category_totals.get(cat, 0.0) + amt
            tier_totals[tier] = tier_totals.get(tier, 0.0) + amt
            city_totals[city] = city_totals.get(city, 0.0) + amt
            total_volume += amt

        # Calculate percentage allocations
        category_shares = {cat: round((val / total_volume) * 100, 2) for cat, val in category_totals.items()}
        tier_shares = {t: round((val / total_volume) * 100, 2) for t, val in tier_totals.items()}
        
        return {
            "total_records": len(records),
            "total_transaction_volume_inr": total_volume,
            "avg_transaction_amount_inr": round(total_volume / len(records), 2) if records else 0.0,
            "expense_type_shares": category_shares,
            "card_tier_shares": tier_shares,
            "top_cities_by_volume": sorted(city_totals.items(), key=lambda x: x[1], reverse=True)[:10]
        }

    def get_sample_spending_profiles(self) -> List[Dict[str, Any]]:
        """Returns normalized sample user spend profiles based on Kaggle data clusters."""
        return [
            {
                "profile_name": "High Velocity Bill Pay & Foodie",
                "monthly_income_inr": 150000,
                "annual_fee_tolerance_inr": 5000,
                "spending_breakdown_inr": {
                    "Bills": 40000,
                    "Food": 25000,
                    "Entertainment": 10000,
                    "Grocery": 15000,
                    "Fuel": 5000,
                    "Travel": 20000
                }
            },
            {
                "profile_name": "Urban Travel & Lifestyle Spender",
                "monthly_income_inr": 300000,
                "annual_fee_tolerance_inr": 15000,
                "spending_breakdown_inr": {
                    "Bills": 50000,
                    "Food": 30000,
                    "Travel": 60000,
                    "Shopping": 40000,
                    "Rent": 35000
                }
            },
            {
                "profile_name": "Value Seekers (Entry / Mid Tier)",
                "monthly_income_inr": 60000,
                "annual_fee_tolerance_inr": 1000,
                "spending_breakdown_inr": {
                    "Bills": 15000,
                    "Grocery": 12000,
                    "Fuel": 4000,
                    "Food": 8000,
                    "Shopping": 6000
                }
            }
        ]


if __name__ == "__main__":
    loader = KaggleReferenceLoader()
    summary = loader.generate_spending_profile_benchmarks()
    print("=== Kaggle Reference Dataset Analytics ===")
    print(f"Total Transactions Parsed: {summary['total_records']}")
    print(f"Total Volume (INR): INR {summary['total_transaction_volume_inr']:,.2f}")
    print(f"Average Transaction: INR {summary['avg_transaction_amount_inr']:,.2f}")
    print("Expense Category Allocation:", summary['expense_type_shares'])
    print("Card Tier Distribution:", summary['card_tier_shares'])
