from pydantic import BaseModel, EmailStr


class SignupModel(BaseModel):
    email: str
    phone_number: str
    username: str
    password: str


class LoginModel(BaseModel):
    credential: str
    password: str
