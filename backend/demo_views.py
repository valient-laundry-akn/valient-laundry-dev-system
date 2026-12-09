import tempfile
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable

import streamlit as st
from postgrest.exceptions import APIError
from supabase_auth.errors import AuthApiError

from backend.demo_config import DEMO_AREA_TO_ZONE, get_demo_zone_for_area
from backend.demo_theme import render_header, render_status_chip
from backend.dispatch_service import (
    JAKARTA_TIMEZONE,
    assign_courier_task,
    create_dispatch_order,
    generate_whatsapp_customer_link,
    get_admin_workflow_orders,
    get_courier_staff,
    get_unassigned_courier_tasks,
    get_zone_grouped_route,
    mark_laundry_received,
    mark_order_ready,
    update_delivery_progress,
)
from backend.i18n import DEFAULT_LANG, STRINGS, current_lang, format_rupiah, t


# Option ids are what the database stores; the on-screen label comes from i18n.
PICKUP_METHODS = ["COURIER_PICKUP", "CUSTOMER_DROPOFF"]
RETURN_METHODS = ["COURIER_DELIVERY", "CUSTOMER_PICKUP"]
STANDARD_SERVICE_TYPES = ["Regular", "Next Day"]
PROOF_SUFFIXES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
ADMIN_PAGES = ["new", "process", "assign"]
INTAKE_STATUSES = {
    "Awaiting pickup",
    "Awaiting drop-off",
    "Picked up",
    "At branch",
}

# Simulation marker saved with demo orders. Kept the same in both languages so
# test data is easy to find and clean up in the staging database.
SIMULATION_NAME = "SIMULASI - JANGAN DIPROSES"
SIMULATION_ADDRESS = "ALAMAT SIMULASI"

BACKEND_ERRORS = (APIError, AuthApiError, PermissionError, RuntimeError)


def _order_for_task(task: dict[str, Any]) -> dict[str, Any]:
    order = task.get("orders")
    if isinstance(order, list):
        order = order[0] if order else None
    return order if isinstance(order, dict) else {}


def _today() -> date:
    return datetime.now(JAKARTA_TIMEZONE).date()


def _status_label(status: str | None) -> str:
    key = f"status_{status}"
    return t(key) if status and _has_text(key) else t("status_unknown")


def _service_label(service_type: str | None) -> str:
    key = f"service_{service_type}"
    return t(key) if service_type and _has_text(key) else t("service_other")


def _task_label(task_type: str | None) -> str:
    key = f"task_{task_type}"
    return t(key) if task_type and _has_text(key) else t("task_other")


def _has_text(key: str) -> bool:
    return key in STRINGS[DEFAULT_LANG]


def _localized_selectbox(label: str, options: list[str], *, key: str, format_func, **kwargs) -> str:
    """Selectbox whose visible option text follows the language.

    The language is part of the widget key so the browser redraws the chosen
    label; the choice itself is kept in session state across a language switch.
    """
    store = f"{key}_choice"
    current = st.session_state.get(store, options[0])
    index = options.index(current) if current in options else 0
    choice = st.selectbox(
        label,
        options,
        index=index,
        format_func=format_func,
        key=f"{key}_{current_lang()}",
        **kwargs,
    )
    st.session_state[store] = choice
    return choice


def _flash(key: str, **values: Any) -> None:
    """Remember a message by key so it is shown in the language active when it appears."""
    st.session_state["flash"] = (key, values)


def _show_flash() -> None:
    message = st.session_state.pop("flash", None)
    if message:
        key, values = message
        resolved = {
            name: _status_label(value) if name == "status" else value
            for name, value in values.items()
        }
        st.success(t(key, **resolved))


def _screen_heading(title_key: str, subtitle: str) -> None:
    st.markdown(f'<h1 class="screen-title">{t(title_key)}</h1>', unsafe_allow_html=True)
    st.markdown(f'<p class="screen-subtitle">{subtitle}</p>', unsafe_allow_html=True)


def _order_summary_line(order: dict[str, Any]) -> str:
    return (
        f"{order.get('zone_area', t('zone_default'))} · "
        f"{order.get('weight_kg', 0)} kg · "
        f"{format_rupiah(order.get('total_price'))}"
    )


# --------------------------------------------------------------------------
# Admin
# --------------------------------------------------------------------------


def _render_order_form(access_token: str) -> None:
    _screen_heading("new_title", t("new_subtitle"))

    with st.form("create_test_order"):
        st.markdown(f"### {t('order_details')}")
        customer_name = st.text_input(t("customer_name"), value=SIMULATION_NAME, key="form_name")
        customer_phone = st.text_input(t("customer_phone"), value="+620000000000", key="form_phone")
        pickup_area = st.selectbox(t("pickup_area"), list(DEMO_AREA_TO_ZONE), key="form_area")
        st.caption(t("zone_caption"))
        express_service = st.toggle(t("express_toggle"), value=False, key="form_express")
        standard_service = _localized_selectbox(
            t("standard_service"),
            STANDARD_SERVICE_TYPES,
            format_func=_service_label,
            disabled=express_service,
            key="form_standard",
        )

        with st.expander(t("more_details")):
            address = st.text_input(t("address"), value=SIMULATION_ADDRESS, key="form_address")
            pickup_method = _localized_selectbox(
                t("pickup_method"),
                PICKUP_METHODS,
                format_func=lambda value: t(f"pickup_{value}"),
                key="form_pickup",
            )
            return_method = _localized_selectbox(
                t("return_method"),
                RETURN_METHODS,
                format_func=lambda value: t(f"return_{value}"),
                key="form_return",
            )
            weight_kg = st.number_input(
                t("weight"), min_value=0.1, value=3.5, step=0.1, key="form_weight"
            )
            price = st.number_input(
                t("price"), min_value=0.0, value=40000.0, step=1000.0, key="form_price"
            )

        confirm_test_data = st.checkbox(t("confirm_sim"), key="form_confirm")
        order_submitted = st.form_submit_button(
            t("create_order"), type="primary", use_container_width=True
        )

    if not order_submitted:
        return
    if not confirm_test_data:
        st.error(t("confirm_required"))
        return
    if not all(value.strip() for value in (customer_name, customer_phone, address)):
        st.error(t("fill_all"))
        return

    zone_area = get_demo_zone_for_area(pickup_area)
    service_type = "Express" if express_service else standard_service
    try:
        order = create_dispatch_order(
            access_token,
            customer_name.strip(),
            customer_phone.strip(),
            address.strip(),
            zone_area.strip(),
            service_type,
            pickup_method,
            return_method,
            False,
            weight_kg,
            price,
        )
    except (*BACKEND_ERRORS, ValueError) as exc:
        st.error(t("create_failed", error=exc))
    else:
        st.success(
            t(
                "order_created",
                code=order["order_code"],
                status=_status_label(order.get("status")),
            )
        )
        st.info(t("assign_hint"))


def _render_assignment_page(access_token: str) -> None:
    _screen_heading("assign_title", t("assign_subtitle"))
    shift_date = st.date_input(t("shift_date"), value=_today())

    try:
        couriers = get_courier_staff(access_token)
        tasks = get_unassigned_courier_tasks(access_token, shift_date.isoformat())
    except BACKEND_ERRORS as exc:
        st.error(t("assign_load_failed", error=exc))
        return

    tasks = [
        task
        for task in tasks
        if (
            task["task_type"] == "PICKUP"
            and _order_for_task(task).get("status") == "Awaiting pickup"
        )
        or (
            task["task_type"] == "DELIVERY"
            and _order_for_task(task).get("status") == "Ready for delivery"
        )
    ]

    if not couriers:
        st.info(t("no_couriers"))
        return
    if not tasks:
        st.info(t("no_unassigned"))
        return

    pickup_count = sum(task["task_type"] == "PICKUP" for task in tasks)
    metric_left, metric_right = st.columns(2)
    metric_left.metric(t("metric_pickups"), pickup_count)
    metric_right.metric(t("metric_deliveries"), len(tasks) - pickup_count)

    courier_by_id = {courier["user_id"]: courier for courier in couriers}
    courier_ids = list(courier_by_id)
    for task in tasks:
        order = _order_for_task(task)
        with st.container(border=True):
            st.markdown(
                f"### {order.get('order_code', t('order_default'))} · "
                f"{_task_label(task['task_type'])}"
            )
            st.write(
                f"{order.get('customer_name', t('customer_default'))} · "
                f"{order.get('zone_area', t('zone_default'))}"
            )
            selected_courier = st.selectbox(
                t("courier"),
                courier_ids,
                format_func=lambda courier_id: courier_by_id[courier_id]["name"],
                key=f"courier-for-{task['task_id']}",
            )
            if st.button(
                t("assign_button"),
                type="primary",
                use_container_width=True,
                key=f"assign-{task['task_id']}",
            ):
                try:
                    assign_courier_task(
                        access_token,
                        task["task_id"],
                        selected_courier,
                        int(task.get("priority_rank") or 999),
                        str(task["shift_date"]),
                    )
                except BACKEND_ERRORS as exc:
                    st.error(t("assign_failed", error=exc))
                else:
                    _flash(
                        "assigned_flash",
                        code=order.get("order_code", t("order_default")),
                        name=courier_by_id[selected_courier]["name"],
                    )
                    st.rerun()


def _render_order_workflow_page(access_token: str) -> None:
    _screen_heading("process_title", t("process_subtitle"))
    try:
        orders = get_admin_workflow_orders(access_token)
    except BACKEND_ERRORS as exc:
        st.error(t("orders_load_failed", error=exc))
        return

    if not orders:
        st.info(t("no_orders"))
        return

    statuses = [order.get("status") for order in orders]
    to_receive, processing, ready = st.columns(3)
    to_receive.metric(t("metric_to_receive"), sum(s in INTAKE_STATUSES for s in statuses))
    processing.metric(t("metric_processing"), statuses.count("Processing"))
    ready.metric(t("metric_ready"), statuses.count("Ready for delivery"))

    for order in orders:
        order_status = order.get("status", "Unknown")
        with st.container(border=True):
            st.caption(
                t(
                    "order_caption",
                    code=order.get("order_code", "—"),
                    service=_service_label(order.get("service_type")),
                )
            )
            st.markdown(f"### {order.get('customer_name', t('customer_default'))}")
            st.write(_order_summary_line(order))
            st.write(order.get("address", ""))
            render_status_chip(_status_label(order_status), order_status)

            if order_status in INTAKE_STATUSES:
                action_label = t("action_receive")
                action = mark_laundry_received
            elif order_status == "Processing":
                action_label = t("action_ready")
                action = mark_order_ready
            else:
                st.caption(t("no_admin_action"))
                continue

            if st.button(
                action_label,
                type="primary",
                use_container_width=True,
                key=f"order-action-{order['order_id']}",
            ):
                try:
                    action(access_token, order["order_id"])
                except BACKEND_ERRORS as exc:
                    st.error(t("order_update_failed", error=exc))
                else:
                    _flash("order_updated", code=order.get("order_code", "—"))
                    st.rerun()


def _render_admin(access_token: str) -> None:
    page = st.segmented_control(
        t("admin_menu"),
        ADMIN_PAGES,
        format_func=lambda value: t(f"menu_{value}"),
        default="new",
        required=True,
        key="admin_menu",
        label_visibility="collapsed",
    )
    _show_flash()
    if page == "new":
        _render_order_form(access_token)
    elif page == "process":
        _render_order_workflow_page(access_token)
    else:
        _render_assignment_page(access_token)


# --------------------------------------------------------------------------
# Courier
# --------------------------------------------------------------------------


def _run_progress_update(
    access_token: str,
    task: dict[str, Any],
    order: dict[str, Any],
    new_status: str,
    proof_photo: Any | None = None,
    notes: str | None = None,
) -> None:
    if proof_photo is not None:
        suffix = PROOF_SUFFIXES.get(getattr(proof_photo, "type", ""))
        if suffix is None:
            st.error(t("proof_bad_format"))
            return

        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temporary:
                temporary.write(proof_photo.getvalue())
                temporary_path = Path(temporary.name)
            update_delivery_progress(
                access_token,
                task["order_id"],
                task["task_id"],
                new_status,
                proof_file=temporary_path,
                notes=notes or None,
            )
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
    else:
        update_delivery_progress(
            access_token,
            task["order_id"],
            task["task_id"],
            new_status,
            notes=notes or None,
        )

    _flash("courier_flash", code=order.get("order_code", "—"), status=new_status)
    if new_status in ("Picked up", "Delivered"):
        st.session_state.pop("courier_selected_task_id", None)
    st.rerun()


def _submit_progress(
    access_token: str,
    task: dict[str, Any],
    order: dict[str, Any],
    new_status: str,
    proof_photo: Any | None = None,
    notes: str | None = None,
) -> None:
    try:
        _run_progress_update(access_token, task, order, new_status, proof_photo, notes)
    except (*BACKEND_ERRORS, FileNotFoundError, OSError, ValueError) as exc:
        st.error(t("task_update_failed", error=exc))


def _render_proof_form(
    access_token: str,
    task: dict[str, Any],
    order: dict[str, Any],
    new_status: str,
) -> None:
    st.info(t("proof_hint"))
    with st.form(f"proof-{task['task_id']}"):
        camera_photo = st.camera_input(t("proof_photo"))
        gallery_photo = st.file_uploader(
            t("proof_gallery"), type=["jpg", "jpeg", "png", "webp"]
        )
        notes = st.text_area(t("proof_notes"))
        submitted = st.form_submit_button(
            t("proof_confirm"), type="primary", use_container_width=True
        )
    if submitted:
        proof_photo = camera_photo or gallery_photo
        if proof_photo is None:
            st.error(t("proof_required"))
            return
        _submit_progress(access_token, task, order, new_status, proof_photo, notes)


def _render_courier_task_detail(
    access_token: str,
    task: dict[str, Any],
    order: dict[str, Any],
) -> None:
    if st.button(t("back_to_list"), key="back-to-courier-queue"):
        st.session_state.pop("courier_selected_task_id", None)
        st.rerun()

    task_type = task["task_type"]
    order_status = order.get("status")
    st.caption(
        t(
            "task_caption",
            code=order.get("order_code", "—"),
            task=_task_label(task_type).upper(),
        )
    )
    st.markdown(f'<h1 class="screen-title">{t("task_detail_title")}</h1>', unsafe_allow_html=True)
    render_status_chip(_status_label(order_status), order_status)

    with st.container(border=True):
        st.markdown(f"### {t('deliver_to') if task_type == 'DELIVERY' else t('pickup_from')}")
        st.markdown(f"#### {order.get('customer_name', t('customer_default'))}")
        st.write(order.get("address", ""))
        st.caption(order.get("zone_area", t("zone_unavailable")))
        if order.get("service_type"):
            st.write(
                f"{_service_label(order.get('service_type'))} · "
                f"{order.get('weight_kg', 0)} kg · "
                f"{format_rupiah(order.get('total_price'))}"
            )

    if order_status in ("On the way to pickup", "On the way to customer"):
        try:
            # The link opens a chat with the customer, so its message stays Indonesian.
            whatsapp_url = generate_whatsapp_customer_link(
                order.get("customer_phone", ""),
                order.get("customer_name", "Pelanggan"),
                order.get("order_code", ""),
                order_status,
            )
        except (ValueError, PermissionError) as exc:
            st.error(t("whatsapp_failed", error=exc))
        else:
            st.link_button(
                t("contact_whatsapp"), whatsapp_url, use_container_width=True
            )

    if task_type == "PICKUP" and order_status == "Awaiting pickup":
        if st.button(
            t("start_pickup"),
            type="primary",
            use_container_width=True,
            key=f"start-{task['task_id']}",
        ):
            _submit_progress(access_token, task, order, "On the way to pickup")
    elif task_type == "PICKUP" and order_status == "On the way to pickup":
        _render_proof_form(access_token, task, order, "Picked up")
    elif task_type == "DELIVERY" and order_status == "Ready for delivery":
        if st.button(
            t("start_delivery"),
            type="primary",
            use_container_width=True,
            key=f"start-{task['task_id']}",
        ):
            _submit_progress(access_token, task, order, "On the way to customer")
    elif task_type == "DELIVERY" and order_status == "On the way to customer":
        _render_proof_form(access_token, task, order, "Delivered")
    else:
        st.info(t("no_courier_action"))


def _render_courier(access_token: str) -> None:
    shift_date = _today().isoformat()
    try:
        route = get_zone_grouped_route(access_token, shift_date)
    except (*BACKEND_ERRORS, ValueError) as exc:
        st.error(t("tasks_load_failed", error=exc))
        return

    tasks = [task for zone in route for task in zone["tasks"]]
    _show_flash()

    selected_task_id = st.session_state.get("courier_selected_task_id")
    if selected_task_id:
        selected_task = next(
            (task for task in tasks if task["task_id"] == selected_task_id),
            None,
        )
        if selected_task is None:
            st.session_state.pop("courier_selected_task_id", None)
        else:
            _render_courier_task_detail(
                access_token, selected_task, _order_for_task(selected_task)
            )
            return

    _screen_heading("tasks_title", t("tasks_subtitle", date=shift_date, count=len(tasks)))
    if not tasks:
        st.info(t("no_courier_tasks"))
        return

    pickup_count = sum(task["task_type"] == "PICKUP" for task in tasks)
    metric_left, metric_right = st.columns(2)
    metric_left.metric(t("metric_pickups"), pickup_count)
    metric_right.metric(t("metric_deliveries"), len(tasks) - pickup_count)

    for zone in route:
        st.markdown(f"### {zone['zone_area']}")
        for task in zone["tasks"]:
            order = _order_for_task(task)
            order_status = order.get("status")
            with st.container(border=True):
                st.caption(
                    t(
                        "priority",
                        rank=task.get("priority_rank", "—"),
                        task=_task_label(task["task_type"]),
                    )
                )
                st.markdown(f"### {order.get('order_code', t('order_default'))}")
                st.markdown(f"#### {order.get('customer_name', t('customer_default'))}")
                st.write(order.get("address", ""))
                st.caption(
                    f"{order.get('zone_area', zone['zone_area'])} · "
                    f"{_service_label(order.get('service_type'))} · "
                    f"{order.get('weight_kg', 0)} kg"
                )
                render_status_chip(_status_label(order_status), order_status)
                if st.button(
                    t("view_delivery")
                    if task["task_type"] == "DELIVERY"
                    else t("view_pickup"),
                    type="primary",
                    use_container_width=True,
                    key=f"open-{task['task_id']}",
                ):
                    st.session_state["courier_selected_task_id"] = task["task_id"]
                    st.rerun()


def render_staff_dashboard(
    staff_session: dict[str, Any],
    on_sign_out: Callable[[], None],
) -> None:
    staff_user = staff_session["user"]
    role = staff_user.get("role")
    if role not in ("Admin", "Courier"):
        render_header()
        st.error(t("unsupported_role"))
        return

    render_header(role=role, user_name=staff_user["name"], on_sign_out=on_sign_out)

    access_token = staff_session["access_token"]
    if role == "Admin":
        _render_admin(access_token)
    else:
        _render_courier(access_token)
