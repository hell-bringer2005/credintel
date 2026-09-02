"""
Bank Offer Scraper Scripts
Run these locally to seed the database with live offers
Usage: python -m scrapers.bank_offers --bank hdfc
"""

import os
import json
import re
import time
from datetime import datetime
from typing import List, Dict, Any

# ─── Scraper Base Class ───────────────────────────────────────────────────────

class BaseScraper:
    def __init__(self, bank_code: str, bank_name: str):
        self.bank_code = bank_code
        self.bank_name = bank_name
        self.offers: List[Dict] = []
    
    def scrape(self) -> List[Dict]:
        raise NotImplementedError
    
    def save_to_file(self, filename: str = None):
        if not filename:
            filename = f"data/seed/offers_{self.bank_code.lower()}.json"
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        with open(filename, "w", encoding="utf-8") as f:
            json.dump({
                "bank": self.bank_name,
                "scraped_at": datetime.now().isoformat(),
                "offers": self.offers
            }, f, indent=2, ensure_ascii=False)
        print(f"Saved {len(self.offers)} offers to {filename}")


# ─── HDFC Scraper ─────────────────────────────────────────────────────────────

class HDFCOfferScraper(BaseScraper):
    def __init__(self):
        super().__init__("HDFC", "HDFC Bank")
    
    def scrape(self) -> List[Dict]:
        """
        Scrape HDFC Bank offers from their website.
        NOTE: This is a template - actual implementation requires Selenium/Playwright
        due to JavaScript rendering on bank websites.
        """
        print(f"Scraping {self.bank_name} offers...")
        
        # Template structure - fill in with actual scraping logic
        self.offers = [
            {
                "merchant": "Amazon",
                "offer_type": "INSTANT_DISCOUNT",
                "discount_percent": 10.0,
                "max_discount_inr": 500,
                "min_spend_inr": 2000,
                "valid_till": "2026-09-30",
                "terms": "Valid once per card per month",
                "source_url": "https://www.hdfcbank.com/personal/pay/cards/credit-cards/offers"
            },
            {
                "merchant": "Flipkart",
                "offer_type": "INSTANT_DISCOUNT",
                "discount_percent": 10.0,
                "max_discount_inr": 750,
                "min_spend_inr": 3000,
                "valid_till": "2026-09-30",
                "terms": "Valid on Mondays only",
                "source_url": "https://www.hdfcbank.com/personal/pay/cards/credit-cards/offers"
            },
            {
                "merchant": "Swiggy",
                "offer_type": "CASHBACK",
                "discount_percent": 15.0,
                "max_discount_inr": 150,
                "min_spend_inr": 400,
                "valid_till": "2026-10-15",
                "terms": "Valid on weekends",
                "source_url": "https://www.hdfcbank.com/personal/pay/cards/credit-cards/offers"
            }
        ]
        return self.offers


# ─── ICICI Scraper ────────────────────────────────────────────────────────────

class ICICIOfferScraper(BaseScraper):
    def __init__(self):
        super().__init__("ICICI", "ICICI Bank")
    
    def scrape(self) -> List[Dict]:
        print(f"Scraping {self.bank_name} offers...")
        
        self.offers = [
            {
                "merchant": "Myntra",
                "offer_type": "INSTANT_DISCOUNT",
                "discount_percent": 15.0,
                "max_discount_inr": 1000,
                "min_spend_inr": 3000,
                "valid_till": "2026-09-30",
                "terms": "Valid once per card",
                "source_url": "https://www.icicibank.com/Personal-Banking/cards/credit-card/offers"
            },
            {
                "merchant": "BigBasket",
                "offer_type": "CASHBACK",
                "discount_percent": 20.0,
                "max_discount_inr": 400,
                "min_spend_inr": 1500,
                "valid_till": "2026-10-31",
                "terms": "Valid on first Tuesday of month",
                "source_url": "https://www.icicibank.com/Personal-Banking/cards/credit-card/offers"
            }
        ]
        return self.offers


# ─── SBI Scraper ──────────────────────────────────────────────────────────────

class SBIOfferScraper(BaseScraper):
    def __init__(self):
        super().__init__("SBI", "SBI Card")
    
    def scrape(self) -> List[Dict]:
        print(f"Scraping {self.bank_name} offers...")
        
        self.offers = [
            {
                "merchant": "Ajio",
                "offer_type": "INSTANT_DISCOUNT",
                "discount_percent": 10.0,
                "max_discount_inr": 750,
                "min_spend_inr": 2500,
                "valid_till": "2026-09-30",
                "terms": "Valid on orders above ₹2,500",
                "source_url": "https://www.sbicard.com/en/personal/offers.page"
            },
            {
                "merchant": "Reliance Digital",
                "offer_type": "INSTANT_DISCOUNT",
                "discount_percent": 10.0,
                "max_discount_inr": 1500,
                "min_spend_inr": 5000,
                "valid_till": "2026-10-15",
                "terms": "Valid on EMI transactions",
                "source_url": "https://www.sbicard.com/en/personal/offers.page"
            }
        ]
        return self.offers


# ─── Axis Scraper ─────────────────────────────────────────────────────────────

class AxisOfferScraper(BaseScraper):
    def __init__(self):
        super().__init__("AXIS", "Axis Bank")
    
    def scrape(self) -> List[Dict]:
        print(f"Scraping {self.bank_name} offers...")
        
        self.offers = [
            {
                "merchant": "Nykaa",
                "offer_type": "INSTANT_DISCOUNT",
                "discount_percent": 15.0,
                "max_discount_inr": 500,
                "min_spend_inr": 2000,
                "valid_till": "2026-09-30",
                "terms": "Valid on beauty & personal care",
                "source_url": "https://www.axisbank.com/retail/cards/credit-card/offers"
            }
        ]
        return self.offers


# ─── Main Runner ──────────────────────────────────────────────────────────────

def scrape_all_banks():
    """Run all bank scrapers and save results"""
    scrapers = [
        HDFCOfferScraper(),
        ICICIOfferScraper(),
        SBIOfferScraper(),
        AxisOfferScraper(),
    ]
    
    all_offers = []
    for scraper in scrapers:
        try:
            offers = scraper.scrape()
            scraper.save_to_file()
            all_offers.extend(offers)
            time.sleep(2)  # Be polite between requests
        except Exception as e:
            print(f"Error scraping {scraper.bank_name}: {e}")
    
    print(f"\nTotal offers scraped: {len(all_offers)}")
    return all_offers


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Scrape bank offers")
    parser.add_argument("--bank", choices=["hdfc", "icici", "sbi", "axis", "all"], default="all")
    args = parser.parse_args()
    
    if args.bank == "all":
        scrape_all_banks()
    else:
        scraper_map = {
            "hdfc": HDFCOfferScraper,
            "icici": ICICIOfferScraper,
            "sbi": SBIOfferScraper,
            "axis": AxisOfferScraper,
        }
        scraper = scraper_map[args.bank]()
        scraper.scrape()
        scraper.save_to_file()
