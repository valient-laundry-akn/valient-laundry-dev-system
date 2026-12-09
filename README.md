# Valient Laundry Dispatch

Python service and Supabase schema for staff dispatch, laundry intake, zone-grouped
courier tasks, proof photos, and WhatsApp status notifications.

## Team Members & Agile Roles

The project is developed by a three-member team combining Agile project
management and technical engineering responsibilities.

| Team member | Primary Agile & technical roles | Key project responsibilities |
|---|---|---|
| **Naw Pa Saw Htee (Ps)** | Product Owner / Business Analyst | Project Charter, Business Process Document (As-Is / To-Be), Stakeholder Map, MoSCoW Product Backlog and User Stories, Acceptance Criteria, and Sprint Scope Approval. |
| **Ade Samuel Mayhola Youwe (Sam)** | Development Lead + QA / UAT Lead | GitHub repository setup and branching strategy, backend service development (`dispatch_service.py`), automated unit testing (`test_dispatch.py`), testing scenario matrix, and prototype integration. |
| **Kyaw Zaw Lin (Ben)** | Scrum Master / Project Coordinator + DevOps / Release Coordinator | Agile task board management, milestone planning, System Architecture overview, GitHub Actions CI/CD pipeline (`ci.yml`), release documentation, and deployment evidence. |

## Database setup

- For a brand-new Supabase project, run `database/schema.sql` once in the SQL Editor.
- This project already ran the earlier schema. For that database, run
  `database/migrations/20261207_secure_dispatch.sql` once instead. Do not rerun
  the fresh-install schema on an existing database.
- The migration enables RLS, removes direct anonymous access, creates a private
  `delivery-proofs` bucket, and adds staff-only database functions.

Create Admin and Courier accounts in Supabase Auth. Then link each account to a
staff profile in the SQL Editor:

```sql
INSERT INTO public.users (auth_user_id, name, phone_number, role)
SELECT id, 'Staff Name', '+62...', 'Admin'
FROM auth.users
WHERE email = 'staff@example.com';
```

Use `Courier` instead of `Admin` for courier profiles. Customers do not need
accounts. Keep orders private; do not grant the `anon` role access to order
tables or functions.

## Local setup

Create `.env` from `.env.example` if you do not already have one, then fill it
with values from Supabase and Meta. `.env` is ignored by Git.

```powershell
Copy-Item .env.example .env
python -m pip install -r backend/requirements.txt
python -m unittest discover -s backend -p "test*.py"
```

The service loads the project-root `.env`. Never put Supabase secret/service-role
keys or Meta access tokens in source code or commit them.

## Demo lokal

Demo ini adalah aplikasi lokal ramah ponsel untuk Admin dan Kurir. Aplikasi
tidak mengubah atau terhubung ke situs utama, dan hanya berjalan jika alamat
Supabase yang digunakan adalah proyek uji.

1. Salin `backend/.env.staging.example` ke folder utama dengan nama
   `.env.staging`.
2. Isi kunci publik proyek uji di `.env.staging`. Jangan gunakan kunci rahasia
   atau service-role. Berkas `.env.staging` diabaikan Git.
3. Pasang dependensi jika diperlukan, lalu jalankan demo:

   ```powershell
   python -m pip install -r backend/requirements.txt
   python -m streamlit run backend/demo_app.py
   ```

4. Buka alamat lokal yang ditampilkan. Masuk dengan akun Admin untuk membuat
   pesanan contoh dan menugaskan penjemputan, atau akun Kurir untuk melihat
   tugas serta mencatat proses penjemputan/pengantaran. Pembuatan pesanan perlu
   dikonfirmasi, hanya tersimpan di proyek uji, dan tidak mengirim pesan WhatsApp.
   Formulir menggunakan kawasan demo Jababeka I/II/III untuk mengisi zona secara
   otomatis. Nama tersebut bukan batas wilayah sebenarnya dan tidak memerlukan
   Google Maps.

Untuk membuka demo dari ponsel, sambungkan ponsel dan komputer ke jaringan Wi-Fi
tepercaya yang sama, lalu jalankan:

```powershell
python -m streamlit run backend/demo_app.py --server.address 0.0.0.0
```

Cari alamat IPv4 komputer dengan `ipconfig`, lalu buka
`http://<ipv4-komputer>:8501` dari ponsel. Jangan gunakan cara ini di Wi-Fi
publik, mengaktifkan penerusan port pada router, atau membuka demo ke internet.
Kurir dapat mengambil foto bukti dengan kamera ponsel atau memilih gambar.

## Alur kerja

Fungsi `sign_in_staff(email, password)` digunakan untuk masuk sebagai Admin
atau Kurir dan memperoleh token akses. Token tersebut digunakan oleh fungsi
layanan lainnya.

- Admin menggunakan menu **Pesanan baru** untuk membuat pesanan contoh,
  **Proses pesanan** untuk mencatat penerimaan di outlet dan menandai pesanan
  siap diantar, serta **Penugasan** untuk membagikan tugas kepada Kurir.
- Metode penjemputan dan pengembalian dipilih pada setiap pesanan. Tugas Kurir
  hanya dibuat jika penjemputan atau pengantaran ditangani Kurir.
- Batas waktu layanan dimulai saat cucian diterima di outlet. Layanan Ekspres
  tersedia hingga pukul 17.00 WIB dan memiliki batas waktu empat jam sejak
  penerimaan. Layanan Reguler memiliki batas waktu 48 jam. Pengantaran layanan
  Hari berikutnya dapat dimulai pukul 18.00 WIB pada hari berikutnya.
- Tugas Kurir dikelompokkan berdasarkan `zone_area`, lalu diurutkan menurut
  prioritas dan batas waktu. Ini hanya pengelompokan kawasan, bukan optimasi
  rute berbasis GPS. Giliran Kurir tidak dihentikan otomatis pukul 20.00.
- Pemetaan demo Jababeka I/II/III hanya contoh. Zona tidak ditentukan dari
  alamat bebas dan nama tersebut bukan batas layanan sebenarnya.
- Tugas pengantaran baru dapat ditugaskan setelah pesanan siap diantar.
- Penyelesaian penjemputan dan pengantaran memerlukan foto bukti di penyimpanan
  privat. Kurir hanya dapat membaca dan memperbarui tugas yang ditugaskan
  kepadanya.

Demo lokal hanya untuk uji coba; bukan situs pelanggan produksi atau layanan
penerimaan pesanan publik. Formulir pelanggan harus menggunakan layanan backend
yang terlindungi dan tidak boleh menulis langsung ke Supabase menggunakan kunci
publik. Fungsi pembuatan pesanan saat ini hanya dapat digunakan Admin.

## WhatsApp Cloud API

Automatic messages require an opted-in customer, a Meta access token, a phone
number ID, and approved templates. Configure the values in `.env`:

- `WHATSAPP_STATUS_TEMPLATE_NAME`: approved Indonesian text template with body
  variables for customer name, order code, and status text.
- `WHATSAPP_PROOF_TEMPLATE_NAME`: approved Indonesian template with an image
  header and the same three body variables. Pickup/delivery proof photos use a
  short-lived signed URL for this header.
- `WHATSAPP_API_VERSION`, `WHATSAPP_PHONE_NUMBER_ID`, and
  `WHATSAPP_ACCESS_TOKEN`: from Meta's WhatsApp Cloud API setup.

The code sends a notification after a courier status and any required proof have
been saved. If Meta rejects the message, the database update remains saved and
the service raises an explicit notification error for retry.

## Project structure

- `backend/`: Python service and unit tests.
- `database/schema.sql`: schema for a new Supabase project.
- `database/migrations/`: migrations for an existing Supabase project.
- `.github/workflows/`: CI validation and tests.
