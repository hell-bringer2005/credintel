"""
Nutrient PDF Service
Handles large PDF documents (50+ pages) with proper chunking and RAG
"""

import os
import io
import json
import re
from typing import Dict, List, Any, Optional
from datetime import datetime
from app.core.config import settings


class NutrientPDFService:
    def __init__(self):
        self.api_key = settings.NUTRIENT_API_KEY
        self._available = None
    
    @property
    def available(self) -> bool:
        if self._available is None:
            self._available = bool(self.api_key)
        return self._available
    
    def extract_text_from_pdf(self, content: bytes) -> str:
        """
        Extract text from PDF using Nutrient API
        Handles large documents (50+ pages) efficiently
        """
        if self.available:
            return self._extract_with_nutrient(content)
        else:
            # Fallback to PyMuPDF
            return self._extract_with_pymupdf(content)
    
    def _extract_with_nutrient(self, content: bytes) -> str:
        """Use Nutrient API for PDF text extraction"""
        try:
            import requests
            
            url = "https://api.nutrient.io/v1/pdf/extract"
            headers = {
                "Authorization": f"Bearer {self.api_key}"
            }
            files = {
                "file": ("document.pdf", content, "application/pdf")
            }
            
            response = requests.post(url, headers=headers, files=files, timeout=120)
            
            if response.status_code == 200:
                data = response.json()
                return data.get("text", "")
            else:
                print(f"Nutrient API error: {response.status_code} - {response.text[:200]}")
                return self._extract_with_pymupdf(content)
        except Exception as e:
            print(f"Nutrient API error: {e}")
            return self._extract_with_pymupdf(content)
    
    def _extract_with_pymupdf(self, content: bytes) -> str:
        """Fallback: Use PyMuPDF for text extraction"""
        try:
            import fitz
            doc = fitz.open(stream=content, filetype="pdf")
            text = ""
            for page in doc:
                text += page.get_text("text") + "\n\n"
            doc.close()
            return text
        except Exception as e:
            print(f"PyMuPDF error: {e}")
            return ""
    
    def chunk_text(self, text: str, chunk_size: int = 3000, overlap: int = 200) -> List[Dict[str, Any]]:
        """
        Split text into overlapping chunks for RAG
        Each chunk is ~3000 chars with 200 char overlap
        """
        chunks = []
        start = 0
        chunk_id = 0
        
        while start < len(text):
            end = start + chunk_size
            chunk_text = text[start:end]
            
            chunks.append({
                "id": chunk_id,
                "text": chunk_text,
                "start_char": start,
                "end_char": end,
                "length": len(chunk_text)
            })
            
            chunk_id += 1
            start = end - overlap  # Overlap for context continuity
        
        return chunks
    
    def find_relevant_chunks(self, query: str, chunks: List[Dict[str, Any]], top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Find most relevant chunks for a query using keyword matching
        Returns top_k most relevant chunks
        """
        query_words = set(query.lower().split())
        scored_chunks = []
        
        for chunk in chunks:
            chunk_text = chunk["text"].lower()
            # Score based on word overlap
            score = sum(1 for word in query_words if word in chunk_text)
            # Boost score for exact phrase matches
            if query.lower() in chunk_text:
                score += 10
            scored_chunks.append((score, chunk))
        
        # Sort by score descending
        scored_chunks.sort(key=lambda x: x[0], reverse=True)
        
        # Return top_k chunks
        return [chunk for score, chunk in scored_chunks[:top_k]]
    
    def build_rag_context(self, query: str, chunks: List[Dict[str, Any]], max_chars: int = 8000) -> str:
        """
        Build context string from relevant chunks for RAG
        Stops when max_chars is reached
        """
        relevant = self.find_relevant_chunks(query, chunks)
        
        context = ""
        for chunk in relevant:
            chunk_text = chunk["text"]
            if len(context) + len(chunk_text) > max_chars:
                break
            context += f"\n--- Chunk {chunk['id']} ---\n{chunk_text}\n"
        
        return context


# Singleton instance
nutrient_service = NutrientPDFService()
