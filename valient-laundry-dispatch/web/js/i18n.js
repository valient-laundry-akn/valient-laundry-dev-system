/* English / Indonesian. Add a language by adding one object to `dict`. */
(function () {
  "use strict";

  const dict = {
    en: {
      "app.name": "Valient Laundry",
      "lang.label": "Language",
      "lang.en": "English",
      "lang.id": "Bahasa Indonesia",

      "login.headline": "Laundry done, your time back.",
      "login.intro": "One place for admins to take orders and for couriers to run pickups and deliveries.",
      "login.title": "Sign in",
      "login.hint": "Use your Admin or Courier account.",
      "login.email": "Email address",
      "login.password": "Password",
      "login.submit": "Sign in",
      "login.signingIn": "Signing in…",
      "login.missing": "Enter your email address and password.",
      "login.failed": "Could not sign in: {reason}",
      "login.notStaff": "This account is not set up as Admin or Courier.",
      "login.showPassword": "Show password",
      "login.hidePassword": "Hide password",

      "mode.demo": "Offline demo",
      "mode.demoNote": "Practice data stays in this browser. Nothing is sent anywhere.",
      "mode.demoTry": "Try it with a demo account",
      "mode.demoAdmin": "Demo admin",
      "mode.demoCourier": "Demo courier",
      "mode.demoReset": "Reset demo data",
      "mode.demoResetDone": "Demo data was reset.",
      "mode.test": "Test project",
      "mode.blocked": "Stopped for safety. The Supabase address in config.js is not the allowed test project. Check supabaseUrl and allowedSupabaseUrl.",
      "mode.loadFailed": "Could not load the Supabase library. Check your internet connection and reload.",

      "role.Admin": "Admin",
      "role.Courier": "Courier",
      "top.signedInAs": "Signed in as {name}",
      "top.signOut": "Sign out",
      "top.refresh": "Refresh",

      "nav.new": "New order",
      "nav.process": "Process",
      "nav.assign": "Assign",
      "nav.label": "Admin menu",

      "new.title": "New order",
      "new.subtitle": "Enter the customer's details and pick a pickup area.",
      "new.details": "Order details",
      "new.name": "Customer name",
      "new.phone": "WhatsApp number",
      "new.area": "Pickup area (demo)",
      "new.areaNote": "The zone follows the demo area you pick. It is not an official service boundary.",
      "new.express": "Express service",
      "new.expressNote": "Accepted until 17:00 WIB. Due 4 hours after intake.",
      "new.standard": "Standard service",
      "new.more": "More details",
      "new.address": "Customer address",
      "new.pickupMethod": "How the laundry gets to us",
      "new.returnMethod": "How the customer gets it back",
      "new.weight": "Weight (kg)",
      "new.price": "Total price (Rp)",
      "new.optIn": "Customer agreed to WhatsApp updates",
      "new.optInNote": "Automatic messages are only sent when the WhatsApp function is set up.",
      "new.confirm": "I understand this order is for practice only.",
      "new.submit": "Create order",
      "new.creating": "Creating…",
      "new.needConfirm": "Tick the box to confirm this order is for practice only.",
      "new.needFields": "Fill in the customer name, number and address.",
      "new.needNumbers": "Enter a weight of at least 0.1 kg and a price of 0 or more.",
      "new.created": "Order {code} created. Status: {status}.",
      "new.assignHint": "If a courier is needed, assign the order on the Assign tab.",
      "new.failed": "Could not create the order: {reason}",
      "new.defaultName": "PRACTICE - DO NOT PROCESS",
      "new.defaultAddress": "PRACTICE ADDRESS",

      "pickup.COURIER_PICKUP": "Courier picks up",
      "pickup.CUSTOMER_DROPOFF": "Customer drops off at the outlet",
      "return.COURIER_DELIVERY": "Courier delivers",
      "return.CUSTOMER_PICKUP": "Customer collects at the outlet",

      "service.Express": "Express",
      "service.Regular": "Regular",
      "service.Next Day": "Next day",
      "service.other": "Other service",

      "status.Awaiting pickup": "Waiting for pickup",
      "status.Awaiting drop-off": "Waiting for customer drop-off",
      "status.On the way to pickup": "Courier heading to pickup",
      "status.Picked up": "Picked up",
      "status.At branch": "Received at outlet",
      "status.Processing": "Being washed",
      "status.Ready for delivery": "Ready for delivery",
      "status.On the way to customer": "Courier is delivering",
      "status.Delivered": "Delivered",
      "status.Cancelled": "Cancelled",
      "status.unknown": "Unknown status",

      "task.PICKUP": "Pickup",
      "task.DELIVERY": "Delivery",
      "task.other": "Task",

      "process.title": "Process orders",
      "process.subtitle": "Record laundry arriving at the outlet and mark it ready.",
      "process.empty": "No orders yet. Create a practice order first.",
      "process.intake": "Record outlet intake",
      "process.ready": "Mark ready for delivery",
      "process.collected": "Complete outlet pickup",
      "process.noAction": "Nothing for the admin to do at this status.",
      "process.updated": "Order {code} updated.",
      "process.failed": "Could not update the order: {reason}",
      "process.loadFailed": "Could not load orders: {reason}",
      "process.due": "Due {when}",
      "process.from": "Delivery from {when}",
      "process.collectNote": "Customer collects at the outlet",

      "assign.title": "Assign couriers",
      "assign.subtitle": "Choose a courier for each unassigned task.",
      "assign.date": "Task date",
      "assign.courier": "Courier",
      "assign.submit": "Assign courier",
      "assign.empty": "No unassigned tasks on this date.",
      "assign.noCouriers": "No courier profiles yet. Create a courier account and link it to a courier profile first.",
      "assign.done": "{code} assigned to {name}.",
      "assign.failed": "Could not assign the courier: {reason}",
      "assign.loadFailed": "Could not load tasks: {reason}",

      "courier.title": "Task list",
      "courier.summary": "{date}: {count} waiting",
      "courier.empty": "No tasks for today. Ask an admin to assign tasks to you.",
      "courier.priority": "Priority {n}",
      "courier.openPickup": "View pickup",
      "courier.openDelivery": "View delivery",
      "courier.loadFailed": "Could not load tasks: {reason}",
      "courier.back": "Back to tasks",
      "courier.detail": "Task details",
      "courier.pickFrom": "Pick up from",
      "courier.deliverTo": "Deliver to",
      "courier.startPickup": "Start pickup",
      "courier.startDelivery": "Start delivery",
      "courier.noAction": "No courier action for this status.",
      "courier.updated": "Order {code} updated: {status}.",
      "courier.updateFailed": "Could not update the task: {reason}",
      "courier.notifyFailed": "Order {code} updated, but the WhatsApp message could not be sent: {reason}",
      "courier.whatsapp": "Message customer on WhatsApp",
      "courier.waLang": "Message language",
      "courier.waFailed": "Could not build the WhatsApp link: {reason}",
      "courier.stepper": "Progress",

      "proof.hint": "Take a proof photo with your phone camera or choose one from your gallery.",
      "proof.camera": "Take photo",
      "proof.gallery": "Choose from gallery",
      "proof.retake": "Change photo",
      "proof.notes": "Notes (optional)",
      "proof.confirm": "Confirm completed",
      "proof.confirming": "Saving…",
      "proof.required": "A proof photo is required to complete this task.",
      "proof.type": "The proof photo must be a JPEG, PNG or WebP image.",
      "proof.size": "The proof photo must be 10 MB or smaller.",
      "proof.label": "Proof photo",

      "common.loading": "Loading…",
      "common.weight": "{kg} kg",
      "common.opening": "Opening…",

      "dberr.generic": "Something went wrong. Try again.",
    },

    id: {
      "app.name": "Valient Laundry",
      "lang.label": "Bahasa",
      "lang.en": "English",
      "lang.id": "Bahasa Indonesia",

      "login.headline": "Laundry beres, waktumu balik.",
      "login.intro": "Satu tempat untuk Admin mencatat pesanan dan Kurir menjalankan penjemputan serta pengantaran.",
      "login.title": "Masuk",
      "login.hint": "Gunakan akun Admin atau Kurir.",
      "login.email": "Alamat email",
      "login.password": "Kata sandi",
      "login.submit": "Masuk",
      "login.signingIn": "Sedang masuk…",
      "login.missing": "Masukkan alamat email dan kata sandi.",
      "login.failed": "Gagal masuk: {reason}",
      "login.notStaff": "Akun ini belum diatur sebagai Admin atau Kurir.",
      "login.showPassword": "Tampilkan kata sandi",
      "login.hidePassword": "Sembunyikan kata sandi",

      "mode.demo": "Demo offline",
      "mode.demoNote": "Data latihan hanya tersimpan di peramban ini. Tidak ada yang dikirim ke mana pun.",
      "mode.demoTry": "Coba dengan akun demo",
      "mode.demoAdmin": "Admin demo",
      "mode.demoCourier": "Kurir demo",
      "mode.demoReset": "Atur ulang data demo",
      "mode.demoResetDone": "Data demo sudah diatur ulang.",
      "mode.test": "Proyek uji",
      "mode.blocked": "Dihentikan demi keamanan. Alamat Supabase di config.js bukan proyek uji yang diizinkan. Periksa supabaseUrl dan allowedSupabaseUrl.",
      "mode.loadFailed": "Pustaka Supabase tidak dapat dimuat. Periksa koneksi internet lalu muat ulang.",

      "role.Admin": "Admin",
      "role.Courier": "Kurir",
      "top.signedInAs": "Masuk sebagai {name}",
      "top.signOut": "Keluar",
      "top.refresh": "Muat ulang",

      "nav.new": "Pesanan baru",
      "nav.process": "Proses",
      "nav.assign": "Penugasan",
      "nav.label": "Menu Admin",

      "new.title": "Pesanan baru",
      "new.subtitle": "Masukkan data pelanggan dan pilih kawasan penjemputan.",
      "new.details": "Rincian pesanan",
      "new.name": "Nama pelanggan",
      "new.phone": "Nomor WhatsApp",
      "new.area": "Kawasan penjemputan (demo)",
      "new.areaNote": "Zona mengikuti kawasan demo yang dipilih. Ini bukan batas wilayah layanan resmi.",
      "new.express": "Layanan ekspres",
      "new.expressNote": "Diterima hingga pukul 17.00 WIB. Batas waktu 4 jam sejak penerimaan.",
      "new.standard": "Layanan standar",
      "new.more": "Rincian lainnya",
      "new.address": "Alamat pelanggan",
      "new.pickupMethod": "Cara cucian sampai ke kami",
      "new.returnMethod": "Cara pelanggan menerima kembali",
      "new.weight": "Berat (kg)",
      "new.price": "Total harga (Rp)",
      "new.optIn": "Pelanggan setuju menerima pembaruan WhatsApp",
      "new.optInNote": "Pesan otomatis hanya terkirim jika fungsi WhatsApp sudah disiapkan.",
      "new.confirm": "Saya memahami bahwa pesanan ini hanya untuk latihan.",
      "new.submit": "Buat pesanan",
      "new.creating": "Membuat…",
      "new.needConfirm": "Centang kotak untuk memastikan pesanan ini hanya untuk latihan.",
      "new.needFields": "Lengkapi nama pelanggan, nomor, dan alamat.",
      "new.needNumbers": "Masukkan berat minimal 0,1 kg dan harga 0 atau lebih.",
      "new.created": "Pesanan {code} berhasil dibuat. Status: {status}.",
      "new.assignHint": "Jika memerlukan Kurir, tugaskan pesanan di tab Penugasan.",
      "new.failed": "Gagal membuat pesanan: {reason}",
      "new.defaultName": "SIMULASI - JANGAN DIPROSES",
      "new.defaultAddress": "ALAMAT SIMULASI",

      "pickup.COURIER_PICKUP": "Kurir menjemput",
      "pickup.CUSTOMER_DROPOFF": "Pelanggan antar ke outlet",
      "return.COURIER_DELIVERY": "Kurir mengantar",
      "return.CUSTOMER_PICKUP": "Pelanggan ambil di outlet",

      "service.Express": "Ekspres",
      "service.Regular": "Reguler",
      "service.Next Day": "Hari berikutnya",
      "service.other": "Layanan lainnya",

      "status.Awaiting pickup": "Menunggu penjemputan",
      "status.Awaiting drop-off": "Menunggu pelanggan mengantar",
      "status.On the way to pickup": "Kurir menuju lokasi penjemputan",
      "status.Picked up": "Sudah dijemput",
      "status.At branch": "Sudah diterima di outlet",
      "status.Processing": "Sedang diproses",
      "status.Ready for delivery": "Siap diantar",
      "status.On the way to customer": "Kurir sedang mengantar pesanan",
      "status.Delivered": "Sudah diantar",
      "status.Cancelled": "Dibatalkan",
      "status.unknown": "Status belum diketahui",

      "task.PICKUP": "Penjemputan",
      "task.DELIVERY": "Pengantaran",
      "task.other": "Tugas",

      "process.title": "Proses pesanan",
      "process.subtitle": "Catat penerimaan cucian di outlet dan tandai pesanan yang siap.",
      "process.empty": "Belum ada pesanan. Buat pesanan latihan terlebih dahulu.",
      "process.intake": "Catat penerimaan di outlet",
      "process.ready": "Tandai siap diantar",
      "process.collected": "Selesaikan pengambilan di outlet",
      "process.noAction": "Belum ada tindakan Admin untuk status ini.",
      "process.updated": "Pesanan {code} berhasil diperbarui.",
      "process.failed": "Gagal memperbarui pesanan: {reason}",
      "process.loadFailed": "Gagal memuat pesanan: {reason}",
      "process.due": "Batas waktu {when}",
      "process.from": "Antar mulai {when}",
      "process.collectNote": "Pelanggan mengambil di outlet",

      "assign.title": "Penugasan kurir",
      "assign.subtitle": "Pilih kurir untuk setiap tugas yang belum ditugaskan.",
      "assign.date": "Tanggal tugas",
      "assign.courier": "Kurir",
      "assign.submit": "Tugaskan kurir",
      "assign.empty": "Tidak ada tugas yang belum ditugaskan pada tanggal ini.",
      "assign.noCouriers": "Profil Kurir belum tersedia. Buat akun Kurir dan hubungkan dengan profil Kurir terlebih dahulu.",
      "assign.done": "{code} ditugaskan kepada {name}.",
      "assign.failed": "Gagal menugaskan kurir: {reason}",
      "assign.loadFailed": "Gagal memuat tugas: {reason}",

      "courier.title": "Daftar tugas",
      "courier.summary": "{date}: {count} tugas menunggu",
      "courier.empty": "Belum ada tugas hari ini. Minta Admin menugaskan tugas kepadamu.",
      "courier.priority": "Prioritas {n}",
      "courier.openPickup": "Lihat penjemputan",
      "courier.openDelivery": "Lihat pengantaran",
      "courier.loadFailed": "Gagal memuat daftar tugas: {reason}",
      "courier.back": "Kembali ke daftar tugas",
      "courier.detail": "Rincian tugas",
      "courier.pickFrom": "Jemput dari",
      "courier.deliverTo": "Antar ke",
      "courier.startPickup": "Mulai penjemputan",
      "courier.startDelivery": "Mulai pengantaran",
      "courier.noAction": "Belum ada tindakan Kurir untuk status ini.",
      "courier.updated": "Pesanan {code} diperbarui: {status}.",
      "courier.updateFailed": "Gagal memperbarui tugas: {reason}",
      "courier.notifyFailed": "Pesanan {code} sudah diperbarui, tetapi pesan WhatsApp gagal dikirim: {reason}",
      "courier.whatsapp": "Hubungi pelanggan lewat WhatsApp",
      "courier.waLang": "Bahasa pesan",
      "courier.waFailed": "Gagal membuat tautan WhatsApp: {reason}",
      "courier.stepper": "Kemajuan",

      "proof.hint": "Ambil foto bukti dengan kamera ponsel atau pilih dari galeri.",
      "proof.camera": "Ambil foto",
      "proof.gallery": "Pilih dari galeri",
      "proof.retake": "Ganti foto",
      "proof.notes": "Catatan (opsional)",
      "proof.confirm": "Konfirmasi selesai",
      "proof.confirming": "Menyimpan…",
      "proof.required": "Foto bukti wajib diunggah untuk menyelesaikan tugas.",
      "proof.type": "Foto bukti harus berformat JPEG, PNG, atau WebP.",
      "proof.size": "Foto bukti harus berukuran 10 MB atau lebih kecil.",
      "proof.label": "Foto bukti",

      "common.loading": "Memuat…",
      "common.weight": "{kg} kg",
      "common.opening": "Membuka…",

      "dberr.generic": "Terjadi kesalahan. Coba lagi.",
    },
  };

  // Server (database) error messages are English; show them in the chosen language.
  const dbErrorsId = {
    "Only admins can create orders.": "Hanya Admin yang dapat membuat pesanan.",
    "Invalid laundry service.": "Layanan laundry tidak valid.",
    "Invalid pickup method.": "Metode penjemputan tidak valid.",
    "Invalid return method.": "Metode pengembalian tidak valid.",
    "Express orders are accepted until 17:00 WIB.": "Pesanan ekspres diterima hingga pukul 17.00 WIB.",
    "Only admins can record outlet intake.": "Hanya Admin yang dapat mencatat penerimaan di outlet.",
    "Order not found.": "Pesanan tidak ditemukan.",
    "Laundry has already been received.": "Cucian sudah tercatat diterima.",
    "Only admins can mark an order ready.": "Hanya Admin yang dapat menandai pesanan siap.",
    "Order is not being processed.": "Pesanan sedang tidak diproses.",
    "Sign in as an admin or courier first.": "Masuk sebagai Admin atau Kurir terlebih dahulu.",
    "Invalid courier progress status.": "Status kemajuan kurir tidak valid.",
    "Courier task is required.": "Tugas kurir wajib ada.",
    "Matching courier task not found.": "Tugas kurir yang sesuai tidak ditemukan.",
    "This task is not assigned to the signed-in courier.": "Tugas ini tidak ditugaskan kepada kurir yang sedang masuk.",
    "Order is not awaiting courier pickup.": "Pesanan tidak sedang menunggu dijemput kurir.",
    "Courier must start the pickup route first.": "Kurir harus memulai penjemputan terlebih dahulu.",
    "Order is not ready for courier delivery.": "Pesanan belum siap diantar kurir.",
    "This order is not eligible for delivery yet.": "Pesanan ini belum dapat diantar.",
    "Courier must start the delivery route first.": "Kurir harus memulai pengantaran terlebih dahulu.",
    "A task and proof photo are required for this status.": "Tugas dan foto bukti wajib untuk status ini.",
    "Proof photo path does not match the order and task.": "Lokasi foto bukti tidak sesuai dengan pesanan dan tugas.",
    "Only admins can complete an outlet pickup.": "Hanya Admin yang dapat menyelesaikan pengambilan di outlet.",
    "Order is not ready for customer pickup.": "Pesanan belum siap diambil pelanggan.",
    "Invalid login credentials": "Email atau kata sandi salah.",
    "Customer phone number is empty or invalid.": "Nomor telepon pelanggan kosong atau tidak valid.",
  };

  const LANGS = ["en", "id"];
  const STORAGE_KEY = "valient.lang";

  function detect() {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (LANGS.includes(saved)) return saved;
    } catch (e) { /* storage may be blocked */ }
    const nav = (navigator.language || "en").toLowerCase();
    return nav.startsWith("id") || nav.startsWith("in") ? "id" : "en";
  }

  let lang = detect();

  function t(key, vars) {
    let text = (dict[lang] && dict[lang][key]) ?? dict.en[key] ?? key;
    if (vars) text = text.replace(/\{(\w+)\}/g, (_, name) => (vars[name] == null ? "" : vars[name]));
    return text;
  }

  /** Translate a server error message; unknown messages are shown as they are. */
  function dbError(error) {
    const message = (error && error.message) || String(error || "");
    if (lang === "id" && dbErrorsId[message]) return dbErrorsId[message];
    return message || t("dberr.generic");
  }

  function setLang(next) {
    if (!LANGS.includes(next)) return;
    lang = next;
    document.documentElement.lang = next;
    try { localStorage.setItem(STORAGE_KEY, next); } catch (e) { /* ignore */ }
  }

  function formatMoney(value) {
    return "Rp " + new Intl.NumberFormat(lang === "id" ? "id-ID" : "en-US").format(Math.round(Number(value) || 0));
  }

  function formatDateTime(value) {
    if (!value) return "";
    const date = new Date(value);
    if (isNaN(date)) return "";
    return (
      new Intl.DateTimeFormat(lang === "id" ? "id-ID" : "en-GB", {
        day: "numeric",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
        hour12: false,
        timeZone: "Asia/Jakarta",
      }).format(date) + " WIB"
    );
  }

  function formatDate(ymd) {
    const [y, m, d] = String(ymd).split("-").map(Number);
    if (!y) return ymd;
    return new Intl.DateTimeFormat(lang === "id" ? "id-ID" : "en-GB", {
      weekday: "short",
      day: "numeric",
      month: "short",
      timeZone: "UTC",
    }).format(new Date(Date.UTC(y, m - 1, d)));
  }

  document.documentElement.lang = lang;

  window.VI18n = {
    t,
    dbError,
    setLang,
    getLang: () => lang,
    LANGS,
    formatMoney,
    formatDateTime,
    formatDate,
    dict,
  };
})();
