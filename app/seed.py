import json
from pathlib import Path
import bcrypt

from app.database import Base, SessionLocal, engine
from app.models import Employee, Resident, User


BASE_DIR = Path(__file__).resolve().parent.parent


def hash_password(plain_password: str) -> str:
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def run_seed():
    print("Membuat tabel di MySQL jika belum ada...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # 1. Seed User Admin
        admin_email = "admin@bankkalbar.co.id"
        if not db.query(User).filter(User.email == admin_email).first():
            admin = User(
                name="Admin Bank Kalbar",
                email=admin_email,
                password=hash_password("password"),
                abilities=json.dumps(["dukcapil:verify", "dukcapil:read", "kepegawaian:read"]),
            )
            db.add(admin)
            print(f"[OK] User {admin_email} ditambahkan.")

        # 2. Seed Residents
        residents_file = BASE_DIR / "data" / "residents.json"
        residents_data = json.loads(residents_file.read_text(encoding="utf-8"))
        existing_niks = {r.nik for r in db.query(Resident.nik).all()}

        new_residents = [
            Resident(**item) for item in residents_data if item["nik"] not in existing_niks
        ]
        if new_residents:
            db.bulk_save_objects(new_residents)
            print(f"[OK] {len(new_residents)} data residents ditambahkan.")

        # 3. Seed Employees
        employees_file = BASE_DIR / "data" / "employees.json"
        employees_data = json.loads(employees_file.read_text(encoding="utf-8"))
        existing_nips = {e.nip for e in db.query(Employee.nip).all()}

        new_employees = [
            Employee(**item) for item in employees_data if item["nip"] not in existing_nips
        ]
        if new_employees:
            db.bulk_save_objects(new_employees)
            print(f"[OK] {len(new_employees)} data employees ditambahkan.")

        db.commit()
        print("Seeding selesai!")
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()