// Supabase Edge Function (TypeScript / Deno): sends the automatic WhatsApp status message.
//
// Why a function? The Meta access token is a secret and must never reach the browser.
// The web app calls this function right after a courier status is saved. The function
// runs AS THE SIGNED-IN STAFF MEMBER (their JWT), so database row-level security still
// decides which orders and proof photos they can touch.
//
// Secrets (set with `supabase secrets set ...`, see README):
//   WHATSAPP_ACCESS_TOKEN, WHATSAPP_PHONE_NUMBER_ID, WHATSAPP_API_VERSION (e.g. v21.0),
//   WHATSAPP_STATUS_TEMPLATE_NAME, WHATSAPP_PROOF_TEMPLATE_NAME,
//   WHATSAPP_LANGUAGE_CODE (optional, default "id")
// SUPABASE_URL and SUPABASE_ANON_KEY are provided automatically by Supabase.

import { createClient } from "npm:@supabase/supabase-js@2";
import {
  buildTemplatePayload,
  NOTIFIABLE_STATUSES,
  PROOF_REQUIRED_STATUSES,
  STATUS_MESSAGES,
} from "./whatsapp.mjs";

const PROOF_BUCKET = "delivery-proofs";

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

function reply(status: number, body: Record<string, unknown>) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { ...corsHeaders, "Content-Type": "application/json" },
  });
}

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: corsHeaders });
  if (req.method !== "POST") return reply(405, { error: "Use POST." });

  const authorization = req.headers.get("Authorization");
  if (!authorization) return reply(401, { error: "Sign in first." });

  let input: { order_id?: string; status?: string; proof_path?: string | null };
  try {
    input = await req.json();
  } catch {
    return reply(400, { error: "Invalid JSON body." });
  }
  const { order_id: orderId, status, proof_path: proofPath } = input;
  if (!orderId || !status || !NOTIFIABLE_STATUSES.includes(status)) {
    return reply(400, { error: "order_id and a notifiable status are required." });
  }
  const proofRequired = PROOF_REQUIRED_STATUSES.includes(status);
  if (proofRequired && !proofPath) {
    return reply(400, { error: "A proof photo is required before notifying this status." });
  }

  // Act as the caller so row-level security applies.
  const client = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_ANON_KEY")!, {
    global: { headers: { Authorization: authorization } },
    auth: { persistSession: false },
  });

  const { data: order, error: orderError } = await client
    .from("orders")
    .select("order_id, order_code, customer_name, customer_phone, whatsapp_opt_in, status")
    .eq("order_id", orderId)
    .maybeSingle();
  if (orderError || !order) return reply(404, { error: "Order not found." });
  if (!order.whatsapp_opt_in) return reply(403, { error: "Customer has not opted in to WhatsApp updates." });
  // Only announce a status the order really has, so this endpoint cannot send arbitrary texts.
  if (order.status !== status) return reply(409, { error: "Order is not in that status." });

  let proofUrl: string | undefined;
  if (proofRequired) {
    const { data: proof } = await client
      .from("delivery_proofs")
      .select("proof_id")
      .eq("order_id", orderId)
      .eq("photo_url", proofPath!)
      .maybeSingle();
    if (!proof) return reply(404, { error: "Proof photo not found for this order." });

    const { data: signed, error: signError } = await client.storage
      .from(PROOF_BUCKET)
      .createSignedUrl(proofPath!, 3600);
    if (signError || !signed?.signedUrl) return reply(502, { error: "Could not create a proof photo link." });
    proofUrl = signed.signedUrl;
  }

  const env = (name: string) => Deno.env.get(name) ?? "";
  const languageCode = env("WHATSAPP_LANGUAGE_CODE") || "id";
  const templateName = proofRequired ? env("WHATSAPP_PROOF_TEMPLATE_NAME") : env("WHATSAPP_STATUS_TEMPLATE_NAME");
  const required: Record<string, string> = {
    WHATSAPP_ACCESS_TOKEN: env("WHATSAPP_ACCESS_TOKEN"),
    WHATSAPP_PHONE_NUMBER_ID: env("WHATSAPP_PHONE_NUMBER_ID"),
    WHATSAPP_API_VERSION: env("WHATSAPP_API_VERSION"),
    [proofRequired ? "WHATSAPP_PROOF_TEMPLATE_NAME" : "WHATSAPP_STATUS_TEMPLATE_NAME"]: templateName,
  };
  const missing = Object.keys(required).filter((key) => !required[key]);
  if (missing.length) return reply(500, { error: `Missing function secrets: ${missing.join(", ")}` });
  if (!/^v\d+\.\d+$/.test(required.WHATSAPP_API_VERSION)) {
    return reply(500, { error: "WHATSAPP_API_VERSION must look like vNN.N." });
  }

  const messages = (STATUS_MESSAGES as Record<string, Record<string, string>>)[languageCode] ?? STATUS_MESSAGES.id;
  let payload;
  try {
    payload = buildTemplatePayload({
      phone: order.customer_phone,
      customerName: order.customer_name,
      orderCode: order.order_code,
      statusText: messages[status],
      templateName,
      languageCode,
      proofUrl,
    });
  } catch (error) {
    return reply(422, { error: (error as Error).message });
  }

  const metaResponse = await fetch(
    `https://graph.facebook.com/${required.WHATSAPP_API_VERSION}/${required.WHATSAPP_PHONE_NUMBER_ID}/messages`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${required.WHATSAPP_ACCESS_TOKEN}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    },
  );
  if (!metaResponse.ok) {
    // Do not forward Meta's body: it can echo request details.
    return reply(502, { error: `WhatsApp rejected the message (HTTP ${metaResponse.status}).` });
  }
  return reply(200, { sent: true });
});
