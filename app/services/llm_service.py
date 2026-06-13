"""
LLM Summary Service - Groq integration.
Generates natural-language inventory health summaries once per day.
Cache lives in memory - resets on server restart.
Next iteration: persist cache to DB for restart survival.
"""

from datetime import datetime
from groq import Groq
from app.core.config import settings

# ─────── In-memory cache ────────────────────────────
_cache: dict = {
    "summary": None,
    "generated": None,
}

def _cache_is_valid() -> bool:
    if not _cache["summary"] or not _cache["generated"]:
        return False
    hours_elapsed = (datetime.utcnow() - _cache["generated"]).total_seconds() / 3600
    return hours_elapsed < settings.LLM_CACHE_TTL_HOURS

def _build_prompt(inventory: dict, restock: dict) -> str:
    top_3 = inventory["machines"][:3]
    top_names = ", ".join(m["name"] for m in top_3)
    urgent = restock["urgent_count"]
    total_restock = restock["total_recommendations"]
    
    return f"""
You are an inventory analyst for Hari Chand Anand & Co., a garment machinery dealer.

Current inventory snapshot:
- Total machines tracked: {inventory['total_machines']}
- Total units sold to date: {inventory['total_units_sold']}
- Total revenue: ₹{inventory['total_revenue']:,.0f}
- Top selling machines: {top_names}
- Restock recommendations: {total_restock} machines need and restocking
- Urgent restocks: {urgent}

Write a concise, professional 3-4 sentence inventory health summary for the operations manager.
Focus on what needs immediate attention and what's performing well.
Be direct and actionable. No bullet points - flowing paragraph only.
""".strip()

def get_inventory_summary(inventory: dict, restock: dict) -> str:
    if _cache_is_valid():
        return _cache["summary"]
    
    if not settings.GROQ_API_KEY:
        return "LLM summary unavailable - GROQ_API_KEY not configured."
    
    try:
        client = Groq(api_key=settings.GROQ_API_KEY)
        prompt = _build_prompt(inventory, restock)
        
        response = client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=200,
            temperature=0.7,
        )
        
        summary = response.choices[0].message.content.strip()
        
        # store in cache
        _cache["summary"] = summary
        _cache["generated"] = datetime.utcnow()
        
        return summary
    
    except Exception as e:
        return f"Summary generation failed: {str(e)}"