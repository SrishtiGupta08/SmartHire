import re
from resume_parser import extract_details, HEADINGS

SKILLS = ["python", "java", "c++", "javascript", "html", "css", "sql", "sqlite", "mysql", "fastapi",
          "flask", "django", "react", "git", "machine learning", "nlp", "scikit-learn", "pandas",
          "numpy", "dbms", "rest api", "data structures", "excel", "power bi", "statistics"]
KEYWORDS = ["developed", "designed", "implemented", "tested", "team", "project", "api", "database"]

def has(word, text):
    return re.search(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9+#])", text.lower()) is not None

def find_skills(text):
    return [s for s in SKILLS if has(s, text)]

def analyze(text):
    """Rule based score: contact 10 + sections 50 + skills 30 + length 10 = 100."""
    info = extract_details(text)
    skills = find_skills(text)
    missing = [s for s in HEADINGS if not info[s]]
    words = len(text.split())
    good_length = 150 <= words <= 900
    score = (5 * bool(info["email"]) + 5 * bool(info["phone"]) + 10 * (5 - len(missing))
             + min(len(skills) * 3, 30) + 10 * good_length)
    strengths, weaknesses, tips = [], [], []
    if len(skills) >= 6: strengths.append(f"{len(skills)} technical skills detected")
    else:
        weaknesses.append("Few technical skills listed")
        tips.append("Add a clear Skills section with tools you have really used.")
    if info["projects"]: strengths.append("Includes projects")
    if info["email"] and info["phone"]: strengths.append("Contact details are complete")
    else:
        weaknesses.append("Contact details are incomplete")
        tips.append("Add both email and phone number.")
    for s in missing:
        weaknesses.append(f"No {s} section")
        tips.append(f"Add a '{s.title()}' heading if you have relevant content.")
    if not good_length:
        weaknesses.append(f"Length is {words} words")
        tips.append("Aim for 150 to 900 words.")
    if not re.search(r"\d+\s*%", text):
        tips.append("Show results with numbers, only where they are true.")
    return {"score": score, "details": info, "skills": skills, "missing_sections": missing,
            "missing_keywords": [k for k in KEYWORDS if not has(k, text)],
            "strengths": strengths, "weaknesses": weaknesses, "suggestions": tips}
