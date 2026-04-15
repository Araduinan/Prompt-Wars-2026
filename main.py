import os
import hashlib
import logging
from fastapi import FastAPI, HTTPException
from dotenv import load_dotenv
from schemas import RouteRequest, RouteResponse
from grounding import analyze_safety
from routes import get_walking_route

load_dotenv()
logger = logging.getLogger("belaku.api")

app = FastAPI(title="Belaku: Bengaluru Safety Navigator")

@app.get("/")
def health_check():
    return {"status": "active", "city": "Bengaluru", "engine": "Grounding Lite"}

@app.post("/navigate", response_model=RouteResponse)
async def get_safe_route(request: RouteRequest):
    try:
        route_data = get_walking_route(request.origin, request.destination)
        analysis = analyze_safety(route_data["steps"])

        segments = analysis.get("segments", [])
        if not segments:
            raise ValueError("No segments returned from safety analysis.")

        total_score = int(
            sum(int(seg.get("safety_score", 0)) for seg in segments) / len(segments)
        )
        all_reasons = []
        for seg in segments:
            all_reasons.extend(seg.get("grounded_reasons", []))
        unique_reasons = list(dict.fromkeys(all_reasons))[:8]

        route_seed = f"{request.origin}|{request.destination}|{route_data.get('duration_text', '')}"
        route_id = "blr_" + hashlib.md5(route_seed.encode("utf-8")).hexdigest()[:10]

        action_hint = analysis.get(
            "actionable_insight",
            (
                f"Estimated walk time is {route_data.get('duration_text', 'unknown')}. "
                "Prefer segments with active shops and public activity."
            ),
        )

        return {
            "route_id": route_id,
            "total_safety_score": total_score,
            "segments": segments,
            "grounded_reasons": unique_reasons,
            "actionable_insight": action_hint,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Unexpected error during route safety evaluation: %s", e)
        raise HTTPException(
            status_code=500,
            detail="Internal error while evaluating route safety.",
        )