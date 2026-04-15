from fastapi.testclient import TestClient

import main


client = TestClient(main.app)


def test_navigate_success(monkeypatch):
    def fake_route(_origin, _destination):
        return {
            "duration_text": "1200s",
            "steps": [
                {"instruction": "Walk north", "polyline": "abcd"},
                {"instruction": "Turn right", "polyline": "efgh"},
            ],
        }

    def fake_analysis(_steps):
        return {
            "segments": [
                {
                    "instruction": "Walk north",
                    "polyline": "abcd",
                    "safety_score": 80,
                    "is_grounded": True,
                    "grounded_reasons": ["Well-lit main road"],
                    "grounding_metadata": "Shops open nearby",
                },
                {
                    "instruction": "Turn right",
                    "polyline": "efgh",
                    "safety_score": 60,
                    "is_grounded": True,
                    "grounded_reasons": ["Moderate pedestrian movement"],
                    "grounding_metadata": "Some activity visible",
                },
            ],
            "actionable_insight": "Take the better lit turn.",
        }

    monkeypatch.setattr(main, "get_walking_route", fake_route)
    monkeypatch.setattr(main, "analyze_safety", fake_analysis)

    response = client.post(
        "/navigate",
        json={
            "origin": "MG Road",
            "destination": "Indiranagar",
            "travel_mode": "walking",
            "time_of_day": "night",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["total_safety_score"] == 70
    assert payload["segments"]
    assert payload["grounded_reasons"]


def test_navigate_validation_error():
    response = client.post(
        "/navigate",
        json={"origin": " ", "destination": " ", "travel_mode": "walking"},
    )
    assert response.status_code == 422
