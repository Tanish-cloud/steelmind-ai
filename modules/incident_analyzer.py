"""
modules/incident_analyzer.py
SteelMind AI — Incident Analyzer Module
Analyzes workplace incident descriptions and returns structured reports.
"""

import json
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from config import Config


# ─────────────────────────────────────────
# Prompt Template
# ─────────────────────────────────────────
INCIDENT_PROMPT = """
You are SteelMind AI, an expert industrial safety analyst for steel manufacturing plants.

A workplace incident has been reported. Analyze it thoroughly and return a structured JSON report.

Incident Description:
{description}

You MUST respond with ONLY a valid JSON object in exactly this format:
{{
    "executive_summary": "2-3 sentence professional summary of the incident",
    "root_cause": "Detailed root cause analysis explaining why the incident occurred",
    "risk_level": "One of: Low | Medium | High | Critical",
    "corrective_actions": "Immediate actions that must be taken to address this incident",
    "preventive_measures": "Long-term measures to prevent recurrence of this type of incident"
}}

Rules:
- Be precise and professional
- Use industrial safety terminology
- Risk level must be exactly one of: Low, Medium, High, Critical
- Do not include any text outside the JSON object
- Do not use markdown formatting
"""


# ─────────────────────────────────────────
# Risk Level Color Mapping (for UI badges)
# ─────────────────────────────────────────
RISK_COLORS = {
    "Low":      "success",
    "Medium":   "warning",
    "High":     "danger",
    "Critical": "dark"
}


def analyze_incident(description: str) -> dict:
    """
    Analyze a workplace incident description.

    Args:
        description: Plain text incident description from the user.

    Returns:
        Dictionary with structured incident analysis fields.
    """
    if not description or len(description.strip()) < 10:
        return _error_response("Incident description is too short. Please provide more details.")

    try:
        # Build prompt
        prompt = PromptTemplate(
            template=INCIDENT_PROMPT,
            input_variables=["description"]
        )
        final_prompt = prompt.format(description=description.strip())

        # Call Groq LLM
        llm = ChatGroq(
            api_key=Config.GROQ_API_KEY,
            model_name=Config.GROQ_MODEL,
            temperature=0.2
        )
        response = llm.invoke(final_prompt)
        raw = response.content.strip()

        # Parse JSON response
        result = _parse_response(raw)

        # Attach UI metadata
        risk_level = result.get("risk_level", "Unknown")
        result["risk_color"] = RISK_COLORS.get(risk_level, "secondary")
        result["success"] = True

        return result

    except json.JSONDecodeError as e:
        print(f"[IncidentAnalyzer] JSON parse error: {e}")
        return _error_response("AI returned an unexpected format. Please try again.")

    except Exception as e:
        print(f"[IncidentAnalyzer] Error: {e}")
        return _error_response(f"Analysis failed: {str(e)}")


def _parse_response(raw: str) -> dict:
    """
    Safely parse JSON from LLM response.
    Handles cases where the model wraps output in markdown code blocks.
    """
    # Strip markdown code fences if present
    if raw.startswith("```"):
        lines = raw.split("\n")
        raw = "\n".join(lines[1:-1])

    data = json.loads(raw)

    # Validate required fields
    required_fields = [
        "executive_summary",
        "root_cause",
        "risk_level",
        "corrective_actions",
        "preventive_measures"
    ]
    for field in required_fields:
        if field not in data:
            data[field] = "Not provided."

    # Normalize risk level
    valid_levels = ["Low", "Medium", "High", "Critical"]
    if data.get("risk_level") not in valid_levels:
        data["risk_level"] = "Unknown"

    return data


def _error_response(message: str) -> dict:
    """
    Return a standardized error response.
    """
    return {
        "success":              False,
        "error":                message,
        "executive_summary":    "",
        "root_cause":           "",
        "risk_level":           "Unknown",
        "risk_color":           "secondary",
        "corrective_actions":   "",
        "preventive_measures":  ""
    }
    
if __name__ == "__main__":
    test = "A worker slipped near the rolling mill due to oil leakage on the floor."
    result = analyze_incident(test)
    import json
    print(json.dumps(result, indent=2))