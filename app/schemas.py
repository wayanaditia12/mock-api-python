from datetime import date
from pydantic import BaseModel, Field, field_validator


class LoginRequest(BaseModel):
    email: str
    password: str
    device_name: str = "postman-client"


class VerifikasiDukcapilRequest(BaseModel):
    nik: str = Field(..., min_length=16, max_length=16)
    nama_lengkap: str = Field(..., min_length=1)
    tanggal_lahir: date
    nama_ibu: str = Field(..., min_length=1)

    @field_validator("nik")
    @classmethod
    def nik_must_be_digits(cls, v: str) -> str:
        v = v.strip()
        if not v.isdigit():
            raise ValueError("NIK harus terdiri dari tepat 16 digit angka.")
        return v