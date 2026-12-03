import json
import math
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai.errors import APIError

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key) if api_key else None

FALLBACK_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.8-flash",
]


def _generate_with_fallback(prompt: str) -> str:
    if client is None:
        raise ValueError("GEMINI_API_KEY is not configured")

    last_error = None
    for model_name in FALLBACK_MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            if response.text:
                return response.text.strip()
        except APIError as exc:
            last_error = exc
            if exc.code in (429, 503):
                time.sleep(1)
                continue
            raise
    raise RuntimeError(f"All Gemini models are currently busy: {last_error}")

def _compute_semantic_similarity(resume_text: str, job_description: str) -> int:
    """Compute cosine similarity (0-100%) using Gemini text embeddings."""
    if client is None:
        return 0

    try:
        response = client.models.embed_content(
            model="gemini-embedding-001",
            contents=[resume_text[:6000], job_description[:6000]],
        )
        embeddings = response.embeddings
        if not embeddings or len(embeddings) < 2:
            return 0

        vec_a = embeddings[0].values
        vec_b = embeddings[1].values
        if not vec_a or not vec_b:
            return 0

        dot_product = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))

        if norm_a == 0 or norm_b == 0:
            return 0

        cosine_sim = dot_product / (norm_a * norm_b)
        return max(0, min(100, round(cosine_sim * 100)))
    except Exception:
        return 0

def match_resume_with_job(resume_text: str, job_description: str):
    if not resume_text or not resume_text.strip():
        raise ValueError("Resume text cannot be empty")

    if not job_description or not job_description.strip():
        raise ValueError("Job description cannot be empty")

    if client is None:
        raise ValueError("GEMINI_API_KEY is not configured")

    prompt = f"""
You are an expert technical recruiter and career advisor
specializing in entry-level software engineering roles.

Compare the candidate's resume with the job description.

Return ONLY valid JSON. Do not use Markdown or code fences.

Use exactly this JSON structure:

{{
    "match_score": 0,
    "score_explanation": "",
    "matching_skills": [],
    "missing_skills": [],
    "mandatory_skills": [],
    "preferred_skills": [],
    "strengths": [],
    "skill_gaps": [],
    "eligibility_checks": [],
    "recommendations": [],
    "resume_improvements": [],
    "interview_preparation": []
}}

Rules:
1. match_score must be an integer between 0 and 100.
2. Explain the score in score_explanation using evidence from the resume and job description.
3. matching_skills: relevant skills demonstrated in the resume that also appear in or directly satisfy the job requirements.
4. missing_skills: relevant requirements not demonstrated clearly in the resume.
5. mandatory_skills: mandatory requirements explicitly stated in the job description. Format: {{"skill": "Python", "status": "demonstrated", "evidence": "Mentioned in the resume"}}. Status must be: "demonstrated", "not_demonstrated", or "unclear".
6. preferred_skills: optional or preferred requirements explicitly indicated in the job description.
7. strengths: explain specific areas of alignment using evidence from the resume.
8. skill_gaps: explain which relevant skills need improvement and why they matter for this role.
9. eligibility_checks: identify stated eligibility requirements (degree, graduation year, experience, location, marks). Format: {{"requirement": "Graduation year 2026", "status": "needs_verification", "evidence": "Check the resume and job description"}}. Status must be: "satisfied", "not_satisfied", or "needs_verification".
10. recommendations: provide practical, role-specific actions.
11. resume_improvements: suggest truthful changes to wording, ordering, or emphasis without inventing experience or skills.
12. interview_preparation: suggest relevant technical topics and questions based on the job requirements and gaps.
13. Return valid JSON only.

RESUME:
{resume_text}

JOB DESCRIPTION:
{job_description}
"""

    result = _generate_with_fallback(prompt)

    if result.startswith("```"):
        lines = result.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        result = "\n".join(lines).strip()

    try:
        data = json.loads(result)
    except json.JSONDecodeError as exc:
        raise ValueError("Gemini returned invalid JSON for job matching") from exc

    if not isinstance(data, dict):
        raise ValueError("AI matching response must be a JSON object")

    score = data.get("match_score")
    if not isinstance(score, int) or isinstance(score, bool) or not (0 <= score <= 100):
        raise ValueError("AI match_score must be an integer between 0 and 100")

    required_list_fields = [
        "matching_skills",
        "missing_skills",
        "mandatory_skills",
        "preferred_skills",
        "strengths",
        "skill_gaps",
        "eligibility_checks",
        "recommendations",
        "resume_improvements",
        "interview_preparation",
    ]

    for field in required_list_fields:
        if not isinstance(data.get(field), list):
            data[field] = []

    if not isinstance(data.get("score_explanation"), str):
        data["score_explanation"] = ""
    data["semantic_similarity"] = _compute_semantic_similarity(
        resume_text, job_description
    )

    
    return data