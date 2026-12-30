import re
import fitz  # PyMuPDF

HEADINGS = {"education": "education", "skills": "skills|technical skills",
            "experience": "experience|work experience|internships?",
            "projects": "projects|academic projects", "certifications": "certifications?|certificates"}

def extract_text(data):
    """Read all text from PDF bytes. Raises ValueError for bad files."""
    try:
        with fitz.open(stream=data, filetype="pdf") as doc:
            text = "\n".join(page.get_text() for page in doc)
    except Exception:
        raise ValueError("This PDF could not be opened.")
    if len(text.strip()) < 50:
        raise ValueError("No readable text found. Scanned image PDFs are not supported.")
    return text

def extract_details(text):
    """Find contact details and split the resume by its headings."""
    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text)
    phone = re.search(r"(\+91[\s-]?)?\b\d{5}[\s-]?\d{5}\b", text)
    sections, current = {key: [] for key in HEADINGS}, None
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in lines:
        found = next((k for k, p in HEADINGS.items() if re.fullmatch(f"({p})\\s*:?", line, re.I)), None)
        if found:
            current = found
        elif current:
            sections[current].append(line)
    return {"name": lines[0], "email": email.group() if email else "",
            "phone": phone.group() if phone else "",
            **{k: "\n".join(v) for k, v in sections.items()}}
