/*
 * Valient Laundry settings.
 *
 * Leave supabaseUrl and supabaseKey empty to run the OFFLINE DEMO (no database needed).
 * To use your Supabase test project, fill in both values from
 *   Supabase dashboard > Project Settings > API
 *
 * Use ONLY the publishable (anon) key here. Never paste a secret or service-role key:
 * this file is downloaded by every browser that opens the app.
 */
window.VALIENT_CONFIG = {
  supabaseUrl: "",
  supabaseKey: "",

  // Safety guard carried over from the original demo: if set, the app refuses to start
  // unless supabaseUrl is exactly this project. Clear it ("") once you are ready for production.
  allowedSupabaseUrl: "https://yyfgjruqmzmwrgxxfvaf.supabase.co",

  // Send automatic WhatsApp messages through the "notify-whatsapp" Edge Function.
  // Turn on only after you deployed it (see README). The manual WhatsApp button always works.
  autoWhatsapp: false,
};
