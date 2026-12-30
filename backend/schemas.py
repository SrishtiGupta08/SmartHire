from pydantic import BaseModel, Field

class Register(BaseModel):
    name: str = Field(min_length=2)
    email: str = Field(pattern=r"^\S+@\S+\.\S+$")
    password: str = Field(min_length=6)

class Login(BaseModel):
    email: str
    password: str

class MatchRequest(BaseModel):
    resume_id: int
    job_title: str = Field(min_length=2)
    description: str = Field(min_length=30)
