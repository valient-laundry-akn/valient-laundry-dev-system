import tempfile
from datetime import date, datetime
from pathlib import Path
from typing import Any

import streamlit as st
from postgrest.exceptions import APIError
from supabase_auth.errors import AuthApiError

from backend.demo_config import DEMO_AREA_TO_ZONE, get_demo_zone_for_area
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


PICKUP_METHODS = {
    "Kurir menjemput": "COURIER_PICKUP",
    "Pelanggan antar ke outlet": "CUSTOMER_DROPOFF",
}
RETURN_METHODS = {
    "Kurir mengantar": "COURIER_DELIVERY",
    "Pelanggan ambil di outlet": "CUSTOMER_PICKUP",
}
PROOF_SUFFIXES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
STANDARD_SERVICE_TYPES = {
    "Reguler": "Regular",
    "Hari berikutnya": "Next Day",
}
SERVICE_LABELS = {
    "Express": "Ekspres",
    "Regular": "Reguler",
    "Next Day": "Hari berikutnya",
}
ORDER_STATUS_LABELS = {
    "Awaiting pickup": "Menunggu penjemputan",
    "Awaiting drop-off": "Menunggu pelanggan mengantar",
    "On the way to pickup": "Kurir menuju lokasi penjemputan",
    "Picked up": "Sudah dijemput",
    "At branch": "Sudah diterima di outlet",
    "Processing": "Sedang diproses",
    "Ready for delivery": "Siap diantar",
    "On the way to customer": "Kurir sedang mengantar pesanan",
    "Delivered": "Sudah diantar",
}
TASK_LABELS = {
    "PICKUP": "Penjemputan",
    "DELIVERY": "Pengantaran",
}


def _order_for_task(task: dict[str, Any]) -> dict[str, Any]:
    order = task.get("orders")
    if isinstance(order, list):
        order = order[0] if order else None
    return order if isinstance(order, dict) else {}


def _today() -> date:
    return datetime.now(JAKARTA_TIMEZONE).date()


def _status_label(status: str | None) -> str:
    return ORDER_STATUS_LABELS.get(status or "", "Status belum diketahui")


def _service_label(service_type: str | None) -> str:
    return SERVICE_LABELS.get(service_type or "", "Layanan lainnya")


def _task_label(task_type: str) -> str:
    return TASK_LABELS.get(task_type, "Tugas")


def _render_topbar(title: str, role: str) -> None:
    role_badge = "ADMIN" if role == "Admin" else "KURIR"
    st.markdown(
        f"""
        <div class="app-topbar">
            <span class="app-topbar-title">{title}</span>
            <span class="role-badge">{role_badge}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_order_form(access_token: str) -> None:
    st.markdown('<h1 class="screen-title">Pesanan baru</h1>', unsafe_allow_html=True)
    st.markdown(
        '<p class="screen-subtitle">Masukkan data pelanggan dan pilih kawasan penjemputan.</p>',
        unsafe_allow_html=True,
    )

    with st.form("create_test_order"):
        st.markdown("### Rincian pesanan")
        customer_name = st.text_input(
            "Nama pelanggan",
            value="SIMULASI - JANGAN DIPROSES",
        )
        customer_phone = st.text_input(
            "Nomor WhatsApp",
            value="+620000000000",
        )
        pickup_area = st.selectbox(
            "Kawasan penjemputan (demo)",
            list(DEMO_AREA_TO_ZONE),
        )
        st.caption(
            "Zona mengikuti kawasan demo yang dipilih; pilihan ini bukan batas wilayah resmi."
        )
        express_service = st.toggle("Layanan ekspres", value=False)
        standard_service_label = st.selectbox(
            "Layanan standar",
            list(STANDARD_SERVICE_TYPES),
            disabled=express_service,
        )

        with st.expander("Rincian lainnya"):
            address = st.text_input(
                "Alamat pelanggan",
                value="ALAMAT SIMULASI",
            )
            pickup_label = st.selectbox("Metode penjemputan", list(PICKUP_METHODS))
            return_label = st.selectbox("Metode pengembalian", list(RETURN_METHODS))
            weight_kg = st.number_input(
                "Berat (kg)",
                min_value=0.1,
                value=3.5,
                step=0.1,
            )
            price = st.number_input(
                "Total harga (Rp)",
                min_value=0.0,
                value=40000.0,
                step=1000.0,
            )

        confirm_test_data = st.checkbox(
            "Saya memahami bahwa pesanan ini hanya untuk simulasi."
        )
        order_submitted = st.form_submit_button(
            "Buat pesanan",
            type="primary",
            use_container_width=True,
        )

    if not order_submitted:
        return
    if not confirm_test_data:
        st.error("Konfirmasi bahwa pesanan ini hanya untuk simulasi.")
        return
    if not all(
        value.strip()
        for value in (customer_name, customer_phone, address)
    ):
        st.error("Lengkapi semua data pelanggan dan penjemputan.")
        return

    zone_area = get_demo_zone_for_area(pickup_area)
    service_type = (
        "Express"
        if express_service
        else STANDARD_SERVICE_TYPES[standard_service_label]
    )
    try:
        order = create_dispatch_order(
            access_token,
            customer_name.strip(),
            customer_phone.strip(),
            address.strip(),
            zone_area.strip(),
            service_type,
            PICKUP_METHODS[pickup_label],
            RETURN_METHODS[return_label],
            False,
            weight_kg,
            price,
        )
    except (
        APIError,
        AuthApiError,
        PermissionError,
        RuntimeError,
        ValueError,
    ) as exc:
        st.error(f"Gagal membuat pesanan: {exc}")
    else:
        st.success(
            f"Pesanan {order['order_code']} berhasil dibuat · "
            f"status: {_status_label(order.get('status'))}."
        )
        st.info("Jika memerlukan Kurir, tugaskan pesanan melalui menu Penugasan.")


def _render_assignment_page(access_token: str) -> None:
    st.markdown('<h1 class="screen-title">Penugasan kurir</h1>', unsafe_allow_html=True)
    st.markdown(
        '<p class="screen-subtitle">Pilih kurir untuk tugas yang belum ditugaskan.</p>',
        unsafe_allow_html=True,
    )
    shift_date = st.date_input("Tanggal tugas", value=_today())

    try:
        couriers = get_courier_staff(access_token)
        tasks = get_unassigned_courier_tasks(
            access_token,
            shift_date.isoformat(),
        )
    except (APIError, AuthApiError, PermissionError, RuntimeError) as exc:
        st.error(f"Gagal memuat tugas penugasan: {exc}")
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
        st.info(
            "Profil Kurir belum tersedia. Buat akun Kurir dan hubungkan dengan "
            "profil Kurir sebelum menugaskan pekerjaan."
        )
        return
    if not tasks:
        st.info("Tidak ada tugas yang belum ditugaskan pada tanggal ini.")
        return

    courier_by_id = {courier["user_id"]: courier for courier in couriers}
    courier_ids = list(courier_by_id)
    for task in tasks:
        order = _order_for_task(task)
        task_type = _task_label(task["task_type"])
        with st.container(border=True):
            st.markdown(f"### {order.get('order_code', 'Pesanan')} · {task_type}")
            st.write(
                f"{order.get('customer_name', 'Pelanggan')} · "
                f"{order.get('zone_area', 'Zona')}"
            )
            selected_courier = st.selectbox(
                "Kurir",
                courier_ids,
                format_func=lambda courier_id: courier_by_id[courier_id]["name"],
                key=f"courier-for-{task['task_id']}",
            )
            if st.button(
                "Tugaskan kurir",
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
                except (
                    APIError,
                    AuthApiError,
                    PermissionError,
                    RuntimeError,
                ) as exc:
                    st.error(f"Gagal menugaskan kurir: {exc}")
                else:
                    st.session_state["admin_flash_message"] = (
                        f"Tugas {order.get('order_code', 'pesanan')} ditugaskan "
                        f"kepada {courier_by_id[selected_courier]['name']}."
                    )
                    st.rerun()


def _render_order_workflow_page(access_token: str) -> None:
    st.markdown('<h1 class="screen-title">Proses pesanan</h1>', unsafe_allow_html=True)
    st.markdown(
        '<p class="screen-subtitle">Catat penerimaan di outlet dan tandai pesanan yang siap diantar.</p>',
        unsafe_allow_html=True,
    )
    try:
        orders = get_admin_workflow_orders(access_token)
    except (APIError, AuthApiError, PermissionError, RuntimeError) as exc:
        st.error(f"Gagal memuat pesanan: {exc}")
        return

    if not orders:
        st.info("Belum ada pesanan untuk diproses. Buat pesanan demo terlebih dahulu.")
        return

    intake_statuses = {
        "Awaiting pickup",
        "Awaiting drop-off",
        "Picked up",
        "At branch",
    }
    for order in orders:
        order_status = order.get("status", "Unknown")
        with st.container(border=True):
            st.caption(
                f"PESANAN #{order.get('order_code', '—')} · "
                f"{_service_label(order.get('service_type'))}"
            )
            st.markdown(f"### {order.get('customer_name', 'Pelanggan')}")
            st.write(
                f"{order.get('zone_area', 'Zona')} · "
                f"{order.get('weight_kg', 0)} kg · "
                f"Rp {int(order.get('total_price') or 0):,}".replace(",", ".")
            )
            st.write(order.get("address", ""))
            st.caption(f"Status saat ini · {_status_label(order_status)}")

            if order_status in intake_statuses:
                action_label = "Catat penerimaan di outlet"
                action = mark_laundry_received
            elif order_status == "Processing":
                action_label = "Tandai siap diantar"
                action = mark_order_ready
            else:
                st.caption("Belum ada tindakan Admin untuk status ini.")
                continue

            if st.button(
                action_label,
                type="primary",
                use_container_width=True,
                key=f"order-action-{order['order_id']}",
            ):
                try:
                    action(access_token, order["order_id"])
                except (
                    APIError,
                    AuthApiError,
                    PermissionError,
                    RuntimeError,
                ) as exc:
                    st.error(f"Gagal memperbarui pesanan: {exc}")
                else:
                    st.session_state["admin_flash_message"] = (
                        f"Pesanan {order.get('order_code', '—')} berhasil diperbarui."
                    )
                    st.rerun()


def _render_admin(access_token: str) -> None:
    page = st.selectbox(
        "Menu Admin",
        ["Pesanan baru", "Proses pesanan", "Penugasan"],
        label_visibility="collapsed",
        key="admin_menu",
    )
    flash_message = st.session_state.pop("admin_flash_message", None)
    if flash_message:
        st.success(flash_message)
    if page == "Pesanan baru":
        _render_order_form(access_token)
    elif page == "Proses pesanan":
        _render_order_workflow_page(access_token)
    else:
        _render_assignment_page(access_token)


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
            st.error("Foto bukti harus berformat JPEG, PNG, atau WebP.")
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

    st.session_state["courier_flash_message"] = (
        f"Pesanan {order.get('order_code', '—')} diperbarui: "
        f"{_status_label(new_status)}."
    )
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
        _run_progress_update(
            access_token,
            task,
            order,
            new_status,
            proof_photo,
            notes,
        )
    except (
        APIError,
        AuthApiError,
        FileNotFoundError,
        OSError,
        PermissionError,
        RuntimeError,
        ValueError,
    ) as exc:
        st.error(f"Gagal memperbarui tugas: {exc}")


def _render_proof_form(
    access_token: str,
    task: dict[str, Any],
    order: dict[str, Any],
    new_status: str,
) -> None:
    st.info("Ambil foto bukti dengan kamera ponsel atau pilih dari galeri.")
    with st.form(f"proof-{task['task_id']}"):
        camera_photo = st.camera_input("Foto bukti")
        gallery_photo = st.file_uploader(
            "Pilih foto dari galeri",
            type=["jpg", "jpeg", "png", "webp"],
        )
        notes = st.text_area("Catatan (opsional)")
        submitted = st.form_submit_button(
            "Konfirmasi penyelesaian",
            type="primary",
            use_container_width=True,
        )
    if submitted:
        proof_photo = camera_photo or gallery_photo
        if proof_photo is None:
            st.error("Foto bukti wajib diunggah untuk menyelesaikan tugas.")
            return
        _submit_progress(
            access_token,
            task,
            order,
            new_status,
            proof_photo,
            notes,
        )


def _render_courier_task_detail(
    access_token: str,
    task: dict[str, Any],
    order: dict[str, Any],
) -> None:
    if st.button("← Kembali ke daftar tugas", key="back-to-courier-queue"):
        st.session_state.pop("courier_selected_task_id", None)
        st.rerun()

    task_type = task["task_type"]
    task_label = _task_label(task_type)
    st.caption(f"PESANAN #{order.get('order_code', '—')} · {task_label.upper()}")
    st.markdown('<h1 class="screen-title">Rincian tugas</h1>', unsafe_allow_html=True)
    st.subheader(_status_label(order.get("status")))

    with st.container(border=True):
        st.markdown(
            "### Antar ke" if task_type == "DELIVERY" else "### Jemput dari"
        )
        st.markdown(f"#### {order.get('customer_name', 'Pelanggan')}")
        st.write(order.get("address", ""))
        st.caption(order.get("zone_area", "Zona tidak tersedia"))
        if order.get("service_type"):
            st.write(
                f"{_service_label(order.get('service_type'))} · "
                f"{order.get('weight_kg', 0)} kg · "
                f"Rp {int(order.get('total_price') or 0):,}".replace(",", ".")
            )

    order_status = order.get("status")
    if order_status in ("On the way to pickup", "On the way to customer"):
        try:
            whatsapp_url = generate_whatsapp_customer_link(
                order.get("customer_phone", ""),
                order.get("customer_name", "Pelanggan"),
                order.get("order_code", ""),
                order_status,
            )
        except (ValueError, PermissionError) as exc:
            st.error(f"Gagal membuat tautan WhatsApp: {exc}")
        else:
            st.link_button(
                "Hubungi pelanggan melalui WhatsApp",
                whatsapp_url,
                use_container_width=True,
            )

    if task_type == "PICKUP" and order_status == "Awaiting pickup":
        if st.button(
            "Mulai penjemputan",
            type="primary",
            use_container_width=True,
            key=f"start-{task['task_id']}",
        ):
            _submit_progress(
                access_token,
                task,
                order,
                "On the way to pickup",
            )
    elif task_type == "PICKUP" and order_status == "On the way to pickup":
        _render_proof_form(access_token, task, order, "Picked up")
    elif task_type == "DELIVERY" and order_status == "Ready for delivery":
        if st.button(
            "Mulai pengantaran",
            type="primary",
            use_container_width=True,
            key=f"start-{task['task_id']}",
        ):
            _submit_progress(
                access_token,
                task,
                order,
                "On the way to customer",
            )
    elif task_type == "DELIVERY" and order_status == "On the way to customer":
        _render_proof_form(access_token, task, order, "Delivered")
    else:
        st.info("Belum ada tindakan Kurir untuk tugas dengan status ini.")


def _render_courier(access_token: str) -> None:
    shift_date = _today().isoformat()
    try:
        route = get_zone_grouped_route(access_token, shift_date)
    except (APIError, AuthApiError, PermissionError, RuntimeError, ValueError) as exc:
        st.error(f"Gagal memuat daftar tugas: {exc}")
        return

    tasks = [
        task
        for zone in route
        for task in zone["tasks"]
    ]
    flash_message = st.session_state.pop("courier_flash_message", None)
    if flash_message:
        st.success(flash_message)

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
                access_token,
                selected_task,
                _order_for_task(selected_task),
            )
            return

    st.markdown('<h1 class="screen-title">Daftar tugas</h1>', unsafe_allow_html=True)
    st.markdown(
        f'<p class="screen-subtitle">{shift_date} · {len(tasks)} tugas menunggu</p>',
        unsafe_allow_html=True,
    )
    if not tasks:
        st.info("Belum ada tugas untuk tanggal ini. Minta Admin menugaskan tugas kepadamu.")
        return

    for zone in route:
        st.markdown(f"### {zone['zone_area']}")
        for task in zone["tasks"]:
            order = _order_for_task(task)
            task_type = _task_label(task["task_type"])
            with st.container(border=True):
                st.caption(
                    f"Prioritas #{task.get('priority_rank', '—')} · {task_type}"
                )
                st.markdown(f"### {order.get('order_code', 'Pesanan')}")
                st.markdown(f"#### {order.get('customer_name', 'Pelanggan')}")
                st.write(order.get("address", ""))
                st.caption(
                    f"{order.get('zone_area', zone['zone_area'])} · "
                    f"{_service_label(order.get('service_type'))} · "
                    f"{order.get('weight_kg', 0)} kg"
                )
                st.write(_status_label(order.get("status")))
                if st.button(
                    "Lihat pengantaran"
                    if task["task_type"] == "DELIVERY"
                    else "Lihat penjemputan",
                    type="primary",
                    use_container_width=True,
                    key=f"open-{task['task_id']}",
                ):
                    st.session_state["courier_selected_task_id"] = task["task_id"]
                    st.rerun()


def render_staff_dashboard(staff_session: dict[str, Any]) -> None:
    staff_user = staff_session["user"]
    role = staff_user.get("role")
    if role not in ("Admin", "Courier"):
        st.error("Profil ini tidak memiliki peran Admin atau Kurir yang didukung.")
        return

    _render_topbar("Pengelola pesanan" if role == "Admin" else "Valient Laundry", role)
    st.caption(f"Masuk sebagai {staff_user['name']}")
    if st.button("Keluar", key="staff-sign-out"):
        st.session_state.pop("staff_session", None)
        st.session_state.pop("courier_selected_task_id", None)
        st.rerun()

    access_token = staff_session["access_token"]
    if role == "Admin":
        _render_admin(access_token)
    else:
        _render_courier(access_token)
