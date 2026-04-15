import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

def test_google_connect():
    try:
        project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
        location = os.getenv("GOOGLE_CLOUD_LOCATION")
        if not project_id or not location:
            raise ValueError("GOOGLE_CLOUD_PROJECT or GOOGLE_CLOUD_LOCATION is missing.")

        # Uses service account from GOOGLE_APPLICATION_CREDENTIALS via ADC.
        client = genai.Client(vertexai=True, project=project_id, location=location)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents="Is the sun bright?",
        )
        if not response:
            raise RuntimeError("Gemini returned an empty response from Vertex.")
        print("[OK] Vertex Gemini Connected (google-genai).")

    except Exception as e:
        print(f"[ERROR] Connection Failed: {e}")

if __name__ == "__main__":
    test_google_connect()