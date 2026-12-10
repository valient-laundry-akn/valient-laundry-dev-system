# Valient Laundry Dispatch (v2)

Staff web app for laundry dispatch: order intake, outlet processing, courier assignment,
zone-grouped courier tasks, proof photos and WhatsApp status messages.

**English and Bahasa Indonesia** (switch with the EN / ID button; the choice is remembered).
**No Python and no MySQL.** The app is plain HTML, CSS and JavaScript. The data lives in
your existing Supabase project (hosted PostgreSQL), or in the browser for the offline demo.

Aplikasi ini tersedia dalam **Bahasa Indonesia dan English**. Tanpa Python dan tanpa MySQL.
Petunjuk singkat dalam Bahasa Indonesia ada di bagian paling bawah.

## Team Members & Agile Roles

The project is developed by a three-member team combining Agile project
management and technical engineering responsibilities.

| Team member | Primary Agile & technical roles | Key project responsibilities |
|---|---|---|
| **Naw Pa Saw Htee (Ps)** | Product Owner / Business Analyst | Project Charter, Business Process Document (As-Is / To-Be), Stakeholder Map, MoSCoW Product Backlog and User Stories, Acceptance Criteria, and Sprint Scope Approval. |
| **Ade Samuel Mayhola Youwe (Sam)** | Development Lead + QA / UAT Lead | GitHub repository setup and branching strategy, backend service development (`dispatch_service.py`), automated unit testing (`test_dispatch.py`), testing scenario matrix, and prototype integration. |
| **Kyaw Zaw Lin (Ben)** | Scrum Master / Project Coordinator + DevOps / Release Coordinator | Agile task board management, milestone planning, System Architecture overview, GitHub Actions CI/CD pipeline (`ci.yml`), release documentation, and deployment evidence. |

## Try it now (offline demo, nothing to install)

1. Open a terminal in this folder and run `npx serve web` (or any static server; for example
   `python3 -m http.server -d web` works too, you only use it as a file server).
   You can also double-click `web/index.html`.
2. Press **Demo admin** or **Demo courier** on the sign-in screen.

Demo data stays in your browser. **Reset demo data** is on the sign-in screen.

## Connect your Supabase project

1. New project: run `supabase/schema.sql` once in the Supabase SQL Editor (same file as before).
   Existing project: do not re-run it.
2. Create Admin and Courier users in Supabase Auth, then link each one to a staff profile:

   ```sql
   INSERT INTO public.users (auth_user_id, name, phone_number, role)
   SELECT id, 'Staff Name', '+62...', 'Admin'   -- or 'Courier'
   FROM auth.users WHERE email = 'staff@example.com';
   ```
3. Open `web/config.js` and fill in `supabaseUrl` and `supabaseKey` (Project Settings, API).
   Use only the **publishable/anon** key. Never a secret or service-role key.
4. `allowedSupabaseUrl` keeps the original safety rule: the app refuses to start unless the URL
   matches it. Change it to your own test project, or set it to `""` when you go live.

Permissions are enforced by the database (row-level security), not by the web page, exactly as
before: couriers only see their own tasks, only admins create orders, proof photos go to the
private `delivery-proofs` bucket.

## Hosting on a phone or the internet

It is a static site: upload the `web` folder to Netlify, Vercel, Cloudflare Pages, GitHub Pages
or any web server. To try it on a phone at the office, run `npx serve web` on the computer and
open `http://<computer-ip>:3000` on the same trusted Wi-Fi. Do not use public Wi-Fi.

## Features (all carried over from the Python version)

- Staff sign-in, Admin and Courier roles
- **Admin**: create order (demo areas Jababeka I/II/III set the zone; Express until 17:00 WIB),
  record outlet intake, mark ready, complete customer pickup at the outlet, assign couriers by date
- Service deadlines start at intake: Express 4 hours, Regular 48 hours, Next day delivers from
  18:00 WIB the next day
- **Courier**: today's tasks grouped by zone and sorted by priority and deadline, start pickup or
  delivery, proof photo (camera or gallery, JPEG/PNG/WebP, max 10 MB) and notes
- WhatsApp: a manual message button (courier picks Indonesian or English), and automatic template
  messages with the proof photo through a Supabase Edge Function
- Everything above in English and Indonesian, including statuses and server error messages

Small additions: "Complete outlet pickup" button (the old demo screen had no button for it),
deadline shown on order cards, a Refresh button, dark mode, and bottom navigation on phones.

## Automatic WhatsApp messages (optional)

The Meta access token must stay secret, so it lives in a Supabase Edge Function
(`supabase/functions/notify-whatsapp`, TypeScript) and not in the web page.

```bash
supabase functions deploy notify-whatsapp
supabase secrets set WHATSAPP_ACCESS_TOKEN=... WHATSAPP_PHONE_NUMBER_ID=... \
  WHATSAPP_API_VERSION=v21.0 WHATSAPP_STATUS_TEMPLATE_NAME=... \
  WHATSAPP_PROOF_TEMPLATE_NAME=... WHATSAPP_LANGUAGE_CODE=id
```

Then set `autoWhatsapp: true` in `web/config.js`. Templates are the same as before: three body
variables (customer name, order code, status text); the proof template has an image header.
The function runs as the signed-in staff member, so database rules still apply. If Meta rejects a
message, the status stays saved and the courier sees a yellow warning.

Note: unlike the Python version, the app cannot check your WhatsApp settings *before* saving a
status; it reports a failed message afterwards.

## Project structure

- `web/`: the app (`index.html`, `config.js`, `css/`, `js/`, bundled fonts and logo)
  - `js/logic.js`: business rules (deadlines, zones, WhatsApp links), shared with tests
  - `js/i18n.js`: all English and Indonesian text
  - `js/store-supabase.js` and `js/store-local.js`: real database and offline demo
- `supabase/schema.sql`: database schema (unchanged); `supabase/functions/notify-whatsapp/`
- `tests/`: unit tests, run with `npm test` (Node 20 or newer)

## Bahasa Indonesia (ringkas)

- Coba langsung: jalankan `npx serve web`, buka alamatnya, lalu tekan **Admin demo** atau **Kurir demo**.
- Ganti bahasa dengan tombol **EN / ID** di bagian atas.
- Untuk Supabase: isi `supabaseUrl` dan `supabaseKey` (kunci publik saja) di `web/config.js`.
  Skema database `supabase/schema.sql` tidak berubah.
- WhatsApp otomatis: lihat bagian "Automatic WhatsApp messages" di atas.
