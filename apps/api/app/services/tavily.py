"""
Tavily Search Service
Provides live web search for offers, card info, and policy data
"""

import os
import json
import re
from typing import Dict, List, Any, Optional
from datetime import datetime
from app.core.config import settings
from app.services.gemini import gemini_service


class TavilyService:
    def __init__(self):
        self.api_key = settings.TAVILY_API_KEY
        self._available = None
    
    @property
    def available(self) -> bool:
        if self._available is None:
            self._available = bool(self.api_key)
        return self._available
    
    def _call_tavily(self, query: str, search_depth: str = "basic") -> Optional[Dict]:
        """Make API call to Tavily"""
        if not self.available:
            return None
        
        try:
            from tavily import TavilyClient
            client = TavilyClient(api_key=self.api_key)
            response = client.search(
                query=query,
                search_depth=search_depth,
                max_results=5,
                include_answer=True,
                timeout=20
            )
            return response
        except Exception as e:
            print("Tavily request failed")
            return None
    
    def search_card_offers(self, card_name: str) -> List[Dict[str, Any]]:
        """Search live offers. Returns an empty list when Tavily is unavailable."""
        if not self.available:
            return []
        query = f"{card_name} credit card offers discounts 2026 India"
        result = self._call_tavily(query)
        if not result:
            return []
        offers = []
        for item in result.get("results", []):
            offers.append({
                "merchant": self._extract_merchant(item.get("title", "")),
                "offer": item.get("content", "")[:400],
                "url": item.get("url", ""),
                "source": "tavily",
                "live": False,
                "verified": False,
            })
        return offers

    def search_card_offers_with_fallback(self, card_name: str) -> tuple[List[Dict[str, Any]], str]:
        """Tavily -> Gemini -> local seed fallback."""
        if self.available:
            offers = self.search_card_offers(card_name)
            if offers:
                return offers, "tavily"
        return self._load_local_offers(card_name), "local_seed"

    def _load_local_offers(self, card_name: str) -> List[Dict[str, Any]]:
        root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../../.."))
        path = os.path.join(root, "data", "reference", "offers_india.json")
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            offers = data.get("offers", data if isinstance(data, list) else [])
            return [{**o, "source": "local_seed", "live": False, "verified": False, "url": o.get("source_url", "")} for o in offers if o.get("issuer", "").split()[0].lower() in card_name.lower().split() and o.get("valid_till", "") >= datetime.now().date().isoformat()]
        except Exception:
            return []

    def search_card_info(self, card_name: str) -> Dict[str, Any]:
        """Search for current card information"""
        query = f"{card_name} credit card fees rewards benefits 2026"
        result = self._call_tavily(query, search_depth="advanced")
        
        if not result:
            return {}
        
        # Compile all search results into context
        context = ""
        for item in result.get("results", []):
            context += f"\n{item.get('title', '')}\n{item.get('content', '')}\n"
        
        return {
            "card_name": card_name,
            "context": context[:10000],
            "sources": [item.get("url", "") for item in result.get("results", [])],
            "answer": result.get("answer", "")
        }
    
    def search_lounges(self, city: str, card_name: str) -> List[Dict[str, Any]]:
        """Search for lounge access in a specific city"""
        query = f"{card_name} airport lounge access {city} 2026"
        result = self._call_tavily(query)
        
        if not result:
            return []
        
        lounges = []
        for item in result.get("results", []):
            lounges.append({
                "name": item.get("title", ""),
                "details": item.get("content", "")[:300],
                "url": item.get("url", ""),
                "source": "tavily"
            })
        
        return lounges
    
    def search_policy_update(self, card_name: str) -> Dict[str, Any]:
        """Search for recent policy changes"""
        query = f"{card_name} credit card policy changes fees update 2026"
        result = self._call_tavily(query)
        
        if not result:
            return {}
        
        updates = []
        for item in result.get("results", []):
            updates.append({
                "title": item.get("title", ""),
                "content": item.get("content", "")[:500],
                "url": item.get("url", ""),
                "date": item.get("published_date", "")
            })
        
        return {
            "card_name": card_name,
            "updates": updates,
            "last_checked": datetime.now().isoformat()
        }
    
    def _extract_merchant(self, title: str) -> str:
        """Extract merchant name from title"""
        # Simple extraction - can be improved
        words = title.split()
        if len(words) > 3:
            return " ".join(words[:3])
        return title


# Singleton instance
tavily_service = TavilyService()
