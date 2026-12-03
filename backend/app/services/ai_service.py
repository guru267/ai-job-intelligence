import os
import json

from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)


def analyze_resume(resume_text: str):

    prompt = f"""
You are an expert resume analyzer.

Analyze the following resume and return ONLY valid JSON.

The JSON must contain:

{{
    "name": "",
    "summary": "",
    "skills": [],
    "programming_languages": [],
    "technologies": [],
    "education": [],
    "experience": [],
    "projects": [],
    "certifications": []
}}

Resume:

{resume_text}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )

    result = response.text

    if not result:
        raise ValueError("Gemini returned an empty response")

    result = (
        result
        .replace("```json", "")
        .replace("```", "")
        .strip()
    )

    return json.loads(result)