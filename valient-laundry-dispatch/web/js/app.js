/* Valient Laundry - app UI. Plain JavaScript, no build step. */
(function () {
  "use strict";

  const L = window.VLogic;
  const I = window.VI18n;
  const t = I.t;
  const cfg = window.VALIENT_CONFIG || {};
  const root = document.getElementById("app");

  /* ------------------------------------------------------------------ helpers */

  /** Build a DOM element. Text is always inserted as text, never as HTML. */
  function h(tag, props, ...kids) {
    const el = document.createElement(tag);
    let deferredValue;
    for (const [key, value] of Object.entries(props || {})) {
      if (value == null || value === false) continue;
      if (key === "class") el.className = value;
      else if (key === "value") deferredValue = value;
      else if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
      else if (["checked", "disabled", "selected", "open"].includes(key)) el[key] = value;
      else el.setAttribute(key, value === true ? "" : value);
    }
    for (const kid of kids.flat(Infinity)) {
      if (kid == null || kid === false) continue;
      el.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
    }
    if (deferredValue !== undefined) el.value = deferredValue;
    return el;
  }

  const ICONS = {
    plus: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="3" width="16" height="18" rx="3"/><path d="M12 8v8M8 12h8"/></svg>',
    process: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3.5"/><path d="M5.5 5.5l1.5 1.5"/></svg>',
    assign: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="8" r="3.5"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><path d="M17 8h4M19 6v4"/></svg>',
    ok: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.7 2.7L16 9.5"/></svg>',
    alert: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18v.5"/></svg>',
    info: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/></svg>',
    chat: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 5h16v11H9l-5 4z"/></svg>',
  };
  function icon(name) {
    const holder = document.createElement("span");
    holder.innerHTML = ICONS[name];
    holder.style.display = "contents";
    return holder;
  }

  let uidCounter = 0;
  const uid = () => `f${++uidCounter}`;

  function field(label, control, note) {
    const id = uid();
    control.id = id;
    return h("div", { class: "field" }, h("label", { for: id }, label), control, note ? h("p", { class: "field-note" }, note) : null);
  }

  function select(options, value, onChange, attrs) {
    return h(
      "select",
      { class: "select", onchange: (e) => onChange(e.target.value), ...attrs },
      options.map((o) => h("option", { value: o.value, selected: o.value === value }, o.label)),
    );
  }

  const today = () => L.wibDate(new Date());
  const statusLabel = (s) => (s ? t("status." + s) : t("status.unknown"));
  const serviceLabel = (s) => t(L.SERVICE_TYPES.includes(s) ? "service." + s : "service.other");
  const taskLabel = (s) => t(["PICKUP", "DELIVERY"].includes(s) ? "task." + s : "task.other");

  function serviceChip(service) {
    const cls = { Express: "chip-express", Regular: "chip-regular", "Next Day": "chip-nextday" }[service] || "";
    return h("span", { class: "chip " + cls }, serviceLabel(service));
  }
  function statusChip(status) {
    return h("span", { class: "chip chip-status" + (status === "Delivered" ? " chip-done" : "") }, statusLabel(status));
  }
  function loading() {
    return h("div", { class: "loading", role: "status" }, h("div", { class: "spinner" }), t("common.loading"));
  }

  /* -------------------------------------------------------------------- state */

  const state = {
    store: null,
    user: null,
    fatal: null,
    tab: "new",
    selectedTaskId: null,
    flash: null,
    draft: null,
    proof: null, // { file, notes } kept across re-renders so a failed upload can be retried
    waLang: "id",
    assignDate: today(),
  };
  let renderToken = 0;

  function setFlash(type, key, vars, subKey) {
    state.flash = { type, key, vars, subKey };
  }

  /* ------------------------------------------------------------------- render */

  function render() {
    const token = ++renderToken;
    root.replaceChildren();
    document.title = t("app.name");

    if (state.fatal) {
      root.append(h("div", { class: "login" }, h("div", { class: "login-top" }, langSwitch()), banner("error", t(state.fatal))));
      return;
    }
    if (!state.user) {
      root.append(loginView());
      return;
    }

    const main = h("main", { class: "page", id: "main" });
    const isAdmin = state.user.role === "Admin";
    root.append(topbar());
    if (isAdmin) root.append(adminNav());
    root.append(main);

    const flash = state.flash;
    state.flash = null;
    main.append(
      h(
        "p",
        { class: "whoami" },
        h("span", { class: "role-pill" }, t("role." + state.user.role)),
        " ",
        t("top.signedInAs", { name: state.user.name }),
        " ",
        state.store.mode === "demo" ? h("span", { class: "mode-pill" }, t("mode.demo")) : null,
      ),
    );
    if (flash) {
      main.append(banner(flash.type, t(flash.key, flash.vars), flash.subKey ? t(flash.subKey) : null));
      window.scrollTo(0, 0);
    }
    if (isAdmin) {
      if (state.tab === "new") renderNewOrder(main);
      else if (state.tab === "process") renderProcess(main, token);
      else renderAssign(main, token);
    } else {
      renderCourier(main, token);
    }
  }

  function banner(type, text, sub) {
    const iconName = { success: "ok", error: "alert", warn: "alert", info: "info" }[type] || "info";
    return h(
      "div",
      { class: "banner " + type, role: type === "error" || type === "warn" ? "alert" : "status" },
      icon(iconName),
      h("div", null, text, sub ? h("small", null, sub) : null),
    );
  }

  function langSwitch() {
    return h(
      "div",
      { class: "lang", role: "group", "aria-label": t("lang.label") },
      I.LANGS.map((code) =>
        h(
          "button",
          {
            type: "button",
            lang: code,
            "aria-pressed": String(I.getLang() === code),
            "aria-label": t("lang." + code),
            title: t("lang." + code),
            onclick: () => {
              I.setLang(code);
              render();
            },
          },
          code.toUpperCase(),
        ),
      ),
    );
  }

  function brandmark() {
    return h("div", { class: "brandmark" }, h("img", { src: "assets/valient-logo.jpeg", alt: t("app.name") }));
  }

  function topbar() {
    return h(
      "header",
      { class: "topbar" },
      brandmark(),
      h("div", { class: "topbar-spacer" }),
      langSwitch(),
      h("button", { type: "button", class: "btn btn-ghost", onclick: signOut }, t("top.signOut")),
    );
  }

  async function signOut() {
    try { await state.store.signOut(); } catch (e) { /* signing out locally is enough */ }
    Object.assign(state, { user: null, selectedTaskId: null, draft: null, proof: null, flash: null, tab: "new" });
    render();
  }

  function adminNav() {
    const items = [
      ["new", "nav.new", "plus"],
      ["process", "nav.process", "process"],
      ["assign", "nav.assign", "assign"],
    ];
    return h(
      "nav",
      { class: "nav", "aria-label": t("nav.label") },
      items.map(([id, label, ic]) =>
        h(
          "button",
          {
            type: "button",
            "aria-current": state.tab === id ? "page" : null,
            onclick: () => {
              state.tab = id;
              state.flash = null;
              render();
            },
          },
          icon(ic),
          t(label),
        ),
      ),
    );
  }

  /** Title row (with an optional action on the right) and a one-line subtitle. */
  function pageHead(titleKey, sub, extra) {
    const subText = sub && sub.text ? sub.text : sub ? t(sub) : null;
    return h(
      "div",
      { class: "page-head" },
      h("div", { class: "page-head-top" }, h("h1", { class: "page-title" }, t(titleKey)), extra),
      subText ? h("p", { class: "page-sub" }, subText) : null,
    );
  }

  /* -------------------------------------------------------------------- login */

  function loginView() {
    const demo = state.store.mode === "demo";
    let emailInput;
    let passInput;
    const errorSlot = h("div");
    const submit = h("button", { type: "submit", class: "btn btn-primary btn-block" }, t("login.submit"));

    async function doLogin(email, password) {
      errorSlot.replaceChildren();
      if (!String(email).trim() || !password) {
        errorSlot.append(banner("error", t("login.missing")));
        return;
      }
      submit.disabled = true;
      submit.textContent = t("login.signingIn");
      try {
        state.user = await state.store.signIn(String(email).trim(), password);
        state.tab = "new";
        render();
      } catch (error) {
        submit.disabled = false;
        submit.textContent = t("login.submit");
        errorSlot.replaceChildren(
          banner("error", error.code === "not-staff" ? t("login.notStaff") : t("login.failed", { reason: I.dbError(error) })),
        );
      }
    }

    emailInput = h("input", { class: "input", type: "email", autocomplete: "username", inputmode: "email", required: true, autocapitalize: "none" });
    passInput = h("input", { class: "input", type: "password", autocomplete: "current-password", required: true });
    const reveal = h(
      "button",
      {
        type: "button",
        onclick: () => {
          const show = passInput.type === "password";
          passInput.type = show ? "text" : "password";
          reveal.textContent = show ? t("login.hidePassword") : t("login.showPassword");
        },
      },
      t("login.showPassword"),
    );

    const demoBox = demo
      ? h(
          "div",
          { class: "demo-box" },
          h("p", null, t("mode.demoNote")),
          h("p", { class: "field-label", style: "color:var(--ink)" }, t("mode.demoTry")),
          h(
            "div",
            { class: "demo-actions" },
            h("button", { type: "button", class: "btn btn-outline btn-small", onclick: () => doLogin("admin@demo.local", "demo1234") }, t("mode.demoAdmin")),
            h("button", { type: "button", class: "btn btn-outline btn-small", onclick: () => doLogin("rina@demo.local", "demo1234") }, t("mode.demoCourier")),
            h(
              "button",
              {
                type: "button",
                class: "btn btn-ghost btn-small",
                onclick: () => {
                  state.store.resetDemo();
                  errorSlot.replaceChildren(banner("success", t("mode.demoResetDone")));
                },
              },
              t("mode.demoReset"),
            ),
          ),
        )
      : null;

    const bubbles = [
      ["right:-30px;top:-30px;width:120px;height:120px"],
      ["right:70px;top:80px;width:46px;height:46px"],
      ["right:24px;top:150px;width:22px;height:22px"],
    ].map(([style]) => h("span", { class: "bubble", style, "aria-hidden": "true" }));

    return h(
      "div",
      { class: "login" },
      h("div", { class: "login-top" }, langSwitch()),
      h(
        "div",
        { class: "login-grid" },
        h(
          "section",
          { class: "login-brand" },
          bubbles,
          h("div", { class: "logo-tile" }, h("img", { src: "assets/valient-logo.jpeg", alt: t("app.name") })),
          h("div", null, h("h1", { class: "login-headline" }, t("login.headline")), h("p", { class: "login-intro" }, t("login.intro"))),
        ),
        h(
          "section",
          { class: "card login-card" },
          h(
            "form",
            {
              class: "form",
              novalidate: true,
              onsubmit: (e) => {
                e.preventDefault();
                doLogin(emailInput.value, passInput.value);
              },
            },
            h("div", null, h("h2", null, t("login.title")), h("p", { class: "field-note", style: "margin-top:6px" }, t("login.hint"))),
            field(t("login.email"), emailInput),
            h("div", { class: "field" }, h("label", { for: "pw" }, t("login.password")), h("div", { class: "pw" }, Object.assign(passInput, { id: "pw" }), reveal)),
            errorSlot,
            submit,
          ),
          demoBox,
        ),
      ),
    );
  }

  /* ---------------------------------------------------------------- new order */

  function renderNewOrder(main) {
    if (!state.draft) {
      state.draft = { name: null, phone: "+620000000000", area: L.DEMO_AREAS[0], express: false, standard: "Regular", address: null, pickup: "COURIER_PICKUP", ret: "COURIER_DELIVERY", weight: "3.5", price: "40000", optIn: false, confirm: false, moreOpen: false };
    }
    const d = state.draft;
    const bind = (key) => (e) => { d[key] = e.target.type === "checkbox" ? e.target.checked : e.target.value; };

    let standardSelect;
    const submit = h("button", { type: "submit", class: "btn btn-primary btn-block" }, t("new.submit"));

    const expressToggle = h(
      "label",
      { class: "switch" },
      h("span", null, h("b", null, t("new.express")), h("span", { class: "field-note" }, t("new.expressNote"))),
      h("input", {
        type: "checkbox",
        checked: d.express,
        onchange: (e) => {
          d.express = e.target.checked;
          standardSelect.disabled = d.express;
        },
      }),
      h("span", { class: "track", "aria-hidden": "true" }),
    );

    standardSelect = select(
      [{ value: "Regular", label: t("service.Regular") }, { value: "Next Day", label: t("service.Next Day") }],
      d.standard,
      (v) => { d.standard = v; },
      { disabled: d.express },
    );

    const form = h(
      "form",
      { class: "form", novalidate: true, onsubmit: onSubmit },
      h("h2", { class: "field-label", style: "font-size:1.1rem" }, t("new.details")),
      field(t("new.name"), h("input", { class: "input", type: "text", autocomplete: "off", value: d.name ?? t("new.defaultName"), oninput: bind("name") })),
      field(t("new.phone"), h("input", { class: "input", type: "tel", inputmode: "tel", autocomplete: "off", value: d.phone, oninput: bind("phone") })),
      field(t("new.area"), select(L.DEMO_AREAS.map((a) => ({ value: a, label: a })), d.area, (v) => { d.area = v; }), t("new.areaNote")),
      expressToggle,
      field(t("new.standard"), standardSelect),
      h(
        "details",
        { class: "more", open: d.moreOpen, ontoggle: (e) => { d.moreOpen = e.target.open; } },
        h("summary", null, t("new.more")),
        h(
          "div",
          { class: "form" },
          field(t("new.address"), h("input", { class: "input", type: "text", autocomplete: "off", value: d.address ?? t("new.defaultAddress"), oninput: bind("address") })),
          field(t("new.pickupMethod"), select(L.PICKUP_METHODS.map((m) => ({ value: m, label: t("pickup." + m) })), d.pickup, (v) => { d.pickup = v; })),
          field(t("new.returnMethod"), select(L.RETURN_METHODS.map((m) => ({ value: m, label: t("return." + m) })), d.ret, (v) => { d.ret = v; })),
          h(
            "div",
            { class: "row-2" },
            field(t("new.weight"), h("input", { class: "input", type: "number", inputmode: "decimal", min: "0.1", step: "0.1", value: d.weight, oninput: bind("weight") })),
            field(t("new.price"), h("input", { class: "input", type: "number", inputmode: "numeric", min: "0", step: "1000", value: d.price, oninput: bind("price") })),
          ),
          h("label", { class: "check" }, h("input", { type: "checkbox", checked: d.optIn, onchange: bind("optIn") }), h("span", null, t("new.optIn"), h("span", { class: "field-note" }, t("new.optInNote")))),
        ),
      ),
      h("label", { class: "check" }, h("input", { type: "checkbox", checked: d.confirm, onchange: bind("confirm") }), h("span", null, t("new.confirm"))),
      submit,
    );

    async function onSubmit(e) {
      e.preventDefault();
      const name = (d.name ?? t("new.defaultName")).trim();
      const phone = d.phone.trim();
      const address = (d.address ?? t("new.defaultAddress")).trim();
      const weight = Number(d.weight);
      const price = Number(d.price);
      const fail = (key, vars) => { setFlash("error", key, vars); render(); };

      if (!d.confirm) return fail("new.needConfirm");
      if (!name || !phone || !address) return fail("new.needFields");
      if (!(weight >= 0.1) || !(price >= 0)) return fail("new.needNumbers");

      submit.disabled = true;
      submit.textContent = t("new.creating");
      try {
        const order = await state.store.createOrder({
          customer_name: name,
          customer_phone: phone,
          address,
          zone_area: d.area,
          service_type: d.express ? "Express" : d.standard,
          pickup_method: d.pickup,
          return_method: d.ret,
          whatsapp_opt_in: d.optIn,
          weight_kg: weight,
          total_price: price,
        });
        state.draft = null;
        setFlash("success", "new.created", { code: order.order_code, status: statusLabel(order.status) }, "new.assignHint");
        render();
      } catch (error) {
        setFlash("error", "new.failed", { reason: I.dbError(error) });
        render();
      }
    }

    main.append(h("div", { class: "page-narrow", style: "max-width:640px" }, pageHead("new.title", "new.subtitle"), h("div", { class: "card" }, form)));
  }

  /* ------------------------------------------------------------------ tickets */

  function ticket({ code, chips, children }) {
    return h(
      "article",
      { class: "ticket" },
      h("div", { class: "ticket-head" }, h("div", { class: "ticket-code" }, code || "-"), h("div", { class: "ticket-meta" }, chips)),
      h("div", { class: "ticket-perf", "aria-hidden": "true" }),
      h("div", { class: "ticket-body" }, children),
    );
  }

  function facts(...items) {
    return h("div", { class: "ticket-facts" }, items.filter(Boolean).map((x) => h("span", null, x)));
  }

  /* ------------------------------------------------------------------ process */

  async function renderProcess(main, token) {
    const refresh = h("button", { type: "button", class: "btn btn-outline btn-small", onclick: () => render() }, t("top.refresh"));
    main.append(pageHead("process.title", "process.subtitle", refresh));
    const body = h("div", null, loading());
    main.append(body);

    let orders;
    try {
      orders = await state.store.listOrders();
    } catch (error) {
      if (token !== renderToken) return;
      body.replaceChildren(banner("error", t("process.loadFailed", { reason: I.dbError(error) })));
      return;
    }
    if (token !== renderToken) return;
    if (!orders.length) {
      body.replaceChildren(h("div", { class: "empty" }, t("process.empty")));
      return;
    }

    const cards = orders.map((order) => {
      let action = null;
      if (L.INTAKE_STATUSES.includes(order.status)) action = ["process.intake", (id) => state.store.markReceived(id)];
      else if (order.status === "Processing") action = ["process.ready", (id) => state.store.markReady(id)];
      else if (order.status === "Ready for delivery" && order.return_method === "CUSTOMER_PICKUP") action = ["process.collected", (id) => state.store.completeCustomerPickup(id)];

      const when = order.service_deadline
        ? t("process.due", { when: I.formatDateTime(order.service_deadline) })
        : order.delivery_eligible_at
          ? t("process.from", { when: I.formatDateTime(order.delivery_eligible_at) })
          : null;

      let button = null;
      if (action) {
        button = h("button", { type: "button", class: "btn btn-primary btn-block", onclick: async (e) => {
          e.currentTarget.disabled = true;
          try {
            await action[1](order.order_id);
            setFlash("success", "process.updated", { code: order.order_code });
          } catch (error) {
            setFlash("error", "process.failed", { reason: I.dbError(error) });
          }
          render();
        } }, t(action[0]));
      }

      return ticket({
        code: order.order_code,
        chips: serviceChip(order.service_type),
        children: [
          h("div", { class: "ticket-name" }, order.customer_name),
          h("div", { class: "ticket-addr" }, order.address),
          facts(order.zone_area, t("common.weight", { kg: order.weight_kg }), I.formatMoney(order.total_price), when),
          h("div", null, statusChip(order.status)),
          button ? h("div", { class: "ticket-actions" }, button) : h("p", { class: "field-note" }, order.status === "Delivered" ? "" : t("process.noAction")),
        ],
      });
    });
    body.replaceChildren(h("div", { class: "tickets" }, cards));
  }

  /* ------------------------------------------------------------------- assign */

  async function renderAssign(main, token) {
    const dateInput = h("input", { class: "input", type: "date", value: state.assignDate, onchange: (e) => { if (e.target.value) { state.assignDate = e.target.value; render(); } } });
    main.append(pageHead("assign.title", "assign.subtitle"), h("div", { style: "max-width:260px;margin-bottom:18px" }, field(t("assign.date"), dateInput)));
    const body = h("div", null, loading());
    main.append(body);

    let couriers;
    let tasks;
    try {
      [couriers, tasks] = await Promise.all([state.store.listCouriers(), state.store.listUnassignedTasks(state.assignDate)]);
    } catch (error) {
      if (token !== renderToken) return;
      body.replaceChildren(banner("error", t("assign.loadFailed", { reason: I.dbError(error) })));
      return;
    }
    if (token !== renderToken) return;

    tasks = tasks.filter((task) => {
      const status = L.relatedOrder(task).status;
      return (task.task_type === "PICKUP" && status === "Awaiting pickup") || (task.task_type === "DELIVERY" && status === "Ready for delivery");
    });

    if (!couriers.length) return body.replaceChildren(h("div", { class: "empty" }, t("assign.noCouriers")));
    if (!tasks.length) return body.replaceChildren(h("div", { class: "empty" }, t("assign.empty")));

    const cards = tasks.map((task) => {
      const order = L.relatedOrder(task);
      let picker;
      picker = select(couriers.map((c) => ({ value: c.user_id, label: c.name })), couriers[0].user_id, () => {});
      return ticket({
        code: order.order_code,
        chips: [h("span", { class: "chip chip-type" }, taskLabel(task.task_type)), serviceChip(order.service_type)],
        children: [
          h("div", { class: "ticket-name" }, order.customer_name),
          facts(order.zone_area),
          field(t("assign.courier"), picker),
          h("div", { class: "ticket-actions" }, h("button", { type: "button", class: "btn btn-primary btn-block", onclick: async (e) => {
            e.currentTarget.disabled = true;
            const courier = couriers.find((c) => c.user_id === picker.value);
            try {
              await state.store.assignTask(task.task_id, picker.value, Number(task.priority_rank || 999), String(task.shift_date));
              setFlash("success", "assign.done", { code: order.order_code || "", name: courier.name });
            } catch (error) {
              setFlash("error", "assign.failed", { reason: I.dbError(error) });
            }
            render();
          } }, t("assign.submit"))),
        ],
      });
    });
    body.replaceChildren(h("div", { class: "tickets" }, cards));
  }

  /* ------------------------------------------------------------------ courier */

  async function renderCourier(main, token) {
    const date = today();
    const body = h("div", null, loading());
    main.append(body);

    let route;
    try {
      route = await state.store.listRoute(date);
    } catch (error) {
      if (token !== renderToken) return;
      body.replaceChildren(banner("error", t("courier.loadFailed", { reason: I.dbError(error) })));
      return;
    }
    if (token !== renderToken) return;

    const tasks = route.flatMap((zone) => zone.tasks);
    if (state.selectedTaskId) {
      const selected = tasks.find((task) => task.task_id === state.selectedTaskId);
      if (selected) return body.replaceChildren(courierDetail(selected));
      state.selectedTaskId = null;
    }

    const refresh = h("button", { type: "button", class: "btn btn-outline btn-small", onclick: () => render() }, t("top.refresh"));
    const head = pageHead("courier.title", { text: t("courier.summary", { date: I.formatDate(date), count: tasks.length }) }, refresh);

    if (!tasks.length) return body.replaceChildren(head, h("div", { class: "empty" }, t("courier.empty")));

    const zones = route.map((zone) =>
      h(
        "section",
        { class: "zone" },
        h("h2", { class: "zone-title" }, zone.zone_area, h("span", { class: "chip" }, zone.tasks.length)),
        h(
          "div",
          { class: "tickets" },
          zone.tasks.map((task) => {
            const order = L.relatedOrder(task);
            return ticket({
              code: order.order_code,
              chips: [h("span", { class: "chip chip-type" }, taskLabel(task.task_type)), serviceChip(order.service_type)],
              children: [
                h("div", { class: "ticket-name" }, order.customer_name),
                h("div", { class: "ticket-addr" }, order.address),
                facts(t("courier.priority", { n: task.priority_rank ?? "-" }), t("common.weight", { kg: order.weight_kg })),
                h("div", null, statusChip(order.status)),
                h("div", { class: "ticket-actions" }, h("button", { type: "button", class: "btn btn-primary btn-block", onclick: () => { state.selectedTaskId = task.task_id; state.proof = null; state.flash = null; render(); } }, t(task.task_type === "DELIVERY" ? "courier.openDelivery" : "courier.openPickup"))),
              ],
            });
          }),
        ),
      ),
    );
    body.replaceChildren(head, ...zones);
  }

  function courierDetail(task) {
    const order = L.relatedOrder(task);
    const isDelivery = task.task_type === "DELIVERY";
    const steps = isDelivery ? ["Ready for delivery", "On the way to customer", "Delivered"] : ["Awaiting pickup", "On the way to pickup", "Picked up"];
    const current = steps.indexOf(order.status);

    const stepper = h(
      "ol",
      { class: "stepper", "aria-label": t("courier.stepper") },
      steps.map((s, i) => h("li", { class: i < current ? "done" : i === current ? "current" : "", "aria-current": i === current ? "step" : null }, statusLabel(s))),
    );

    let waBlock = null;
    if (["On the way to pickup", "On the way to customer"].includes(order.status)) {
      const link = h("a", { class: "btn btn-whatsapp btn-block", target: "_blank", rel: "noopener noreferrer" }, icon("chat"), t("courier.whatsapp"));
      const note = h("div");
      const refreshLink = () => {
        note.replaceChildren();
        try {
          link.href = L.whatsappLink(order.customer_phone || "", order.customer_name || "", order.order_code || "", order.status, state.waLang);
          link.removeAttribute("aria-disabled");
        } catch (error) {
          link.removeAttribute("href");
          link.setAttribute("aria-disabled", "true");
          note.append(banner("error", t("courier.waFailed", { reason: I.dbError(error) })));
        }
      };
      refreshLink();
      waBlock = h(
        "div",
        { class: "card form" },
        field(t("courier.waLang"), select(I.LANGS.map((c) => ({ value: c, label: t("lang." + c) })), state.waLang, (v) => { state.waLang = v; refreshLink(); })),
        link,
        note,
      );
    }

    let action;
    if (!isDelivery && order.status === "Awaiting pickup") action = startButton("courier.startPickup", task, order, "On the way to pickup");
    else if (!isDelivery && order.status === "On the way to pickup") action = proofForm(task, order, "Picked up");
    else if (isDelivery && order.status === "Ready for delivery") action = startButton("courier.startDelivery", task, order, "On the way to customer");
    else if (isDelivery && order.status === "On the way to customer") action = proofForm(task, order, "Delivered");
    else action = banner("info", t("courier.noAction"));

    return h(
      "div",
      { class: "detail" },
      h("div", null, h("button", { type: "button", class: "btn btn-ghost", onclick: () => { state.selectedTaskId = null; state.proof = null; render(); } }, "← " + t("courier.back"))),
      h("div", { class: "page-head" }, h("div", { class: "ticket-meta", style: "justify-content:flex-start;margin-bottom:8px" }, h("span", { class: "chip chip-type" }, taskLabel(task.task_type)), serviceChip(order.service_type)), h("h1", { class: "page-title" }, order.order_code || t("courier.detail"))),
      h("div", { class: "card" }, stepper),
      h(
        "div",
        { class: "card", style: "display:grid;gap:8px" },
        h("p", { class: "field-label" }, t(isDelivery ? "courier.deliverTo" : "courier.pickFrom")),
        h("div", { class: "ticket-name" }, order.customer_name),
        h("div", { class: "ticket-addr" }, order.address),
        facts(order.zone_area, t("common.weight", { kg: order.weight_kg }), order.total_price != null ? I.formatMoney(order.total_price) : null),
      ),
      waBlock,
      action,
    );
  }

  async function submitProgress(task, order, newStatus, file, notes, button, idleLabel) {
    button.disabled = true;
    button.textContent = t("proof.confirming");
    try {
      const { notifyError } = await state.store.updateProgress({ orderId: task.order_id, taskId: task.task_id, newStatus, file, notes });
      if (notifyError) setFlash("warn", "courier.notifyFailed", { code: order.order_code || "", reason: I.dbError(notifyError) });
      else setFlash("success", "courier.updated", { code: order.order_code || "", status: statusLabel(newStatus) });
      if (L.PROOF_REQUIRED_STATUSES.includes(newStatus)) state.selectedTaskId = null;
      state.proof = null;
    } catch (error) {
      setFlash("error", "courier.updateFailed", { reason: I.dbError(error) });
    }
    render();
  }

  function startButton(labelKey, task, order, newStatus) {
    const button = h("button", { type: "button", class: "btn btn-primary btn-block", onclick: () => submitProgress(task, order, newStatus, null, null, button) }, t(labelKey));
    return button;
  }

  function proofForm(task, order, newStatus) {
    const saved = state.proof || (state.proof = { file: null, notes: "" });
    const preview = h("img", { class: "photo-preview", alt: t("proof.label"), hidden: !saved.file });
    const errorSlot = h("div");
    let previewUrl = null;

    function showPhoto() {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      if (saved.file) {
        previewUrl = URL.createObjectURL(saved.file);
        preview.src = previewUrl;
        preview.hidden = false;
      } else {
        preview.hidden = true;
      }
      pickCamera.textContent = saved.file ? t("proof.retake") : t("proof.camera");
    }
    function onPick(e) {
      const file = e.target.files && e.target.files[0];
      e.target.value = "";
      if (!file) return;
      errorSlot.replaceChildren();
      if (!L.PROOF_MIME_TYPES.includes(file.type)) return errorSlot.append(banner("error", t("proof.type")));
      if (file.size > L.MAX_PROOF_BYTES) return errorSlot.append(banner("error", t("proof.size")));
      saved.file = file;
      showPhoto();
    }

    const camera = h("input", { class: "visually-file", type: "file", accept: "image/*", capture: "environment", tabindex: "-1", "aria-hidden": "true", onchange: onPick });
    const gallery = h("input", { class: "visually-file", type: "file", accept: "image/jpeg,image/png,image/webp", tabindex: "-1", "aria-hidden": "true", onchange: onPick });
    const pickCamera = h("button", { type: "button", class: "btn btn-outline", onclick: () => camera.click() }, t("proof.camera"));
    const pickGallery = h("button", { type: "button", class: "btn btn-outline", onclick: () => gallery.click() }, t("proof.gallery"));
    const notes = h("textarea", { class: "textarea", value: saved.notes, oninput: (e) => { saved.notes = e.target.value; } });
    const confirm = h("button", { type: "button", class: "btn btn-primary btn-block", onclick: () => {
      errorSlot.replaceChildren();
      if (!saved.file) return errorSlot.append(banner("error", t("proof.required")));
      submitProgress(task, order, newStatus, saved.file, saved.notes.trim(), confirm);
    } }, t("proof.confirm"));

    showPhoto();
    return h(
      "div",
      { class: "card form" },
      h("p", { class: "field-note" }, t("proof.hint")),
      h("div", { class: "photo-pick" }, preview, h("div", { class: "photo-buttons" }, pickCamera, pickGallery), camera, gallery),
      field(t("proof.notes"), notes),
      errorSlot,
      confirm,
    );
  }

  /* --------------------------------------------------------------------- boot */

  async function boot() {
    root.replaceChildren(loading());
    try {
      const url = (cfg.supabaseUrl || "").trim();
      const key = (cfg.supabaseKey || "").trim();
      if (url && key) {
        const allowed = (cfg.allowedSupabaseUrl || "").replace(/\/+$/, "");
        if (allowed && url.replace(/\/+$/, "") !== allowed) {
          state.fatal = "mode.blocked";
          return render();
        }
        state.store = await window.VSupabaseStore.create({ ...cfg, supabaseUrl: url, supabaseKey: key });
      } else {
        state.store = window.VLocalStore.create();
      }
      state.user = await state.store.restore();
    } catch (error) {
      state.fatal = "mode.loadFailed";
    }
    render();
  }

  boot();
})();
