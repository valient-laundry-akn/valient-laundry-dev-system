/*
 * Valient Laundry - business rules shared by the browser app and the tests.
 * Pure functions only: no DOM, no network. Mirrors the rules that the database
 * functions in supabase/schema.sql enforce (the database stays the source of truth
 * when a real Supabase project is connected; the offline demo store uses these).
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.VLogic = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const WIB_OFFSET_MS = 7 * 3600 * 1000; // Asia/Jakarta, no daylight saving
  const HOUR_MS = 3600 * 1000;

  const SERVICE_TYPES = ["Express", "Regular", "Next Day"];
  const PICKUP_METHODS = ["COURIER_PICKUP", "CUSTOMER_DROPOFF"];
  const RETURN_METHODS = ["COURIER_DELIVERY", "CUSTOMER_PICKUP"];
  const PROOF_REQUIRED_STATUSES = ["Picked up", "Delivered"];
  const NOTIFIABLE_STATUSES = [
    "On the way to pickup",
    "Picked up",
    "On the way to customer",
    "Delivered",
  ];
  const INTAKE_STATUSES = ["Awaiting pickup", "Awaiting drop-off", "Picked up", "At branch"];
  const PROOF_MIME_TYPES = ["image/jpeg", "image/png", "image/webp"];
  const MAX_PROOF_BYTES = 10 * 1024 * 1024;
  const DEMO_AREAS = ["Jababeka I", "Jababeka II", "Jababeka III"];

  // Customer-facing WhatsApp texts. The automatic template uses Indonesian by
  // default; the manual link lets the courier choose either language.
  const STATUS_MESSAGES = {
    id: {
      "On the way to pickup": "Kurir sedang menuju alamat untuk menjemput laundry.",
      "Picked up": "Laundry sudah dijemput kurir.",
      "On the way to customer": "Kurir sedang mengantar laundry ke alamat Anda.",
      Delivered: "Laundry sudah diantar. Terima kasih telah menggunakan Valient Laundry.",
    },
    en: {
      "On the way to pickup": "Our courier is on the way to your address to pick up your laundry.",
      "Picked up": "Your laundry has been picked up by our courier.",
      "On the way to customer": "Our courier is on the way to deliver your laundry.",
      Delivered: "Your laundry has been delivered. Thank you for choosing Valient Laundry.",
    },
  };

  const pad = (n) => String(n).padStart(2, "0");

  /** Calendar/clock parts of an instant, as seen in Jakarta. */
  function wibParts(date) {
    const d = new Date(date.getTime() + WIB_OFFSET_MS);
    return {
      y: d.getUTCFullYear(),
      m: d.getUTCMonth() + 1,
      d: d.getUTCDate(),
      h: d.getUTCHours(),
      mi: d.getUTCMinutes(),
      s: d.getUTCSeconds(),
    };
  }

  /** 'YYYY-MM-DD' of an instant in Jakarta. */
  function wibDate(date) {
    const p = wibParts(date);
    return `${p.y}-${pad(p.m)}-${pad(p.d)}`;
  }

  function addDays(ymd, days) {
    const [y, m, d] = ymd.split("-").map(Number);
    const dt = new Date(Date.UTC(y, m - 1, d + days));
    return `${dt.getUTCFullYear()}-${pad(dt.getUTCMonth() + 1)}-${pad(dt.getUTCDate())}`;
  }

  /** The instant at hh:mm Jakarta time on the given Jakarta date. */
  function wibToDate(ymd, hours = 0, minutes = 0) {
    const [y, m, d] = ymd.split("-").map(Number);
    return new Date(Date.UTC(y, m - 1, d, hours, minutes) - WIB_OFFSET_MS);
  }

  /** Same checks as create_dispatch_order(). Messages match the database wording. */
  function validateServiceRequest(service, pickup, ret, now = new Date()) {
    if (!SERVICE_TYPES.includes(service)) throw new Error("Invalid laundry service.");
    if (!PICKUP_METHODS.includes(pickup)) throw new Error("Invalid pickup method.");
    if (!RETURN_METHODS.includes(ret)) throw new Error("Invalid return method.");
    const p = wibParts(now);
    if (service === "Express" && p.h * 3600 + p.mi * 60 + p.s > 17 * 3600) {
      throw new Error("Express orders are accepted until 17:00 WIB.");
    }
  }

  /** Initial courier tasks for a new order (courier pickup and/or delivery). */
  function initialTasks(service, pickup, ret, now = new Date()) {
    const today = wibDate(now);
    const tasks = [];
    if (pickup === "COURIER_PICKUP") {
      tasks.push({ task_type: "PICKUP", shift_date: today, priority_rank: 1 });
    }
    if (ret === "COURIER_DELIVERY") {
      tasks.push({
        task_type: "DELIVERY",
        shift_date: service === "Next Day" ? addDays(today, 1) : service === "Regular" ? addDays(today, 2) : today,
        priority_rank: service === "Express" ? 1 : service === "Next Day" ? 2 : 3,
      });
    }
    return tasks;
  }

  /**
   * Deadlines that start when laundry reaches the outlet:
   * Express = 4 hours, Regular = 48 hours, Next Day = deliverable from 18:00 WIB next day.
   */
  function computeIntake(service, receivedAt) {
    const local = wibDate(receivedAt);
    const deadline =
      service === "Express"
        ? new Date(receivedAt.getTime() + 4 * HOUR_MS)
        : service === "Regular"
          ? new Date(receivedAt.getTime() + 48 * HOUR_MS)
          : null;
    const eligibleAt = service === "Next Day" ? wibToDate(addDays(local, 1), 18, 0) : receivedAt;
    const deliveryDate =
      service === "Next Day" ? addDays(local, 1) : service === "Regular" ? wibDate(deadline) : local;
    return { deadline, eligibleAt, deliveryDate };
  }

  function relatedOrder(task) {
    let order = task && task.orders;
    if (Array.isArray(order)) order = order.length ? order[0] : null;
    return order && typeof order === "object" ? order : {};
  }

  const cmp = (a, b) => (a < b ? -1 : a > b ? 1 : 0);

  /** Group tasks by zone_area, then sort by priority, deadline, order code, type. */
  function groupTasksByZone(tasks) {
    const grouped = new Map();
    for (const task of tasks) {
      const order = relatedOrder(task);
      if (!order.zone_area) throw new Error("Each courier task must include its order's zone_area.");
      const zone = String(order.zone_area).trim();
      const key = zone.toLowerCase();
      if (!grouped.has(key)) grouped.set(key, { zone_area: zone, tasks: [] });
      grouped.get(key).tasks.push(task);
    }
    const route = [...grouped.keys()].sort().map((key) => grouped.get(key));
    for (const zone of route) {
      zone.tasks.sort((a, b) => {
        const oa = relatedOrder(a);
        const ob = relatedOrder(b);
        return (
          cmp(Number(a.priority_rank ?? 999), Number(b.priority_rank ?? 999)) ||
          cmp(String(oa.service_deadline || oa.delivery_eligible_at || ""), String(ob.service_deadline || ob.delivery_eligible_at || "")) ||
          cmp(oa.order_code || "", ob.order_code || "") ||
          cmp(a.task_type || "", b.task_type || "")
        );
      });
    }
    return route;
  }

  /** Digits only; a leading 0 becomes Indonesia's country code 62. */
  function normalizeWhatsappPhone(phone) {
    let digits = String(phone || "").replace(/\D/g, "");
    if (digits.startsWith("0")) digits = "62" + digits.slice(1);
    if (!digits) throw new Error("Customer phone number is empty or invalid.");
    return digits;
  }

  /** Manual click-to-chat link; used as the fallback when automatic messages are off. */
  function whatsappLink(phone, customerName, orderCode, status, lang = "id") {
    const texts = STATUS_MESSAGES[lang] || STATUS_MESSAGES.id;
    if (!texts[status]) throw new Error(`Status '${status}' does not have a customer message.`);
    const greeting =
      lang === "en"
        ? `Hi ${customerName}, delivery update for order #${orderCode} from Valient Laundry!`
        : `Halo ${customerName}, update pengiriman pesanan #${orderCode} dari Valient Laundry!`;
    return `https://wa.me/${normalizeWhatsappPhone(phone)}?text=${encodeURIComponent(`${greeting}\n${texts[status]}`)}`;
  }

  return {
    SERVICE_TYPES,
    PICKUP_METHODS,
    RETURN_METHODS,
    PROOF_REQUIRED_STATUSES,
    NOTIFIABLE_STATUSES,
    INTAKE_STATUSES,
    PROOF_MIME_TYPES,
    MAX_PROOF_BYTES,
    DEMO_AREAS,
    STATUS_MESSAGES,
    wibParts,
    wibDate,
    addDays,
    wibToDate,
    validateServiceRequest,
    initialTasks,
    computeIntake,
    relatedOrder,
    groupTasksByZone,
    normalizeWhatsappPhone,
    whatsappLink,
  };
});
