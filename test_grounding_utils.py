import grounding


def test_safe_json_parse_with_code_fence():
    text = """```json
{"segments":[{"instruction":"Walk","polyline":"abc","safety_score":82,"is_grounded":true,"grounded_reasons":["lit street"],"grounding_metadata":"evidence"}]}
```"""
    parsed = grounding._safe_json_parse(text)
    assert "segments" in parsed
    assert parsed["segments"][0]["safety_score"] == 82


def test_normalize_analysis_clamps_score_and_defaults():
    steps = [{"instruction": "Walk ahead", "polyline": "xyz"}]
    parsed = {
        "segments": [
            {
                "instruction": "Walk ahead",
                "polyline": "xyz",
                "safety_score": 200,
                "is_grounded": True,
                "grounded_reasons": [],
                "grounding_metadata": "data",
            }
        ]
    }
    normalized = grounding._normalize_analysis(parsed, steps)
    assert normalized["segments"][0]["safety_score"] == 100
    assert normalized["segments"][0]["grounded_reasons"]
