"""Indonesian / English text for the staff demo.

Every screen asks this module for its text with ``t("key")``. Database values
(order statuses, service types, pickup methods) never change with the language;
only the labels shown on screen do.
"""

from __future__ import annotations

import streamlit as st

LANGS = ("id", "en")
DEFAULT_LANG = "id"
LANG_BUTTON_LABELS = {"id": "Indonesia", "en": "English"}

STRINGS: dict[str, dict[str, str]] = {
    "id": {
        # App shell
        "page_title": "Demo Valient Laundry",
        "lang_label": "Bahasa",
        "err_unsafe": (
            "Demo dihentikan demi keamanan. Pastikan berkas .env.staging berisi "
            "alamat proyek uji yang benar."
        ),
        "err_missing_key": "Masukkan kunci publik Supabase proyek uji pada berkas .env.staging.",
        # Login
        "hero_kicker": "DEMO OPERASIONAL",
        "hero_title": "Laundry beres,<br>waktumu balik.",
        "hero_body": (
            "Lihat alur kerja Valient Laundry untuk Admin Pengelola dan Kurir. "
            "Halaman ini khusus untuk simulasi, terpisah dari situs utama."
        ),
        "step1_tag": "01 · MASUK",
        "step1_title": "Akun Admin atau Kurir",
        "step1_desc": "Masuk dengan akun demo sesuai peran.",
        "step2_tag": "02 · PENUGASAN",
        "step2_title": "Admin kelola pesanan",
        "step2_desc": "Buat pesanan contoh dan tugaskan penjemputan.",
        "step3_tag": "03 · ANTAR",
        "step3_title": "Kurir jalankan tugas",
        "step3_desc": "Lihat antrean, hubungi pelanggan, dan unggah bukti.",
        "env_pill": "LINGKUNGAN DEMO",
        "login_title": "Masuk ke dashboard",
        "login_caption": "Gunakan akun Admin atau Kurir demo.",
        "email": "Alamat email",
        "password": "Kata sandi",
        "login_button": "Masuk ke dashboard",
        "login_missing": "Masukkan alamat email dan kata sandi.",
        "login_failed": "Gagal masuk: {error}",
        # Dashboard shell
        "role_Admin": "ADMIN",
        "role_Courier": "KURIR",
        "topbar_Admin": "Pengelola pesanan",
        "topbar_Courier": "Tugas lapangan",
        "signed_in_as": "Masuk sebagai {name}",
        "sign_out": "Keluar",
        "unsupported_role": "Profil ini tidak memiliki peran Admin atau Kurir yang didukung.",
        "admin_menu": "Menu Admin",
        "menu_new": "Pesanan baru",
        "menu_process": "Proses pesanan",
        "menu_assign": "Penugasan",
        # Generic fallbacks
        "customer_default": "Pelanggan",
        "order_default": "Pesanan",
        "zone_default": "Zona",
        "zone_unavailable": "Zona tidak tersedia",
        # Order statuses
        "status_Awaiting pickup": "Menunggu penjemputan",
        "status_Awaiting drop-off": "Menunggu pelanggan mengantar",
        "status_On the way to pickup": "Kurir menuju lokasi penjemputan",
        "status_Picked up": "Sudah dijemput",
        "status_At branch": "Sudah diterima di outlet",
        "status_Processing": "Sedang diproses",
        "status_Ready for delivery": "Siap diantar",
        "status_On the way to customer": "Kurir sedang mengantar pesanan",
        "status_Delivered": "Sudah diantar",
        "status_unknown": "Status belum diketahui",
        # Services, tasks, methods
        "service_Express": "Ekspres",
        "service_Regular": "Reguler",
        "service_Next Day": "Hari berikutnya",
        "service_other": "Layanan lainnya",
        "task_PICKUP": "Penjemputan",
        "task_DELIVERY": "Pengantaran",
        "task_other": "Tugas",
        "pickup_COURIER_PICKUP": "Kurir menjemput",
        "pickup_CUSTOMER_DROPOFF": "Pelanggan antar ke outlet",
        "return_COURIER_DELIVERY": "Kurir mengantar",
        "return_CUSTOMER_PICKUP": "Pelanggan ambil di outlet",
        # New order
        "new_title": "Pesanan baru",
        "new_subtitle": "Masukkan data pelanggan dan pilih kawasan penjemputan.",
        "order_details": "Rincian pesanan",
        "customer_name": "Nama pelanggan",
        "customer_phone": "Nomor WhatsApp",
        "pickup_area": "Kawasan penjemputan (demo)",
        "zone_caption": "Zona mengikuti kawasan demo yang dipilih; pilihan ini bukan batas wilayah resmi.",
        "express_toggle": "Layanan ekspres",
        "standard_service": "Layanan standar",
        "more_details": "Rincian lainnya",
        "address": "Alamat pelanggan",
        "pickup_method": "Metode penjemputan",
        "return_method": "Metode pengembalian",
        "weight": "Berat (kg)",
        "price": "Total harga (Rp)",
        "confirm_sim": "Saya memahami bahwa pesanan ini hanya untuk simulasi.",
        "create_order": "Buat pesanan",
        "confirm_required": "Konfirmasi bahwa pesanan ini hanya untuk simulasi.",
        "fill_all": "Lengkapi semua data pelanggan dan penjemputan.",
        "create_failed": "Gagal membuat pesanan: {error}",
        "order_created": "Pesanan {code} berhasil dibuat · status: {status}.",
        "assign_hint": "Jika memerlukan Kurir, tugaskan pesanan melalui menu Penugasan.",
        # Assignment
        "assign_title": "Penugasan kurir",
        "assign_subtitle": "Pilih kurir untuk tugas yang belum ditugaskan.",
        "shift_date": "Tanggal tugas",
        "assign_load_failed": "Gagal memuat tugas penugasan: {error}",
        "no_couriers": (
            "Profil Kurir belum tersedia. Buat akun Kurir dan hubungkan dengan "
            "profil Kurir sebelum menugaskan pekerjaan."
        ),
        "no_unassigned": "Tidak ada tugas yang belum ditugaskan pada tanggal ini.",
        "courier": "Kurir",
        "assign_button": "Tugaskan kurir",
        "assign_failed": "Gagal menugaskan kurir: {error}",
        "assigned_flash": "Tugas {code} ditugaskan kepada {name}.",
        "metric_pickups": "Penjemputan",
        "metric_deliveries": "Pengantaran",
        # Order processing
        "process_title": "Proses pesanan",
        "process_subtitle": "Catat penerimaan di outlet dan tandai pesanan yang siap diantar.",
        "orders_load_failed": "Gagal memuat pesanan: {error}",
        "no_orders": "Belum ada pesanan untuk diproses. Buat pesanan demo terlebih dahulu.",
        "order_caption": "PESANAN #{code} · {service}",
        "current_status": "Status saat ini",
        "action_receive": "Catat penerimaan di outlet",
        "action_ready": "Tandai siap diantar",
        "no_admin_action": "Belum ada tindakan Admin untuk status ini.",
        "order_update_failed": "Gagal memperbarui pesanan: {error}",
        "order_updated": "Pesanan {code} berhasil diperbarui.",
        "metric_to_receive": "Perlu diterima",
        "metric_processing": "Sedang diproses",
        "metric_ready": "Siap diantar",
        # Courier list
        "tasks_title": "Daftar tugas",
        "tasks_subtitle": "{date} · {count} tugas menunggu",
        "no_courier_tasks": "Belum ada tugas untuk tanggal ini. Minta Admin menugaskan tugas kepadamu.",
        "tasks_load_failed": "Gagal memuat daftar tugas: {error}",
        "priority": "Prioritas #{rank} · {task}",
        "view_pickup": "Lihat penjemputan",
        "view_delivery": "Lihat pengantaran",
        # Courier task detail
        "back_to_list": "← Kembali ke daftar tugas",
        "task_caption": "PESANAN #{code} · {task}",
        "task_detail_title": "Rincian tugas",
        "deliver_to": "Antar ke",
        "pickup_from": "Jemput dari",
        "whatsapp_failed": "Gagal membuat tautan WhatsApp: {error}",
        "contact_whatsapp": "Hubungi pelanggan melalui WhatsApp",
        "start_pickup": "Mulai penjemputan",
        "start_delivery": "Mulai pengantaran",
        "no_courier_action": "Belum ada tindakan Kurir untuk tugas dengan status ini.",
        "proof_hint": "Ambil foto bukti dengan kamera ponsel atau pilih dari galeri.",
        "proof_photo": "Foto bukti",
        "proof_gallery": "Pilih foto dari galeri",
        "proof_notes": "Catatan (opsional)",
        "proof_confirm": "Konfirmasi penyelesaian",
        "proof_bad_format": "Foto bukti harus berformat JPEG, PNG, atau WebP.",
        "proof_required": "Foto bukti wajib diunggah untuk menyelesaikan tugas.",
        "task_update_failed": "Gagal memperbarui tugas: {error}",
        "courier_flash": "Pesanan {code} diperbarui: {status}.",
    },
    "en": {
        # App shell
        "page_title": "Valient Laundry Demo",
        "lang_label": "Language",
        "err_unsafe": (
            "Demo stopped for safety. Check that .env.staging contains the "
            "correct test project address."
        ),
        "err_missing_key": "Add the test project's Supabase public key to .env.staging.",
        # Login
        "hero_kicker": "OPERATIONS DEMO",
        "hero_title": "Laundry sorted,<br>your time back.",
        "hero_body": (
            "See how Valient Laundry works for Admin managers and Couriers. "
            "This page is for simulation only and is separate from the main site."
        ),
        "step1_tag": "01 · SIGN IN",
        "step1_title": "Admin or Courier account",
        "step1_desc": "Sign in with the demo account for your role.",
        "step2_tag": "02 · ASSIGN",
        "step2_title": "Admin manages orders",
        "step2_desc": "Create sample orders and assign pickups.",
        "step3_tag": "03 · DELIVER",
        "step3_title": "Courier runs the tasks",
        "step3_desc": "See the queue, contact customers, and upload proof.",
        "env_pill": "DEMO ENVIRONMENT",
        "login_title": "Sign in to the dashboard",
        "login_caption": "Use a demo Admin or Courier account.",
        "email": "Email address",
        "password": "Password",
        "login_button": "Sign in to the dashboard",
        "login_missing": "Enter your email address and password.",
        "login_failed": "Sign-in failed: {error}",
        # Dashboard shell
        "role_Admin": "ADMIN",
        "role_Courier": "COURIER",
        "topbar_Admin": "Order manager",
        "topbar_Courier": "Field tasks",
        "signed_in_as": "Signed in as {name}",
        "sign_out": "Sign out",
        "unsupported_role": "This profile does not have a supported Admin or Courier role.",
        "admin_menu": "Admin menu",
        "menu_new": "New order",
        "menu_process": "Process orders",
        "menu_assign": "Assignments",
        # Generic fallbacks
        "customer_default": "Customer",
        "order_default": "Order",
        "zone_default": "Zone",
        "zone_unavailable": "Zone not available",
        # Order statuses
        "status_Awaiting pickup": "Awaiting pickup",
        "status_Awaiting drop-off": "Awaiting customer drop-off",
        "status_On the way to pickup": "Courier heading to pickup",
        "status_Picked up": "Picked up",
        "status_At branch": "Received at outlet",
        "status_Processing": "Being processed",
        "status_Ready for delivery": "Ready for delivery",
        "status_On the way to customer": "Courier on the way",
        "status_Delivered": "Delivered",
        "status_unknown": "Status unknown",
        # Services, tasks, methods
        "service_Express": "Express",
        "service_Regular": "Regular",
        "service_Next Day": "Next day",
        "service_other": "Other service",
        "task_PICKUP": "Pickup",
        "task_DELIVERY": "Delivery",
        "task_other": "Task",
        "pickup_COURIER_PICKUP": "Courier picks up",
        "pickup_CUSTOMER_DROPOFF": "Customer drops off at outlet",
        "return_COURIER_DELIVERY": "Courier delivers",
        "return_CUSTOMER_PICKUP": "Customer collects at outlet",
        # New order
        "new_title": "New order",
        "new_subtitle": "Enter the customer's details and choose the pickup area.",
        "order_details": "Order details",
        "customer_name": "Customer name",
        "customer_phone": "WhatsApp number",
        "pickup_area": "Pickup area (demo)",
        "zone_caption": "The zone follows the demo area you pick. It is not an official service boundary.",
        "express_toggle": "Express service",
        "standard_service": "Standard service",
        "more_details": "More details",
        "address": "Customer address",
        "pickup_method": "Pickup method",
        "return_method": "Return method",
        "weight": "Weight (kg)",
        "price": "Total price (Rp)",
        "confirm_sim": "I understand this order is for simulation only.",
        "create_order": "Create order",
        "confirm_required": "Confirm that this order is for simulation only.",
        "fill_all": "Fill in all customer and pickup details.",
        "create_failed": "Could not create the order: {error}",
        "order_created": "Order {code} created · status: {status}.",
        "assign_hint": "If a Courier is needed, assign the order from the Assignments menu.",
        # Assignment
        "assign_title": "Courier assignments",
        "assign_subtitle": "Choose a courier for each unassigned task.",
        "shift_date": "Task date",
        "assign_load_failed": "Could not load assignment tasks: {error}",
        "no_couriers": (
            "No Courier profiles yet. Create a Courier account and link it to a "
            "Courier profile before assigning work."
        ),
        "no_unassigned": "No unassigned tasks for this date.",
        "courier": "Courier",
        "assign_button": "Assign courier",
        "assign_failed": "Could not assign the courier: {error}",
        "assigned_flash": "Task {code} assigned to {name}.",
        "metric_pickups": "Pickups",
        "metric_deliveries": "Deliveries",
        # Order processing
        "process_title": "Process orders",
        "process_subtitle": "Log laundry received at the outlet and mark orders ready for delivery.",
        "orders_load_failed": "Could not load orders: {error}",
        "no_orders": "No orders to process yet. Create a demo order first.",
        "order_caption": "ORDER #{code} · {service}",
        "current_status": "Current status",
        "action_receive": "Log receipt at outlet",
        "action_ready": "Mark ready for delivery",
        "no_admin_action": "No Admin action for this status yet.",
        "order_update_failed": "Could not update the order: {error}",
        "order_updated": "Order {code} updated.",
        "metric_to_receive": "To receive",
        "metric_processing": "In process",
        "metric_ready": "Ready for delivery",
        # Courier list
        "tasks_title": "Task list",
        "tasks_subtitle": "{date} · {count} tasks waiting",
        "no_courier_tasks": "No tasks for this date yet. Ask an Admin to assign tasks to you.",
        "tasks_load_failed": "Could not load the task list: {error}",
        "priority": "Priority #{rank} · {task}",
        "view_pickup": "View pickup",
        "view_delivery": "View delivery",
        # Courier task detail
        "back_to_list": "← Back to task list",
        "task_caption": "ORDER #{code} · {task}",
        "task_detail_title": "Task details",
        "deliver_to": "Deliver to",
        "pickup_from": "Pick up from",
        "whatsapp_failed": "Could not build the WhatsApp link: {error}",
        "contact_whatsapp": "Contact customer on WhatsApp",
        "start_pickup": "Start pickup",
        "start_delivery": "Start delivery",
        "no_courier_action": "No Courier action for a task in this status.",
        "proof_hint": "Take a proof photo with your phone camera or choose one from your gallery.",
        "proof_photo": "Proof photo",
        "proof_gallery": "Choose a photo from your gallery",
        "proof_notes": "Notes (optional)",
        "proof_confirm": "Confirm completion",
        "proof_bad_format": "The proof photo must be a JPEG, PNG, or WebP file.",
        "proof_required": "A proof photo is required to complete the task.",
        "task_update_failed": "Could not update the task: {error}",
        "courier_flash": "Order {code} updated: {status}.",
    },
}


def current_lang() -> str:
    lang = st.session_state.get("ui_lang", DEFAULT_LANG)
    return lang if lang in LANGS else DEFAULT_LANG


def translate(lang: str, key: str, **values: object) -> str:
    text = STRINGS.get(lang, {}).get(key)
    if text is None:
        text = STRINGS[DEFAULT_LANG].get(key, key)
    return text.format(**values) if values else text


def t(key: str, **values: object) -> str:
    return translate(current_lang(), key, **values)


def format_rupiah(amount: float | int | None) -> str:
    """Rp 40.000 in Indonesian, Rp 40,000 in English."""
    whole = f"{int(amount or 0):,}"
    if current_lang() == "id":
        whole = whole.replace(",", ".")
    return f"Rp {whole}"


def _sync_language() -> None:
    choice = st.session_state.get("lang_choice")
    if choice in LANGS:
        st.session_state["ui_lang"] = choice


def render_language_switch() -> None:
    """Two-option switch. Clicking the active option keeps it selected."""
    if st.session_state.get("lang_choice") not in LANGS:
        st.session_state["lang_choice"] = current_lang()
    st.segmented_control(
        t("lang_label"),
        list(LANGS),
        format_func=lambda code: LANG_BUTTON_LABELS[code],
        key="lang_choice",
        on_change=_sync_language,
        label_visibility="collapsed",
    )
