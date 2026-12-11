import asyncio
import json
import bcrypt
from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.auth import create_db_token, get_current_token, require_ability
from app.database import Base, engine, get_db
from app.models import ApiToken, AuditLog, Employee, Resident, User
from app.schemas import LoginRequest, VerifikasiDukcapilRequest

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Mock API Bank Kalbar (Python + MySQL + Database Bearer Token)",
    description="Mock API Dukcapil & Kepegawaian dengan autentikasi Database Bearer Token (SHA-256)",
    version="1.0.0",
)


def normalize_name(text: str) -> str:
    return " ".join(text.strip().split()).upper()


def log_audit(
    db: Session,
    token_id: int | None,
    email: str | None,
    request: Request,
    status_code: int,
    note: str,
):
    entry = AuditLog(
        token_id=token_id,
        user_email=email,
        endpoint=request.url.path,
        method=request.method,
        status_code=status_code,
        note=note,
    )
    db.add(entry)
    db.commit()


async def simulate_fault_if_needed(identifier: str, service_name: str):
    if identifier.endswith("0500"):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Gangguan pada sistem {service_name}.",
        )
    if identifier.endswith("0503"):
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"message": "Layanan sedang pemeliharaan."},
            headers={"Retry-After": "60"},
        )
    if identifier.endswith("0408"):
        await asyncio.sleep(70)
    return None


@app.get("/api/version")
def get_version():
    return {
        "framework": "FastAPI (Python)",
        "database": "MySQL",
        "auth": "Database Bearer Token (SHA-256)",
    }


# 1. Login -> Simpan SHA-256 token ke tabel api_tokens & kembalikan plain token
@app.post("/api/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()

    if not user or not bcrypt.checkpw(payload.password.encode("utf-8"), user.password.encode("utf-8")):
        log_audit(db, None, email, request, 401, "Login gagal: email/password salah")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email atau password salah.",
        )

    abilities = json.loads(user.abilities)
    token_data = create_db_token(
        db=db,
        user=user,
        device_name=payload.device_name,
        abilities=abilities,
    )
    log_audit(db, None, user.email, request, 200, "Login berhasil (DB Bearer Token diterbitkan)")

    return {
        "message": "Login berhasil.",
        **token_data,
        "abilities": abilities,
        "user": {"id": user.id, "name": user.name, "email": user.email},
    }


# 2. Logout -> Cabut (hapus) token aktif dari database
@app.post("/api/logout")
def logout(
    request: Request,
    db: Session = Depends(get_db),
    token_context: dict = Depends(get_current_token),
):
    token_id = token_context.get("token_id")
    db.query(ApiToken).filter(ApiToken.id == token_id).delete()
    db.commit()

    log_audit(db, token_id, token_context.get("sub"), request, 200, f"Logout: Token ID {token_id} dicabut")
    return {"message": "Logout berhasil. Token telah dinonaktifkan."}


# 3. Verifikasi Dukcapil (POST)
@app.post("/api/dukcapil/verifikasi")
async def verifikasi_dukcapil(
    payload: VerifikasiDukcapilRequest,
    request: Request,
    db: Session = Depends(get_db),
    token_context: dict = Depends(require_ability("dukcapil:verify")),
):
    token_id = token_context.get("token_id")
    user_email = token_context.get("sub")

    fault_res = await simulate_fault_if_needed(payload.nik, "Dukcapil")
    if fault_res:
        log_audit(db, token_id, user_email, request, fault_res.status_code, f"Simulasi fault NIK {payload.nik}")
        return fault_res

    resident = db.query(Resident).filter(Resident.nik == payload.nik).first()
    if not resident:
        log_audit(db, token_id, user_email, request, 200, f"NIK {payload.nik} tidak ditemukan")
        return {"nik_ditemukan": False, "status": "NIK_TIDAK_DITEMUKAN"}

    nama_ok = normalize_name(payload.nama_lengkap) == normalize_name(resident.nama_lengkap)
    tgl_ok = payload.tanggal_lahir.isoformat() == resident.tanggal_lahir.strip()
    ibu_ok = normalize_name(payload.nama_ibu) == normalize_name(resident.nama_ibu)

    match_count = sum([nama_ok, tgl_ok, ibu_ok])
    hasil_status = "COCOK" if match_count == 3 else ("SEBAGIAN_COCOK" if match_count in (1, 2) else "TIDAK_COCOK")

    log_audit(db, token_id, user_email, request, 200, f"Verifikasi NIK {payload.nik} -> {hasil_status}")
    return {
        "nik_ditemukan": True,
        "hasil": {
            "nama": nama_ok,
            "tanggal_lahir": tgl_ok,
            "nama_ibu": ibu_ok,
        },
        "status": hasil_status,
    }


# 4. Lookup Penduduk by NIK (GET)
@app.get("/api/dukcapil/penduduk/{nik}")
async def get_penduduk_by_nik(
    nik: str,
    request: Request,
    db: Session = Depends(get_db),
    token_context: dict = Depends(require_ability("dukcapil:read")),
):
    token_id = token_context.get("token_id")
    user_email = token_context.get("sub")

    nik_clean = nik.strip()
    if len(nik_clean) != 16 or not nik_clean.isdigit():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="NIK harus terdiri dari tepat 16 digit angka.",
        )

    fault_res = await simulate_fault_if_needed(nik_clean, "Dukcapil")
    if fault_res:
        return fault_res

    resident = db.query(Resident).filter(Resident.nik == nik_clean).first()
    if not resident:
        log_audit(db, token_id, user_email, request, 404, f"Lookup NIK {nik_clean} tidak ditemukan")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Data penduduk tidak ditemukan.")

    log_audit(db, token_id, user_email, request, 200, f"Lookup NIK {nik_clean} ditemukan")
    return {
        "ditemukan": True,
        "nik": resident.nik,
        "nama_lengkap": resident.nama_lengkap,
        "tempat_lahir": resident.tempat_lahir,
        "tanggal_lahir": resident.tanggal_lahir,
        "jenis_kelamin": resident.jenis_kelamin,
        "nama_ibu": resident.nama_ibu,
    }


# 5. Daftar Semua Pegawai (GET)
@app.get("/api/kepegawaian/pegawai")
def get_all_pegawai(
    request: Request,
    db: Session = Depends(get_db),
    token_context: dict = Depends(require_ability("kepegawaian:read")),
):
    employees = db.query(Employee).all()
    log_audit(
        db,
        token_context.get("token_id"),
        token_context.get("sub"),
        request,
        200,
        f"Ambil semua pegawai ({len(employees)})",
    )
    return {
        "total": len(employees),
        "data": [
            {
                "nip": e.nip,
                "nama": e.nama,
                "email": e.email,
                "jabatan": e.jabatan,
                "kode_cabang": e.kode_cabang,
                "nama_cabang": e.nama_cabang,
                "unit_kerja": e.unit_kerja,
                "status": e.status,
            }
            for e in employees
        ],
    }


# 6. Detail Pegawai by NIP (GET)
@app.get("/api/kepegawaian/pegawai/{nip}")
async def get_pegawai_by_nip(
    nip: str,
    request: Request,
    db: Session = Depends(get_db),
    token_context: dict = Depends(require_ability("kepegawaian:read")),
):
    token_id = token_context.get("token_id")
    user_email = token_context.get("sub")

    nip_clean = nip.strip()
    fault_res = await simulate_fault_if_needed(nip_clean, "kepegawaian")
    if fault_res:
        return fault_res

    emp = db.query(Employee).filter(Employee.nip == nip_clean).first()
    if not emp:
        log_audit(db, token_id, user_email, request, 404, f"Lookup NIP {nip_clean} tidak ditemukan")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pegawai tidak ditemukan.")

    log_audit(db, token_id, user_email, request, 200, f"Lookup NIP {nip_clean} ditemukan")
    return {
        "ditemukan": True,
        "nip": emp.nip,
        "nama": emp.nama,
        "email": emp.email,
        "jabatan": emp.jabatan,
        "kode_cabang": emp.kode_cabang,
        "nama_cabang": emp.nama_cabang,
        "unit_kerja": emp.unit_kerja,
        "status": emp.status,
    }