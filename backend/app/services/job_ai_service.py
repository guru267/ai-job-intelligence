import json
import os

from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)


def analyze_job_description(job_description: str):
    prompt = f"""
You are an expert job description analyzer.

Analyze the following job description and return ONLY valid JSON.

The JSON must contain:

{{
    "job_title": "",
    "experience_level": "",
    "required_skills": [],
    "programming_languages": [],
    "frameworks_and_libraries": [],
    "databases": [],
    "cloud_and_devops": [],
    "ai_and_genai": [],
    "other_technical_skills": []
}}

Job Description:

{job_description}
"""

    try:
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

    except Exception as e:
        raise RuntimeError(
            f"Gemini job analysis failed: {str(e)}"
        )