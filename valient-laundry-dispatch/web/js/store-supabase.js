/*
 * Supabase store. Talks to your Supabase project with the PUBLISHABLE key plus the signed-in
 * staff member's login token, exactly like the previous Python service did. All permissions
 * are enforced by the database (row-level security + the functions in supabase/schema.sql).
 * Never put a secret / service-role key in config.js.
 */
(function () {
  "use strict";
  const L = window.VLogic;
  const SDK_URL = "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.45.4/dist/umd/supabase.js";
  const PROOF_BUCKET = "delivery-proofs";

  function loadSdk() {
    if (window.supabase && window.supabase.createClient) return Promise.resolve();
    return new Promise((resolve, reject) => {
      const el = document.createElement("script");
      el.src = SDK_URL;
      el.crossOrigin = "anonymous";
      el.onload = () => resolve();
      el.onerror = () => reject(new Error("sdk"));
      document.head.append(el);
    });
  }

  function uuidHex() {
    const b = new Uint8Array(16);
    crypto.getRandomValues(b);
    return [...b].map((x) => x.toString(16).padStart(2, "0")).join("");
  }

  const unwrap = ({ data, error }) => {
    if (error) throw new Error(error.message);
    return data;
  };
  const record = (data) => {
    const row = Array.isArray(data) ? data[0] : data;
    if (!row || typeof row !== "object") throw new Error("No data was returned. You may not have permission.");
    return row;
  };

  async function create(cfg) {
    await loadSdk();
    const client = window.supabase.createClient(cfg.supabaseUrl, cfg.supabaseKey, {
      auth: { persistSession: true, autoRefreshToken: true, storage: window.sessionStorage },
    });

    async function profileFor(authUser) {
      const rows = unwrap(
        await client.from("users").select("user_id, auth_user_id, name, role").eq("auth_user_id", authUser.id).limit(1),
      );
      if (!rows || !rows.length || !["Admin", "Courier"].includes(rows[0].role)) {
        await client.auth.signOut();
        const error = new Error("not-staff");
        error.code = "not-staff";
        throw error;
      }
      return { user_id: rows[0].user_id, name: rows[0].name, role: rows[0].role };
    }

    async function notify(order, status, proofPath) {
      try {
        const { error } = await client.functions.invoke("notify-whatsapp", {
          body: { order_id: order.order_id, status, proof_path: proofPath || null },
        });
        if (error) {
          let reason = error.message;
          try { reason = (await error.context.json()).error || reason; } catch (e) { /* keep message */ }
          return new Error(reason);
        }
        return null;
      } catch (error) {
        return error;
      }
    }

    return {
      mode: "supabase",

      async restore() {
        const { data } = await client.auth.getSession();
        if (!data.session) return null;
        try { return await profileFor(data.session.user); } catch (e) { return null; }
      },
      async signIn(email, password) {
        const { data, error } = await client.auth.signInWithPassword({ email, password });
        if (error) throw new Error(error.message);
        if (!data.session || !data.user) throw new Error("Supabase Auth did not return a staff session.");
        return profileFor(data.user);
      },
      async signOut() {
        await client.auth.signOut();
      },

      async listCouriers() {
        return unwrap(await client.from("users").select("user_id, name, phone_number").eq("role", "Courier").order("name"));
      },

      async listOrders() {
        return unwrap(
          await client
            .from("orders")
            .select("order_id, order_code, customer_name, customer_phone, address, zone_area, service_type, return_method, weight_kg, total_price, status, created_at, received_at, service_deadline, delivery_eligible_at")
            .order("created_at", { ascending: false })
            .limit(50),
        );
      },

      async listUnassignedTasks(shiftDate) {
        return unwrap(
          await client
            .from("courier_tasks")
            .select("task_id, order_id, task_type, priority_rank, shift_date, orders(order_code, customer_name, zone_area, service_type, status)")
            .eq("shift_date", shiftDate)
            .eq("status", "PENDING")
            .is("courier_id", null)
            .order("priority_rank"),
        );
      },

      async listRoute(shiftDate) {
        const tasks = unwrap(
          await client
            .from("courier_tasks")
            .select("task_id, order_id, courier_id, task_type, status, priority_rank, shift_date, orders(order_id, order_code, zone_area, service_type, service_deadline, delivery_eligible_at, address, customer_name, customer_phone, pickup_method, return_method, weight_kg, total_price, status)")
            .eq("shift_date", shiftDate)
            .eq("status", "PENDING"),
        );
        return L.groupTasksByZone(tasks);
      },

      async createOrder(p) {
        L.validateServiceRequest(p.service_type, p.pickup_method, p.return_method);
        return record(
          unwrap(
            await client.rpc("create_dispatch_order", {
              p_customer_name: p.customer_name,
              p_customer_phone: p.customer_phone,
              p_address: p.address,
              p_zone_area: p.zone_area,
              p_service_type: p.service_type,
              p_pickup_method: p.pickup_method,
              p_return_method: p.return_method,
              p_whatsapp_opt_in: !!p.whatsapp_opt_in,
              p_weight_kg: p.weight_kg,
              p_total_price: p.total_price,
            }),
          ),
        );
      },
      async markReceived(orderId) {
        return record(unwrap(await client.rpc("mark_laundry_received", { p_order_id: orderId })));
      },
      async markReady(orderId) {
        return record(unwrap(await client.rpc("mark_order_ready", { p_order_id: orderId })));
      },
      async completeCustomerPickup(orderId) {
        return record(unwrap(await client.rpc("complete_customer_pickup", { p_order_id: orderId })));
      },

      async assignTask(taskId, courierId, priorityRank, shiftDate) {
        return record(
          unwrap(
            await client
              .from("courier_tasks")
              .update({ courier_id: courierId, priority_rank: priorityRank, shift_date: shiftDate })
              .eq("task_id", taskId)
              .select("task_id, courier_id, priority_rank, shift_date"),
          ),
        );
      },

      /** Upload proof (if any) to the private bucket, save progress, then notify the customer. */
      async updateProgress({ orderId, taskId, newStatus, file, notes }) {
        let proofPath = null;
        if (file) {
          if (!L.PROOF_MIME_TYPES.includes(file.type)) throw new Error("Proof photos must be JPEG, PNG, or WebP images.");
          if (file.size > L.MAX_PROOF_BYTES) throw new Error("Proof photos must be 10 MB or smaller.");
          const ext = { "image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp" }[file.type];
          proofPath = `${orderId}/${taskId}/${uuidHex()}${ext}`;
          const { error } = await client.storage.from(PROOF_BUCKET).upload(proofPath, file, { contentType: file.type, upsert: false });
          if (error) throw new Error(error.message);
        }
        const order = record(
          unwrap(
            await client.rpc("update_order_progress", {
              p_order_id: orderId,
              p_task_id: taskId,
              p_new_status: newStatus,
              p_proof_path: proofPath,
              p_notes: notes || null,
            }),
          ),
        );
        // The status is already saved. A failed message must not look like a failed update.
        let notifyError = null;
        if (cfg.autoWhatsapp && order.whatsapp_opt_in && L.NOTIFIABLE_STATUSES.includes(newStatus)) {
          notifyError = await notify(order, newStatus, proofPath);
        }
        return { order, notifyError };
      },
    };
  }

  window.VSupabaseStore = { create };
})();
