// Pure helpers for the notify-whatsapp Edge Function (also unit-tested in Node).

export const NOTIFIABLE_STATUSES = [
  "On the way to pickup",
  "Picked up",
  "On the way to customer",
  "Delivered",
];
export const PROOF_REQUIRED_STATUSES = ["Picked up", "Delivered"];

// Text for the third template variable. Meta templates are approved per language,
// so this follows WHATSAPP_LANGUAGE_CODE (default "id").
export const STATUS_MESSAGES = {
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

export function normalizePhone(phone) {
  let digits = String(phone ?? "").replace(/\D/g, "");
  if (digits.startsWith("0")) digits = "62" + digits.slice(1);
  if (!digits) throw new Error("Customer phone number is empty or invalid.");
  return digits;
}

export function buildTemplatePayload({
  phone,
  customerName,
  orderCode,
  statusText,
  templateName,
  languageCode,
  proofUrl,
}) {
  const components = [];
  if (proofUrl) {
    components.push({ type: "header", parameters: [{ type: "image", image: { link: proofUrl } }] });
  }
  components.push({
    type: "body",
    parameters: [
      { type: "text", text: customerName },
      { type: "text", text: orderCode },
      { type: "text", text: statusText },
    ],
  });
  return {
    messaging_product: "whatsapp",
    recipient_type: "individual",
    to: normalizePhone(phone),
    type: "template",
    template: { name: templateName, language: { code: languageCode }, components },
  };
}
