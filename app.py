import os
import requests
import streamlit as st
import folium
import polyline
from streamlit_folium import st_folium


API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
BENGALURU_AREAS = [
    "MG Road",
    "Indiranagar",
    "Koramangala",
    "HSR Layout",
    "Jayanagar",
    "JP Nagar",
    "Whitefield",
    "Electronic City",
    "Banashankari",
    "Malleshwaram",
    "Rajajinagar",
    "Yelahanka",
    "Marathahalli",
    "BTM Layout",
    "Hebbal",
    "Ulsoor",
    "Bellandur",
    "Sarjapur",
]


def _segment_color(score: int) -> str:
    if score >= 70:
        return "#008000"  # Green
    if score >= 45:
        return "#FFD700"  # Yellow
    return "#FF0000"  # Red


def _panic_share_link(origin: str, destination: str) -> str:
    msg = (
        "Emergency alert from Belaku. "
        f"I am walking from {origin} to {destination}. "
        "Please track my location and stay on call."
    )
    return f"https://wa.me/?text={requests.utils.quote(msg)}"


def _draw_route_map(segments):
    m = folium.Map(location=[12.9716, 77.5946], zoom_start=13, control_scale=True)
    for seg in segments:
        points = polyline.decode(seg["polyline"]) if seg.get("polyline") else []
        if not points:
            continue
        color = _segment_color(int(seg.get("safety_score", 0)))
        folium.PolyLine(
            points,
            color=color,
            weight=6,
            opacity=0.9,
            tooltip=f"{seg.get('instruction', 'Step')} | Score {seg.get('safety_score', 0)}",
        ).add_to(m)
    return m


def _build_location(area: str, detail: str) -> str:
    detail = (detail or "").strip()
    if detail:
        return f"{detail}, {area}, Bengaluru, India"
    return f"{area}, Bengaluru, India"


def main():
    st.set_page_config(
        page_title="Belaku - Bengaluru Safety Navigator",
        page_icon=":vertical_traffic_light:",
        layout="wide",
    )

    st.title("Belaku: Bengaluru Safety-First Walking Navigator")
    st.caption(
        "High-contrast safety routing at night with grounded insights from Maps + Vertex AI."
    )

    st.markdown(
        """
        <style>
            .stApp { background-color: #0f1116; color: #f5f5f5; }
            .stTextInput label, .stSelectbox label { color: #ffffff !important; font-weight: 600; }
            .stButton button { background-color: #1f6feb; color: #ffffff; border: 1px solid #ffffff33; }
        </style>
        """,
        unsafe_allow_html=True,
    )

    if "analysis_data" not in st.session_state:
        st.session_state.analysis_data = None
    if "analysis_error" not in st.session_state:
        st.session_state.analysis_error = ""
    if "last_origin" not in st.session_state:
        st.session_state.last_origin = ""
    if "last_destination" not in st.session_state:
        st.session_state.last_destination = ""

    with st.form("route_form", clear_on_submit=False):
        st.markdown("### Start Point")
        origin_area = st.selectbox(
            "Select start area",
            options=BENGALURU_AREAS,
            help="Choose your starting area in Bengaluru.",
        )
        origin_detail = st.text_input(
            "Optional start landmark/street",
            placeholder="e.g. Metro Station Gate 2",
            help="Add a landmark if you need more precise pickup location.",
        )

        st.markdown("### Destination")
        destination_area = st.selectbox(
            "Select destination area",
            options=BENGALURU_AREAS,
            help="Choose your destination area in Bengaluru.",
        )
        destination_detail = st.text_input(
            "Optional destination landmark/street",
            placeholder="e.g. 100 Feet Road",
            help="Add a landmark for better route precision.",
        )
        submitted = st.form_submit_button("Analyze Night Safety")

    if submitted:
        if not origin_area.strip() or not destination_area.strip():
            st.session_state.analysis_error = "Please select both start and destination areas."
            st.session_state.analysis_data = None
        else:
            origin = _build_location(origin_area, origin_detail)
            destination = _build_location(destination_area, destination_detail)
            payload = {
                "origin": origin.strip(),
                "destination": destination.strip(),
                "travel_mode": "walking",
                "time_of_day": "night",
            }

            try:
                with st.spinner("Checking grounded route safety..."):
                    response = requests.post(
                        f"{API_BASE_URL}/navigate", json=payload, timeout=25
                    )
                if response.status_code != 200:
                    if "REQUEST_DENIED" in response.text:
                        st.session_state.analysis_error = (
                            "Navigation request denied by Google Maps. Enable Routes API in "
                            "Google Cloud Console and ensure your API key allows it."
                        )
                    else:
                        st.session_state.analysis_error = (
                            f"Navigation request failed: {response.text}"
                        )
                    st.session_state.analysis_data = None
                else:
                    st.session_state.analysis_data = response.json()
                    st.session_state.analysis_error = ""
                    st.session_state.last_origin = origin
                    st.session_state.last_destination = destination
            except requests.RequestException as exc:
                st.session_state.analysis_error = (
                    f"Backend is unreachable. Start FastAPI first. Details: {exc}"
                )
                st.session_state.analysis_data = None

    if st.session_state.analysis_error:
        st.error(st.session_state.analysis_error)
        return

    data = st.session_state.analysis_data
    if not data:
        return

    st.subheader("Safety Score")
    st.metric("Total Safety Score", f"{data.get('total_safety_score', 0)} / 100")
    st.write(data.get("actionable_insight", "No insight available."))

    st.subheader("Grounded Reasons")
    for reason in data.get("grounded_reasons", []):
        st.write(f"- {reason}")

    st.subheader("Route Map")
    st.caption(
        "Safety legend: Green = Safe and grounded (70-100), "
        "Yellow = Caution (45-69), Red = Unverified/high risk (0-44)."
    )
    route_map = _draw_route_map(data.get("segments", []))
    st_folium(route_map, width=1100, height=520)

    st.subheader("Segment Details")
    for idx, seg in enumerate(data.get("segments", []), start=1):
        st.markdown(
            f"**{idx}. {seg.get('instruction', 'Unknown step')}**  \n"
            f"Score: `{seg.get('safety_score', 0)}`  \n"
            f"Evidence: {seg.get('grounding_metadata', 'No metadata')}"
        )

    st.subheader("Emergency")
    if st.button("Panic Share"):
        st.markdown(
            f"[Open WhatsApp Share Link]({_panic_share_link(st.session_state.last_origin, st.session_state.last_destination)})"
        )


if __name__ == "__main__":
    main()
