from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    password = Column(String(255), nullable=False)
    abilities = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class ApiToken(Base):
    __tablename__ = "api_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(100), nullable=False)
    token_hash = Column(String(64), unique=True, index=True, nullable=False)
    abilities = Column(Text, nullable=False)
    expires_at = Column(DateTime, nullable=True)
    last_used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Resident(Base):
    __tablename__ = "residents"

    id = Column(Integer, primary_key=True, index=True)
    nik = Column(String(16), unique=True, index=True, nullable=False)
    nama_lengkap = Column(String(150), nullable=False)
    tempat_lahir = Column(String(100), nullable=False)
    tanggal_lahir = Column(String(20), nullable=False)
    jenis_kelamin = Column(String(1), nullable=False)
    nama_ibu = Column(String(150), nullable=False)


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    nip = Column(String(30), unique=True, index=True, nullable=False)
    nik = Column(String(16), nullable=False)
    nama = Column(String(150), nullable=False)
    email = Column(String(150), nullable=False)
    jabatan = Column(String(150), nullable=False)
    kode_cabang = Column(String(20), nullable=False)
    nama_cabang = Column(String(150), nullable=False)
    unit_kerja = Column(String(150), nullable=True)
    status = Column(String(30), nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    token_id = Column(Integer, nullable=True)
    user_email = Column(String(150), nullable=True)
    endpoint = Column(String(255), nullable=False)
    method = Column(String(10), nullable=False)
    status_code = Column(Integer, nullable=False)
    note = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)