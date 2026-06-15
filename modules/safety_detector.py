"""
modules/safety_detector.py
SteelMind AI — Safety Risk Detector Module
Analyzes workplace situations and detects safety violations and risks.
"""

import json
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from config import Config


# ─────────────────────────────────────────
# Prompt Template
# ─────────────────────────────────────────
SAFETY_PROMPT = """
You are SteelMind AI, an expert industrial safety inspector for steel manufacturing plants.

A workplace situation has been described. Analyze it for safety violations, hazards, and risks.

Situation Description:
{situation}

You MUST respond with ONLY a valid JSON object in exactly this format:
{{
    "risk_level": "One of: Low | Medium | High | Critical",
    "violations": [
        "Violation 1",
        "Violation 2"
    ],
    "hazards": [
        "Hazard 1",
        "Hazard 2"
    ],
    "recommended_ppe": [
        "PPE item 1",
        "PPE item 2"
    ],
    "corrective_actions": [
        "Action 1",
        "Action 2"
    ]
}}

Rules:
- Be precise and professional
- Use industrial safety and OSHA terminology
- Risk level must be exactly one of: Low, Medium, High, Critical
- Each list must have at least 2 items
- Do not include any text outside the JSON object
- Do not use markdown formatting
"""


# ─────────────────────────────────────────
# Risk Level Mapping (for UI badges)
# ─────────────────────────────────────────
RISK_COLORS = {
    "Low":      "success",
    "Medium":   "warning",
    "High":     "danger",
    "Critical": "dark"
}

RISK_ICONS = {
    "Low":      "shield-check",
    "Medium":   "exclamation-triangle",
    "High":     "exclamation-octagon",
    "Critical": "x-octagon"
}


def detect_safety_risk(situation: str) -> dict:
    """
    Analyze a workplace situation for safety risks.

    Args:
        situation: Plain text description of the workplace situation.

    Returns:
        Dictionary with structured safety risk assessment.
    """
    if not situation or len(situation.strip()) < 10:
        return _error_response("Situation description is too short. Please provide more details.")

    try:
        # Build prompt
        prompt = PromptTemplate(
            template=SAFETY_PROMPT,
            input_variables=["situation"]
        )
        final_prompt = prompt.format(situation=situation.strip())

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
        result["risk_icon"]  = RISK_ICONS.get(risk_level, "question-circle")
        result["success"]    = True

        return result

    except json.JSONDecodeError as e:
        print(f"[SafetyDetector] JSON parse error: {e}")
        return _error_response("AI returned an unexpected format. Please try again.")

    except Exception as e:
        print(f"[SafetyDetector] Error: {e}")
        return _error_response(f"Risk detection failed: {str(e)}")


def _parse_response(raw: str) -> dict:
    """
    Safely parse JSON from LLM response.
    Handles markdown code fences and validates all required fields.
    """
    # Strip markdown code fences if present
    if raw.startswith("```"):
        lines = raw.split("\n")
        raw = "\n".join(lines[1:-1])

    data = json.loads(raw)

    # Validate and default all required fields
    list_fields = ["violations", "hazards", "recommended_ppe", "corrective_actions"]
    for field in list_fields:
        if field not in data or not isinstance(data[field], list):
            data[field] = ["Not identified."]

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
        "success":            False,
        "error":              message,
        "risk_level":         "Unknown",
        "risk_color":         "secondary",
        "risk_icon":          "question-circle",
        "violations":         [],
        "hazards":            [],
        "recommended_ppe":    [],
        "corrective_actions": []
    }


# ─────────────────────────────────────────
# Quick Test
# ─────────────────────────────────────────
if __name__ == "__main__":
    test = "A worker entered a furnace zone without a helmet or heat-resistant gloves."
    result = detect_safety_risk(test)
    print(json.dumps(result, indent=2))