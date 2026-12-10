/*
 * Offline demo store. Runs entirely in the browser (localStorage), so the app can be tried
 * with no database, no server and no account. It follows the same rules as the database
 * functions in supabase/schema.sql, including the same English error messages.
 */
(function () {
  "use strict";
  const L = window.VLogic;
  const DATA_KEY = "valient.demo.v1";
  const SESSION_KEY = "valient.demo.session";

  const ACCOUNTS = [
    { email: "admin@demo.local", password: "demo1234", user_id: "demo-admin", name: "Admin Valient", phone_number: "+620000000001", role: "Admin" },
    { email: "rina@demo.local", password: "demo1234", user_id: "demo-rina", name: "Rina Kurniawan", phone_number: "+620000000002", role: "Courier" },
    { email: "dodi@demo.local", password: "demo1234", user_id: "demo-dodi", name: "Dodi Pratama", phone_number: "+620000000003", role: "Courier" },
  ];

  function uuid() {
    const b = new Uint8Array(16);
    crypto.getRandomValues(b);
    b[6] = (b[6] & 0x0f) | 0x40;
    b[8] = (b[8] & 0x3f) | 0x80;
    const h = [...b].map((x) => x.toString(16).padStart(2, "0")).join("");
    return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
  }

  const clone = (value) => JSON.parse(JSON.stringify(value));

  /* ---- rules, mirrored from the SQL functions ---- */

  function insertOrder(s, p, now) {
    const order = {
      order_id: uuid(),
      order_code: "VL-" + String(s.seq++).padStart(4, "0"),
      customer_name: p.customer_name,
      customer_phone: p.customer_phone,
      whatsapp_opt_in: !!p.whatsapp_opt_in,
      address: p.address,
      zone_area: p.zone_area,
      pickup_method: p.pickup_method,
      return_method: p.return_method,
      service_type: p.service_type,
      received_at: null,
      service_deadline: null,
      delivery_eligible_at: null,
      weight_kg: p.weight_kg,
      total_price: p.total_price,
      payment_status: "PAID - CASH",
      package_details: "1 sealed bag",
      status: p.pickup_method === "COURIER_PICKUP" ? "Awaiting pickup" : "Awaiting drop-off",
      created_at: now.toISOString(),
    };
    s.orders.push(order);
    for (const task of L.initialTasks(p.service_type, p.pickup_method, p.return_method, now)) {
      s.tasks.push({ task_id: uuid(), order_id: order.order_id, courier_id: null, status: "PENDING", created_at: now.toISOString(), ...task });
    }
    return order;
  }

  function receive(s, orderId, now) {
    const order = s.orders.find((o) => o.order_id === orderId);
    if (!order) throw new Error("Order not found.");
    if (order.received_at || !L.INTAKE_STATUSES.includes(order.status)) {
      throw new Error("Laundry has already been received.");
    }
    const { deadline, eligibleAt, deliveryDate } = L.computeIntake(order.service_type, now);
    order.received_at = now.toISOString();
    order.service_deadline = deadline ? deadline.toISOString() : null;
    order.delivery_eligible_at = eligibleAt.toISOString();
    order.status = "Processing";
    for (const task of s.tasks) {
      if (task.order_id === orderId && task.task_type === "DELIVERY" && task.status === "PENDING") {
        task.shift_date = deliveryDate;
      }
    }
    return order;
  }

  function markReady(s, orderId) {
    const order = s.orders.find((o) => o.order_id === orderId);
    if (!order || !order.received_at || order.status !== "Processing") {
      throw new Error("Order is not being processed.");
    }
    order.status = "Ready for delivery";
    return order;
  }

  function seed() {
    const now = new Date();
    const s = { seq: 249, orders: [], tasks: [], proofs: [] };
    const base = { whatsapp_opt_in: false, weight_kg: 3.5, total_price: 40000 };

    const budi = insertOrder(s, { ...base, customer_name: "Budi Santoso", customer_phone: "081234567890", address: "Jl. Kenari 12, Cikarang", zone_area: "Jababeka I", service_type: "Regular", pickup_method: "COURIER_PICKUP", return_method: "COURIER_DELIVERY" }, now);
    s.tasks.find((t) => t.order_id === budi.order_id && t.task_type === "PICKUP").courier_id = "demo-rina";

    const sari = insertOrder(s, { ...base, customer_name: "Sari Wulandari", customer_phone: "082233445566", address: "Ruko Mutiara B7, Cikarang", zone_area: "Jababeka II", service_type: "Express", pickup_method: "CUSTOMER_DROPOFF", return_method: "COURIER_DELIVERY", weight_kg: 2, total_price: 55000 }, now);
    receive(s, sari.order_id, new Date(now.getTime() - 3600e3));
    markReady(s, sari.order_id);

    const andi = insertOrder(s, { ...base, customer_name: "Andi Pratama", customer_phone: "085512345678", address: "Jl. Melati 3, Cikarang", zone_area: "Jababeka III", service_type: "Regular", pickup_method: "CUSTOMER_DROPOFF", return_method: "CUSTOMER_PICKUP", weight_kg: 5, total_price: 60000 }, now);
    receive(s, andi.order_id, new Date(now.getTime() - 50 * 3600e3));
    markReady(s, andi.order_id);

    insertOrder(s, { ...base, customer_name: "Dewi Lestari", customer_phone: "087712349876", address: "Perum Harmoni C21, Cikarang", zone_area: "Jababeka I", service_type: "Next Day", pickup_method: "COURIER_PICKUP", return_method: "COURIER_DELIVERY", weight_kg: 4, total_price: 48000 }, now);
    return s;
  }

  function load() {
    try {
      const raw = localStorage.getItem(DATA_KEY);
      if (raw) return JSON.parse(raw);
    } catch (e) { /* fall through to a fresh seed */ }
    const s = seed();
    save(s);
    return s;
  }
  function save(s) {
    try { localStorage.setItem(DATA_KEY, JSON.stringify(s)); } catch (e) { /* in-memory only */ }
  }

  function createLocalStore() {
    let s = load();
    let me = null;

    const publicUser = (a) => ({ user_id: a.user_id, name: a.name, role: a.role });
    const requireStaff = () => {
      if (!me) throw new Error("Sign in as an admin or courier first.");
      return me;
    };
    const requireAdmin = (message) => {
      if (requireStaff().role !== "Admin") throw new Error(message);
    };
    const withOrder = (task) => ({ ...clone(task), orders: clone(s.orders.find((o) => o.order_id === task.order_id)) });

    return {
      mode: "demo",
      accounts: ACCOUNTS.map(({ email, password, role, name }) => ({ email, password, role, name })),

      async restore() {
        try {
          const id = sessionStorage.getItem(SESSION_KEY);
          const account = ACCOUNTS.find((a) => a.user_id === id);
          if (account) { me = account; return publicUser(account); }
        } catch (e) { /* ignore */ }
        return null;
      },
      async signIn(email, password) {
        const account = ACCOUNTS.find((a) => a.email === String(email).trim().toLowerCase() && a.password === password);
        if (!account) throw new Error("Invalid login credentials");
        me = account;
        try { sessionStorage.setItem(SESSION_KEY, account.user_id); } catch (e) { /* ignore */ }
        return publicUser(account);
      },
      async signOut() {
        me = null;
        try { sessionStorage.removeItem(SESSION_KEY); } catch (e) { /* ignore */ }
      },
      resetDemo() {
        s = seed();
        save(s);
      },

      async listCouriers() {
        requireAdmin("Only admins can create orders.");
        return ACCOUNTS.filter((a) => a.role === "Courier").map(({ user_id, name, phone_number }) => ({ user_id, name, phone_number }));
      },

      async listOrders() {
        requireAdmin("Only admins can record outlet intake.");
        return clone([...s.orders].sort((a, b) => b.created_at.localeCompare(a.created_at)).slice(0, 50));
      },

      async listUnassignedTasks(shiftDate) {
        requireAdmin("Only admins can create orders.");
        return s.tasks
          .filter((t) => t.shift_date === shiftDate && t.status === "PENDING" && !t.courier_id)
          .sort((a, b) => a.priority_rank - b.priority_rank)
          .map(withOrder);
      },

      async listRoute(shiftDate) {
        const user = requireStaff();
        const tasks = s.tasks
          .filter((t) => t.shift_date === shiftDate && t.status === "PENDING" && (user.role === "Admin" || t.courier_id === user.user_id))
          .map(withOrder);
        return L.groupTasksByZone(tasks);
      },

      async createOrder(p) {
        requireAdmin("Only admins can create orders.");
        const now = new Date();
        L.validateServiceRequest(p.service_type, p.pickup_method, p.return_method, now);
        const order = insertOrder(s, p, now);
        save(s);
        return clone(order);
      },
      async markReceived(orderId) {
        requireAdmin("Only admins can record outlet intake.");
        const order = receive(s, orderId, new Date());
        save(s);
        return clone(order);
      },
      async markReady(orderId) {
        requireAdmin("Only admins can mark an order ready.");
        const order = markReady(s, orderId);
        save(s);
        return clone(order);
      },
      async completeCustomerPickup(orderId) {
        requireAdmin("Only admins can complete an outlet pickup.");
        const order = s.orders.find((o) => o.order_id === orderId);
        if (!order || order.return_method !== "CUSTOMER_PICKUP" || order.status !== "Ready for delivery") {
          throw new Error("Order is not ready for customer pickup.");
        }
        order.status = "Delivered";
        save(s);
        return clone(order);
      },

      async assignTask(taskId, courierId, priorityRank, shiftDate) {
        requireAdmin("Only admins can create orders.");
        const task = s.tasks.find((t) => t.task_id === taskId);
        if (!task) throw new Error("Matching courier task not found.");
        task.courier_id = courierId;
        task.priority_rank = priorityRank;
        task.shift_date = shiftDate;
        save(s);
        return clone(task);
      },

      /** Courier progress. Proof statuses need a file (kept only as metadata in the demo). */
      async updateProgress({ orderId, taskId, newStatus, file, notes }) {
        const user = requireStaff();
        if (!L.NOTIFIABLE_STATUSES.includes(newStatus)) throw new Error("Invalid courier progress status.");
        const taskType = ["On the way to pickup", "Picked up"].includes(newStatus) ? "PICKUP" : "DELIVERY";
        const proofType = newStatus === "Picked up" ? "PICKUP" : newStatus === "Delivered" ? "DELIVERY" : null;

        const order = s.orders.find((o) => o.order_id === orderId);
        if (!order) throw new Error("Order not found.");
        if (!taskId) throw new Error("Courier task is required.");
        const task = s.tasks.find((t) => t.task_id === taskId && t.order_id === orderId && t.task_type === taskType);
        if (!task) throw new Error("Matching courier task not found.");
        if (user.role === "Courier" && (task.courier_id !== user.user_id || task.status !== "PENDING")) {
          throw new Error("This task is not assigned to the signed-in courier.");
        }

        if (newStatus === "On the way to pickup" && (order.pickup_method !== "COURIER_PICKUP" || order.status !== "Awaiting pickup")) {
          throw new Error("Order is not awaiting courier pickup.");
        } else if (newStatus === "Picked up" && order.status !== "On the way to pickup") {
          throw new Error("Courier must start the pickup route first.");
        } else if (newStatus === "On the way to customer" && (order.return_method !== "COURIER_DELIVERY" || order.status !== "Ready for delivery")) {
          throw new Error("Order is not ready for courier delivery.");
        } else if (newStatus === "On the way to customer" && new Date(order.delivery_eligible_at) > new Date()) {
          throw new Error("This order is not eligible for delivery yet.");
        } else if (newStatus === "Delivered" && order.status !== "On the way to customer") {
          throw new Error("Courier must start the delivery route first.");
        }

        if (proofType) {
          if (!file) throw new Error("A task and proof photo are required for this status.");
          s.proofs.push({ proof_id: uuid(), order_id: orderId, task_id: taskId, courier_id: user.user_id, proof_type: proofType, photo_url: `${orderId}/${taskId}/${file.name || "photo"}`, notes: notes || null, created_at: new Date().toISOString() });
          task.status = "COMPLETED";
        }
        order.status = newStatus;
        save(s);
        return { order: clone(order), notifyError: null };
      },
    };
  }

  window.VLocalStore = { create: createLocalStore };
})();
