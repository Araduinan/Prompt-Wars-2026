import os
from typing import Dict, List

import requests


def _to_bengaluru(query: str) -> str:
    lower = query.lower()
    if "bengaluru" in lower or "bangalore" in lower:
        return query
    return f"{query}, Bengaluru, India"


def _maps_key() -> str:
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GOOGLE_API_KEY is missing in .env.")
    return api_key


def get_walking_route(origin: str, destination: str) -> Dict:
    from_query = _to_bengaluru(origin.strip())
    to_query = _to_bengaluru(destination.strip())

    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": _maps_key(),
        "X-Goog-FieldMask": (
            "routes.legs.steps.navigationInstruction.instructions,"
            "routes.legs.steps.polyline.encodedPolyline,"
            "routes.legs.distanceMeters,routes.legs.duration,"
            "routes.polyline.encodedPolyline"
        ),
    }
    body = {
        "origin": {"address": from_query},
        "destination": {"address": to_query},
        "travelMode": "WALK",
        "languageCode": "en-US",
    }

    response = requests.post(
        "https://routes.googleapis.com/directions/v2:computeRoutes",
        headers=headers,
        json=body,
        timeout=20,
    )
    if response.status_code != 200:
        raise ValueError(
            f"Routes API error ({response.status_code}): {response.text}"
        )

    payload = response.json()
    routes = payload.get("routes", [])
    if not routes:
        raise ValueError("No walking route found in Bengaluru for the provided inputs.")

    route = routes[0]
    legs: List[Dict] = route.get("legs", [])
    if not legs:
        raise ValueError("Routes API returned a route with no legs.")

    first_leg = legs[0]
    step_items = []
    for step in first_leg.get("steps", []):
        instruction = (
            step.get("navigationInstruction", {}).get("instructions", "") or "Walk ahead"
        )
        step_items.append(
            {
                "instruction": instruction,
                "polyline": step.get("polyline", {}).get("encodedPolyline", ""),
                "distance_text": str(step.get("distanceMeters", "")),
                "duration_text": str(step.get("staticDuration", step.get("duration", ""))),
            }
        )

    if not step_items:
        raise ValueError("Routes API returned no navigable walking steps.")

    return {
        "overview_polyline": route.get("polyline", {}).get("encodedPolyline", ""),
        "distance_text": str(first_leg.get("distanceMeters", "")),
        "duration_text": str(first_leg.get("duration", "")),
        "start_address": from_query,
        "end_address": to_query,
        "steps": step_items,
    }
