import json
import re

from django.conf import settings
from django.db.models import Q

from needs.models import Need

SEARCH_FIELDS = ("title", "description", "source_text", "location_name", "district", "upazila", "category", "unit")
CATEGORY_WORDS = {
    "rescue": ("rescue", "রেসকিউ", "উদ্ধার"),
    "food": ("food", "খাবার", "খাদ্য", "চাল", "ডাল", "রান্না"),
    "water": ("water", "পানি", "জল", "বিশুদ্ধ পানি"),
    "medicine": ("medicine", "medical", "health", "ওষুধ", "চিকিৎসা", "স্বাস্থ্য"),
    "shelter": ("shelter", "আশ্রয়", "ঘর", "বাসস্থান"),
    "clothing": ("clothing", "কাপড়", "জামা"),
}
STOP_WORDS = {"need", "needs", "help", "for", "in", "at", "the", "and", "family", "families", "poribar", "poribarer", "একটু", "লাগবে", "দরকার", "জন্য", "এ", "তে", "এর", "পরিবার", "পরিবারের"}


def _local_intent(query):
    lowered = query.casefold()
    category = next((key for key, words in CATEGORY_WORDS.items() if any(word in lowered for word in words)), "")
    districts = Need.objects.values_list("district", flat=True).distinct()
    district = next((name for name in districts if name.casefold() in lowered), "")
    urgency = "critical" if any(word in lowered for word in ("critical", "জরুরি", "একদম জরুরি")) else "high" if any(word in lowered for word in ("urgent", "জরুরি", "তাড়াতাড়ি")) else ""
    quantity_match = re.search(r"\b(\d{1,7})\b", query)
    quantity = int(quantity_match.group(1)) if quantity_match else 0
    words = [word for word in re.findall(r"[\w\u0980-\u09FF]+", query.casefold()) if word not in STOP_WORDS and len(word) > 1]
    words = [word for word in words if not word.isdigit() and not any(word in aliases for aliases in CATEGORY_WORDS.values()) and word != district.casefold()]
    return {"keywords": words, "category": category, "district": district, "urgency": urgency, "quantity": quantity}


def _gemini_intent(query):
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    schema = {
        "type": "OBJECT",
        "properties": {
            "keywords": {"type": "ARRAY", "items": {"type": "STRING"}},
            "category": {"type": "STRING", "enum": ["", "food", "water", "medicine", "shelter", "rescue", "clothing", "other"]},
            "district": {"type": "STRING"},
            "urgency": {"type": "STRING", "enum": ["", "low", "normal", "high", "critical"]},
            "quantity": {"type": "INTEGER"},
        },
        "required": ["keywords", "category", "district", "urgency", "quantity"],
    }
    prompt = (
        "Parse this community relief search into JSON filters. Preserve Bangla place and item names. "
        "Do not invent a district. Use only one category from food, water, medicine, shelter, rescue, clothing, other, or empty. "
        "Keywords should be short searchable item/place phrases. Use quantity 0 when absent. Search text: " + query
    )
    response = client.models.generate_content(
        model=settings.GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=schema, temperature=0),
    )
    return json.loads(response.text)


def search_needs(query):
    queryset = Need.objects.select_related("created_by").prefetch_related("media", "interests", "comments").all()
    if not query:
        return queryset, "local", {}

    mode = "local"
    intent = _local_intent(query)
    if settings.GEMINI_API_KEY:
        try:
            intent = _gemini_intent(query)
            mode = "gemini"
        except Exception:
            # Keep the feed usable if the provider is unavailable or the key is missing/invalid.
            mode = "local-fallback"

    category = intent.get("category")
    if category and category in dict(Need.Category.choices):
        queryset = queryset.filter(category=category)
    district = (intent.get("district") or "").strip()
    if district:
        queryset = queryset.filter(district__icontains=district)
    urgency = intent.get("urgency")
    if urgency in dict(Need.Urgency.choices):
        queryset = queryset.filter(urgency=urgency)
    quantity = intent.get("quantity", 0)
    if isinstance(quantity, int) and 0 < quantity < 10_000_000:
        queryset = queryset.filter(quantity__gte=quantity)

    keywords = intent.get("keywords") or []
    if isinstance(keywords, str):
        keywords = [keywords]
    for keyword in keywords[:6]:
        keyword = str(keyword).strip()
        if not keyword:
            continue
        condition = Q()
        for field in SEARCH_FIELDS:
            condition |= Q(**{f"{field}__icontains": keyword})
        queryset = queryset.filter(condition)
    return queryset, mode, intent
