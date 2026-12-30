import hashlib, secrets, uuid
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, UploadFile, Header
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from database import Base, engine, get_db, SessionLocal
from models import User, Resume, Job, ResumeAnalysis, JobMatch
import schemas, analyzer, job_matcher
from resume_parser import extract_text

HERE = Path(__file__).parent
app = FastAPI(title="SmartHire")
Base.metadata.create_all(engine)  # creates the tables on first run

def seed_jobs():
    with SessionLocal() as db:
        if db.query(Job).count():
            return
        rows = [("Python Developer", "Sample Labs", "Fresher", "python,sql,fastapi,git,rest api"),
                ("Frontend Developer", "Demo Web Co", "Fresher", "html,css,javascript,react,git"),
                ("ML Intern", "Example AI", "Intern", "python,machine learning,scikit-learn,pandas,numpy"),
                ("Data Analyst", "Sample Insights", "Fresher", "sql,excel,power bi,statistics,python"),
                ("Java Developer", "Demo Systems", "Junior", "java,sql,dbms,data structures,git")]
        db.add_all(Job(title=t, company=c, level=l, skills=s.split(",")) for t, c, l, s in rows)
        db.commit()
seed_jobs()

def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200_000).hex()
    return f"{salt}${digest}"

def current_user(authorization: str = Header(""), db: Session = Depends(get_db)):
    token = authorization.removeprefix("Bearer ").strip()
    user = db.query(User).filter(User.token == token).first() if token else None
    if not user:
        raise HTTPException(401, "Please log in.")
    return user

@app.post("/api/register")
def register(data: schemas.Register, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.query(User).filter_by(email=email).first():
        raise HTTPException(400, "Email is already registered.")
    db.add(User(name=data.name, email=email, password_hash=hash_password(data.password)))
    db.commit()
    return {"message": "Account created. Please log in."}

@app.post("/api/login")
def login(data: schemas.Login, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(email=data.email.lower()).first()
    salt = user.password_hash.split("$")[0] if user else ""
    if not user or not secrets.compare_digest(hash_password(data.password, salt), user.password_hash):
        raise HTTPException(401, "Wrong email or password.")
    user.token = secrets.token_urlsafe(32)
    db.commit()
    return {"token": user.token, "name": user.name}

@app.post("/api/logout")
def logout(user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.token = None
    db.commit()
    return {"message": "Logged out."}

@app.post("/api/resumes")
def upload(file: UploadFile, user: User = Depends(current_user), db: Session = Depends(get_db)):
    data = file.file.read(5_000_001)
    if len(data) > 5_000_000 or not data.startswith(b"%PDF"):
        raise HTTPException(400, "Upload a PDF file under 5 MB.")
    try:
        text = extract_text(data)
    except ValueError as error:
        raise HTTPException(400, str(error))
    (HERE / "uploads" / f"{uuid.uuid4().hex}.pdf").write_bytes(data)
    result = analyzer.analyze(text)
    resume = Resume(user_id=user.id, filename=file.filename, text=text,
                    analysis=ResumeAnalysis(score=result["score"], result=result))
    db.add(resume)
    db.commit()
    return {"id": resume.id, **result}

def my_resumes(user, db):
    return db.query(Resume).filter_by(user_id=user.id).order_by(Resume.id.desc()).all()

def my_resume(resume_id, user, db):
    resume = db.query(Resume).filter_by(id=resume_id, user_id=user.id).first()
    if not resume:
        raise HTTPException(404, "Resume not found.")
    return resume

@app.get("/api/resumes")
def history(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": r.id, "filename": r.filename, "date": r.created.strftime("%d %b %Y"),
             **r.analysis.result} for r in my_resumes(user, db)]

@app.post("/api/match")
def match(data: schemas.MatchRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    resume = my_resume(data.resume_id, user, db)
    result = job_matcher.match(resume.text, data.description)
    db.add(JobMatch(resume_id=resume.id, job_title=data.job_title,
                    description=data.description, percent=result["percent"]))
    db.commit()
    return result

@app.get("/api/jobs/{resume_id}")
def jobs(resume_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    mine = my_resume(resume_id, user, db).analysis.result["skills"]
    found = [{"id": j.id, "title": j.title, "company": j.company, "level": j.level,
              "skills": j.skills, **job_matcher.skill_overlap(mine, j.skills)} for j in db.query(Job)]
    return sorted(found, key=lambda j: j["percent"], reverse=True)

# Serve the website. Keep this last so /api routes are checked first.
app.mount("/", StaticFiles(directory=HERE.parent / "frontend", html=True))
