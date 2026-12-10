import test from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { buildTemplatePayload, normalizePhone } from "../supabase/functions/notify-whatsapp/whatsapp.mjs";

const require = createRequire(import.meta.url);
const L = require("../web/js/logic.js");

// WIB = UTC+7, so 17:00 WIB is 10:00Z.
const wib = (y, m, d, h = 0, mi = 0, s = 0) => new Date(Date.UTC(y, m - 1, d, h - 7, mi, s));

test("Express is accepted until 17:00 WIB and rejected after", () => {
  L.validateServiceRequest("Express", "COURIER_PICKUP", "COURIER_DELIVERY", wib(2026, 12, 7, 17, 0));
  assert.throws(
    () => L.validateServiceRequest("Express", "COURIER_PICKUP", "COURIER_DELIVERY", wib(2026, 12, 7, 17, 1)),
    /17:00 WIB/,
  );
  // Regular is never cut off.
  L.validateServiceRequest("Regular", "COURIER_PICKUP", "COURIER_DELIVERY", wib(2026, 12, 7, 23, 0));
});

test("rejects unknown service, pickup and return methods", () => {
  assert.throws(() => L.validateServiceRequest("Fast", "COURIER_PICKUP", "COURIER_DELIVERY"), /service/);
  assert.throws(() => L.validateServiceRequest("Regular", "TELEPORT", "COURIER_DELIVERY"), /pickup/);
  assert.throws(() => L.validateServiceRequest("Regular", "COURIER_PICKUP", "DRONE"), /return/);
});

test("initial tasks follow pickup/return method, service shift date and priority", () => {
  const now = wib(2026, 12, 7, 9, 0);
  assert.deepEqual(L.initialTasks("Express", "COURIER_PICKUP", "COURIER_DELIVERY", now), [
    { task_type: "PICKUP", shift_date: "2026-12-07", priority_rank: 1 },
    { task_type: "DELIVERY", shift_date: "2026-12-07", priority_rank: 1 },
  ]);
  assert.deepEqual(L.initialTasks("Regular", "CUSTOMER_DROPOFF", "COURIER_DELIVERY", now), [
    { task_type: "DELIVERY", shift_date: "2026-12-09", priority_rank: 3 },
  ]);
  assert.deepEqual(L.initialTasks("Next Day", "CUSTOMER_DROPOFF", "COURIER_DELIVERY", now), [
    { task_type: "DELIVERY", shift_date: "2026-12-08", priority_rank: 2 },
  ]);
  assert.deepEqual(L.initialTasks("Regular", "CUSTOMER_DROPOFF", "CUSTOMER_PICKUP", now), []);
});

test("deadlines start at outlet intake", () => {
  const received = wib(2026, 12, 7, 10, 30);
  const express = L.computeIntake("Express", received);
  assert.equal(express.deadline.getTime(), received.getTime() + 4 * 3600e3);
  assert.equal(express.deliveryDate, "2026-12-07");

  const regular = L.computeIntake("Regular", received);
  assert.equal(regular.deadline.getTime(), received.getTime() + 48 * 3600e3);
  assert.equal(regular.deliveryDate, "2026-12-09");

  const nextDay = L.computeIntake("Next Day", received);
  assert.equal(nextDay.deadline, null);
  assert.equal(nextDay.deliveryDate, "2026-12-08");
  assert.equal(nextDay.eligibleAt.getTime(), wib(2026, 12, 8, 18, 0).getTime());
});

test("Jakarta date rolls over at 17:00Z, not midnight UTC", () => {
  assert.equal(L.wibDate(new Date("2026-12-07T17:30:00Z")), "2026-12-08");
  assert.equal(L.addDays("2026-12-31", 1), "2027-01-01");
});

test("route groups by zone and prioritises tasks within a zone", () => {
  const tasks = [
    { task_id: "later", task_type: "DELIVERY", priority_rank: 3, orders: { zone_area: "Jababeka II", order_code: "VL-0250" } },
    { task_id: "regular", task_type: "PICKUP", priority_rank: 3, orders: { zone_area: "Jababeka I", order_code: "VL-0251" } },
    { task_id: "express", task_type: "DELIVERY", priority_rank: 1, orders: [{ zone_area: "Jababeka I", order_code: "VL-0249" }] },
  ];
  const route = L.groupTasksByZone(tasks);
  assert.deepEqual(route.map((z) => z.zone_area), ["Jababeka I", "Jababeka II"]);
  assert.deepEqual(route[0].tasks.map((t) => t.task_id), ["express", "regular"]);
});

test("grouping rejects a task without a zone", () => {
  assert.throws(() => L.groupTasksByZone([{ task_id: "x", orders: {} }]), /zone_area/);
});

test("phone numbers normalise to Indonesian international format", () => {
  assert.equal(L.normalizeWhatsappPhone("08123456789"), "628123456789");
  assert.equal(L.normalizeWhatsappPhone("+62 812-3456-789"), "628123456789");
  assert.throws(() => L.normalizeWhatsappPhone("abc"), /empty or invalid/);
  assert.equal(normalizePhone("08123456789"), "628123456789");
});

test("manual WhatsApp link is available in Indonesian and English", () => {
  const id = L.whatsappLink("08123456789", "Budi", "VL-0249", "On the way to pickup", "id");
  assert.ok(id.startsWith("https://wa.me/628123456789?text="));
  assert.ok(id.includes("VL-0249"));
  assert.ok(id.includes("Kurir%20sedang%20menuju"));

  const en = L.whatsappLink("08123456789", "Budi", "VL-0249", "Delivered", "en");
  assert.ok(en.includes("Hi%20Budi"));
  assert.ok(en.includes("has%20been%20delivered"));

  assert.throws(() => L.whatsappLink("08123456789", "Budi", "VL-0249", "Unknown"), /customer message/);
});

test("WhatsApp template payload carries the proof image header", () => {
  const payload = buildTemplatePayload({
    phone: "08123456789",
    customerName: "Budi",
    orderCode: "VL-0249",
    statusText: "Laundry sudah diantar.",
    templateName: "valient_order_proof",
    languageCode: "id",
    proofUrl: "https://example.supabase.co/private-proof",
  });
  assert.equal(payload.to, "628123456789");
  assert.equal(payload.template.name, "valient_order_proof");
  assert.equal(payload.template.components[0].parameters[0].image.link, "https://example.supabase.co/private-proof");
  assert.equal(payload.template.components[1].parameters.length, 3);

  const plain = buildTemplatePayload({
    phone: "0812", customerName: "A", orderCode: "B", statusText: "C", templateName: "t", languageCode: "id",
  });
  assert.equal(plain.template.components.length, 1);
});
