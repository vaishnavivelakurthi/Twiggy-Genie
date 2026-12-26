
import os
from dotenv import load_dotenv
from google import genai

# Load API key
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("ERROR: Gemini API key not found!")
else:
    try:
        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents="Introduce yourself as Twiggy Genie in one sentence."
        )

        print("\nGemini is connected successfully!")
        print(response.text)

    except Exception as e:
        print("Gemini connection error:")
        print(e)
