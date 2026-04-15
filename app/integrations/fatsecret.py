import hashlib
import time
import urllib.parse
from dataclasses import dataclass
from typing import Optional
import httpx
from app.config import settings


@dataclass
class FatSecretFood:
    food_id: str
    name: str
    calories: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fiber_g: float
    sodium_mg: float


@dataclass
class FatSecretMeal:
    food_id: str
    name: str
    meal_type: str
    serving_units: float
    calories: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fiber_g: float
    sodium_mg: float


async def _make_fatsecret_request(
    method: str,
    params: dict,
    api_key: str,
    shared_secret: str,
) -> dict:
    """Make an authenticated request to the FatSecret API."""
    nonce = str(int(time.time() * 1000))
    timestamp = str(int(time.time()))

    all_params = {
        "method": method,
        "oauth_consumer_key": api_key,
        "oauth_nonce": nonce,
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": timestamp,
        "oauth_version": "1.0",
        "format": "json",
        **params,
    }

    # Build base string for signature
    sorted_params = sorted(all_params.items())
    encoded_params = urllib.parse.urlencode(sorted_params)
    base_string = f"GET&{urllib.parse.quote('https://platform.fatsecret.com/rest/server.api', safe='')}&{urllib.parse.quote(encoded_params, safe='')}"
    signature = hashlib.sha256(
        (urllib.parse.quote(shared_secret, safe='') + "&" + urllib.parse.quote('', safe='')).encode()
    ).hexdigest()

    final_params = {**all_params, "oauth_signature": signature}

    url = "https://platform.fatsecret.com/rest/server.api"
    async with httpx.AsyncClient() as client:
        response = await client.get(url, params=final_params)
        response.raise_for_status()
        return response.json()


async def search_food(query: str) -> list[FatSecretFood]:
    """Search food by name using FatSecret API."""
    if not settings.fatsecret_api_key or not settings.fatsecret_shared_secret:
        raise ValueError("FatSecret credentials not configured. Set FATSECRET_API_KEY and FATSECRET_SHARED_SECRET in .env")

    data = await _make_fatsecret_request(
        method="foods.search",
        params={"search_expression": query},
        api_key=settings.fatsecret_api_key,
        shared_secret=settings.fatsecret_shared_secret,
    )

    foods = []
    for item in data.get("foods", {}).get("food", []):
        foods.append(FatSecretFood(
            food_id=str(item.get("food_id", "")),
            name=item.get("food_name", ""),
            calories=float(item.get("calories", 0) or 0),
            protein_g=float(item.get("protein", 0) or 0),
            carbs_g=float(item.get("carbohydrate", 0) or 0),
            fat_g=float(item.get("fat", 0) or 0),
            fiber_g=float(item.get("fiber", 0) or 0),
            sodium_mg=float(item.get("sodium", 0) or 0),
        ))
    return foods


async def get_food_details(food_id: str) -> Optional[FatSecretFood]:
    """Get detailed nutrition info for a specific food ID."""
    if not settings.fatsecret_api_key or not settings.fatsecret_shared_secret:
        raise ValueError("FatSecret credentials not configured.")

    try:
        data = await _make_fatsecret_request(
            method="food.get",
            params={"food_id": food_id},
            api_key=settings.fatsecret_api_key,
            shared_secret=settings.fatsecret_shared_secret,
        )

        food = data.get("food", {})
        servings = food.get("servings", {}).get("serving", [])
        if isinstance(servings, dict):
            servings = [servings]
        serving = servings[0] if servings else {}

        return FatSecretFood(
            food_id=str(food.get("food_id", "")),
            name=food.get("food_name", ""),
            calories=float(serving.get("calories", 0) or 0),
            protein_g=float(serving.get("protein", 0) or 0),
            carbs_g=float(serving.get("carbohydrate", 0) or 0),
            fat_g=float(serving.get("fat", 0) or 0),
            fiber_g=float(serving.get("fiber", 0) or 0),
            sodium_mg=float(serving.get("sodium", 0) or 0),
        )
    except Exception:
        return None
