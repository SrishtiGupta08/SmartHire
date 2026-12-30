from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from analyzer import find_skills

def match(resume_text, description):
    """Turn both texts into TF-IDF vectors and measure the angle between them."""
    vectorizer = TfidfVectorizer(stop_words="english")
    matrix = vectorizer.fit_transform([resume_text, description])
    percent = round(float(cosine_similarity(matrix[0], matrix[1])[0][0]) * 100, 1)
    weights = (matrix[0].toarray() * matrix[1].toarray())[0]
    words = vectorizer.get_feature_names_out()
    keywords = [words[i] for i in weights.argsort()[::-1][:8] if weights[i] > 0]
    mine, needed = set(find_skills(resume_text)), set(find_skills(description))
    missing = sorted(needed - mine)
    level = "High" if percent >= 50 else "Medium" if percent >= 25 else "Low"
    tips = [f"Learn {s}, or mention it if you already know it." for s in missing]
    return {"percent": percent, "compatibility": level, "matching": sorted(mine & needed),
            "missing": missing, "keywords": keywords, "suggestions": tips}

def skill_overlap(mine, required):
    """Share of a job's required skills that the resume has."""
    found = [s for s in required if s in mine]
    return {"percent": round(100 * len(found) / len(required)), "have": found,
            "missing": [s for s in required if s not in mine]}
