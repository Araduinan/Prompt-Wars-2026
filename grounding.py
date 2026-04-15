import os
import json
from typing import Dict, List

import vertexai
from vertexai.generative_models import (
    GenerationConfig,
    GenerativeModel,
    Tool,
    grounding,
)


def _init_vertex() -> None:
    project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
    location = os.getenv("GOOGLE_CLOUD_LOCATION")
    credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

    if not project_id or not location:
        raise ValueError(
            "GOOGLE_CLOUD_PROJECT and GOOGLE_CLOUD_LOCATION must be set."
        )

    # If a service-account file path is provided, use it. Otherwise rely on ADC
    # (Cloud Run default service account / workload identity).
    if credentials_path:
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = credentials_path
    vertexai.init(project=project_id, location=location)


def _safe_json_parse(text: str) -> Dict:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}


def _fallback_analysis(steps: List[Dict]) -> Dict:
    analyzed = []
    for step in steps:
        analyzed.append(
            {
                "instruction": step["instruction"],
                "polyline": step["polyline"],
                "safety_score": 50,
                "is_grounded": False,
                "grounded_reasons": [
                    "Grounding model unavailable; fallback score applied."
                ],
                "grounding_metadata": "Fallback assessment.",
            }
        )
    return {"segments": analyzed}


def analyze_safety(steps: List[Dict]) -> Dict:
    _init_vertex()

    model = GenerativeModel("gemini-3-flash")
    search_tool = Tool.from_google_search_retrieval(
        grounding.GoogleSearchRetrieval()
    )

    prompt = f"""
You are evaluating walking safety for Bengaluru at 10 PM.
Given route steps, score each step 0-100 and explain whether the segment is likely:
1) well-lit by streetlights
2) active with open shops/pharmacies
3) has pedestrian activity

Return STRICT JSON in this shape:
{{
  "segments": [
    {{
      "instruction": "text",
      "polyline": "encoded polyline",
      "safety_score": 0,
      "is_grounded": true,
      "grounded_reasons": ["reason1", "reason2"],
      "grounding_metadata": "short evidence summary"
    }}
  ],
  "actionable_insight": "one practical recommendation"
}}

Steps:
{json.dumps(steps)}
"""

    generation_config = GenerationConfig(
        temperature=0.2,
        max_output_tokens=900,
    )

    try:
        response = model.generate_content(
            [prompt],
            tools=[search_tool],
            generation_config=generation_config,
        )
        parsed = _safe_json_parse((response.text or "").strip())
        if not parsed or "segments" not in parsed:
            return _fallback_analysis(steps)
        return parsed
    except Exception:
        return _fallback_analysis(steps)
