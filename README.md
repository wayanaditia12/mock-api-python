# Mock API Bank Kalbar — Python (FastAPI + MySQL + JWT)

Layanan **Mock REST API** berbasis **Python (FastAPI)** yang mensimulasikan integrasi layanan **Dukcapil** dan **Kepegawaian Bank Kalbar** untuk kebutuhan pengembangan dan pengujian aplikasi **E-Form Pembukaan Rekening Online**.

Proyek ini menggunakan autentikasi **JWT (JSON Web Token) stateless** dengan masa berlaku token otomatis (default **5 menit**), penyimpanan data permanen di **MySQL (SQLAlchemy)**, pencatatan *audit log* setiap permintaan, serta simulasi skenario gangguan sistem (*fault injection*).

---

## Fitur Utama

- **Autentikasi JWT Stateless (`HS256`):** Menerbitkan *access token* lewat `POST /api/login` dengan klaim hak akses (`abilities`) dan waktu kedaluwarsa (`exp`) 5 menit.
- **Database MySQL + ORM SQLAlchemy:** Menyimpan data pengguna (`users`), data penduduk (`residents`), data pegawai (`employees`), dan riwayat aktivitas (`audit_logs`).
- **Seeder Otomatis:** Mengisi akun admin uji beserta dataset awal penduduk dan pegawai dari file JSON.
- **Simulasi Gangguan Layanan (*Fault Handling*):** Mendukung simulasi HTTP `500`, `503` (dengan header `Retry-After`), dan latensi tinggi (`70 detik`) berdasarkan akhiran NIK atau NIP.
- **Dokumentasi Interaktif Otomatis:** Tersedia Swagger UI (`/docs`) dan ReDoc (`/redoc`) bawaan FastAPI.

---

## Struktur Proyek

```text
mock-api-python-jwt/
├── app/
│   ├── __init__.py
│   ├── auth.py          # Pembuatan & validasi JWT, expiry, dan pengecekan abilities
│   ├── database.py      # Konfigurasi koneksi engine & session SQLAlchemy MySQL
│   ├── main.py          # Definisi seluruh endpoint REST API & audit logging
│   ├── models.py        # Model tabel database (User, Resident, Employee, AuditLog)
│   ├── schemas.py       # Validasi payload request menggunakan Pydantic
│   └── seed.py          # Skrip seeder database awal dari folder data/
├── data/
│   ├── employees.json   # Dataset sampel pegawai Bank Kalbar
│   └── residents.json   # Dataset sampel penduduk Dukcapil
├── .env                 # Konfigurasi environment (tidak di-commit ke Git)
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Prasyarat

- **Python** 3.10 atau lebih baru
- **MySQL** (misalnya melalui Laragon / XAMPP)
- **Git** & **Postman** (untuk pengujian endpoint)

---

## Instalasi & Menjalankan Proyek

### 1. Clone Repository
```bash
git clone https://github.com/username/mock-api-python-jwt.git
cd mock-api-python-jwt
```

### 2. Buat & Aktifkan Virtual Environment
**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Windows (Git Bash):**
```bash
python -m venv venv
source venv/Scripts/activate
```

### 3. Install Dependencies
```bash
pip install fastapi uvicorn pyjwt pydantic[email] sqlalchemy pymysql bcrypt python-dotenv
```
*(Atau jika sudah tersedia `requirements.txt`: `pip install -r requirements.txt`)*

### 4. Konfigurasi Database & File `.env`
Buat database baru di MySQL:
```sql
CREATE DATABASE IF NOT EXISTS mock_api_python CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Buat file `.env` di root proyek dan sesuaikan kredensialnya:
```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_DATABASE=mock_api_python
DB_USERNAME=root
DB_PASSWORD=

JWT_SECRET_KEY=rahasia-super-aman-bank-kalbar-2026
JWT_EXPIRE_MINUTES=5
```

### 5. Jalankan Seeder Database
Perintah ini akan membuat tabel secara otomatis dan mengisi akun admin serta data penduduk dan pegawai:
```bash
python -m app.seed
```

**Kredensial Akun Uji Default:**
- **Email:** `admin@bankkalbar.co.id`
- **Password:** `password`

### 6. Jalankan Server API
```bash
uvicorn app.main:app --reload --port 8004
```

Server akan berjalan di `http://127.0.0.1:8004`. Dokumentasi Swagger UI dapat diakses langsung di `http://127.0.0.1:8004/docs`.

---

## Daftar Endpoint API

| Method | Endpoint | Hak Akses (`Ability`) | Keterangan |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/version` | Publik | Mengecek status & versi layanan API |
| `POST` | `/api/login` | Publik | Autentikasi user & menghasilkan JWT Bearer Token (expired 5 menit) |
| `POST` | `/api/dukcapil/verifikasi` | `dukcapil:verify` | Mencocokkan NIK, nama lengkap, tanggal lahir, dan nama ibu kandung |
| `GET` | `/api/dukcapil/penduduk/{nik}` | `dukcapil:read` | Mengambil detail data penduduk berdasarkan 16 digit NIK |
| `GET` | `/api/kepegawaian/pegawai` | `kepegawaian:read` | Mengambil daftar seluruh pegawai Bank Kalbar |
| `GET` | `/api/kepegawaian/pegawai/{nip}` | `kepegawaian:read` | Mengambil detail data pegawai berdasarkan NIP |

---

## Contoh Penggunaan

### 1. Login untuk Mendapatkan JWT Token
**Request:** `POST /api/login`
```json
{
  "email": "admin@bankkalbar.co.id",
  "password": "password",
  "device_name": "postman-client"
}
```

**Response (`200 OK`):**
```json
{
  "message": "Login berhasil.",
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6...",
  "token_type": "Bearer",
  "expires_in": 300,
  "expires_at": "2026-12-11T07:40:00+00:00",
  "abilities": [
    "dukcapil:verify",
    "dukcapil:read",
    "kepegawaian:read"
  ],
  "user": {
    "id": 1,
    "name": "Admin Bank Kalbar",
    "email": "admin@bankkalbar.co.id"
  }
}
```

Sertakan token pada header request berikutnya:
```http
Authorization: Bearer <access_token>
```

### 2. Verifikasi Data Dukcapil
**Request:** `POST /api/dukcapil/verifikasi`
```json
{
  "nik": "6172021508880003",
  "nama_lengkap": "BUDI SANTOSO",
  "tanggal_lahir": "1988-08-15",
  "nama_ibu": "SITI AMINAH"
}
```

**Response (`200 OK`):**
```json
{
  "nik_ditemukan": true,
  "hasil": {
    "nama": true,
    "tanggal_lahir": true,
    "nama_ibu": true
  },
  "status": "COCOK"
}
```

---

## Skenario Simulasi Gangguan (*Fault Handling*)

Untuk menguji ketahanan aplikasi klien (*timeout*, *retry*, dan *error handling*), gunakan NIK atau NIP dengan akhiran angka berikut:

| Akhiran NIK / NIP | Respons HTTP | Simulasi Kondisi |
| :--- | :--- | :--- |
| `...0500` | `500 Internal Server Error` | Gangguan internal pada server Dukcapil / Kepegawaian |
| `...0503` | `503 Service Unavailable` | Layanan sedang dalam pemeliharaan (disertai header `Retry-After: 60`) |
| `...0408` | *Delay 70 detik* | Simulasi *request timeout* pada sisi klien |
