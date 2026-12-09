import mimetypes
import os
import re
import uuid
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any, Literal
from urllib.parse import quote

import httpx
from dotenv import load_dotenv
from supabase import Client, create_client
from supabase.lib.client_options import SyncClientOptions


load_dotenv()

ServiceType = Literal["Express", "Regular", "Next Day"]
PickupMethod = Literal["COURIER_PICKUP", "CUSTOMER_DROPOFF"]
ReturnMethod = Literal["COURIER_DELIVERY", "CUSTOMER_PICKUP"]

JAKARTA_TIMEZONE = timezone(timedelta(hours=7), name="WIB")
PROOF_REQUIRED_STATUSES = {"Picked up", "Delivered"}
NOTIFIABLE_STATUSES = {
    "On the way to pickup",
    "Picked up",
    "On the way to customer",
    "Delivered",
}
STATUS_MESSAGES = {
    "On the way to pickup": "Kurir sedang menuju alamat untuk menjemput laundry.",
    "Picked up": "Laundry sudah dijemput kurir.",
    "On the way to customer": "Kurir sedang mengantar laundry ke alamat Anda.",
    "Delivered": "Laundry sudah diantar. Terima kasih telah menggunakan Valient Laundry.",
}
PROOF_BUCKET = "delivery-proofs"
MAX_PROOF_SIZE_BYTES = 10 * 1024 * 1024


def get_supabase_client(access_token: str | None = None) -> Client:
    """Create a client using the publishable key and optional staff JWT."""
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_PUBLISHABLE_KEY") or os.getenv(
        "SUPABASE_ANON_KEY"
    )

    if not supabase_url or not supabase_key:
        raise RuntimeError(
            "SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY environment variables "
            "are required (SUPABASE_ANON_KEY is also supported)."
        )

    options = (
        SyncClientOptions(headers={"Authorization": f"Bearer {access_token}"})
        if access_token
        else None
    )
    return create_client(supabase_url, supabase_key, options=options)


def sign_in_staff(email: str, password: str) -> dict[str, Any]:
    """Sign in an Admin or Courier and return the session token and profile."""
    client = get_supabase_client()
    auth_response = client.auth.sign_in_with_password(
        {"email": email, "password": password}
    )
    if not auth_response.session or not auth_response.user:
        raise PermissionError("Supabase Auth did not return a staff session.")

    access_token = auth_response.session.access_token
    staff_client = get_supabase_client(access_token)
    profile_response = (
        staff_client.table("users")
        .select("user_id, auth_user_id, name, role")
        .eq("auth_user_id", str(auth_response.user.id))
        .limit(1)
        .execute()
    )
    profiles = profile_response.data
    if not profiles or profiles[0]["role"] not in ("Admin", "Courier"):
        client.auth.sign_out()
        raise PermissionError("This account is not configured as Admin or Courier.")

    return {
        "access_token": access_token,
        "expires_at": auth_response.session.expires_at,
        "user": profiles[0],
    }


def _record_from_response(data: Any, operation: str) -> dict[str, Any]:
    if isinstance(data, list):
        data = data[0] if data else None
    if not isinstance(data, dict):
        raise RuntimeError(f"Supabase did not return data for {operation}.")
    return data


def _validate_service_request(
    service_type: str,
    pickup_method: str,
    return_method: str,
    now: datetime | None = None,
) -> None:
    if service_type not in ("Express", "Regular", "Next Day"):
        raise ValueError("Service must be Express, Regular, or Next Day.")
    if pickup_method not in ("COURIER_PICKUP", "CUSTOMER_DROPOFF"):
        raise ValueError("Pickup must be COURIER_PICKUP or CUSTOMER_DROPOFF.")
    if return_method not in ("COURIER_DELIVERY", "CUSTOMER_PICKUP"):
        raise ValueError("Return must be COURIER_DELIVERY or CUSTOMER_PICKUP.")

    local_now = now.astimezone(JAKARTA_TIMEZONE) if now else datetime.now(JAKARTA_TIMEZONE)
    if service_type == "Express" and local_now.time().replace(tzinfo=None) > time(17, 0):
        raise ValueError("Express orders are accepted until 17:00 WIB.")


def create_dispatch_order(
    access_token: str,
    customer_name: str,
    customer_phone: str,
    address: str,
    zone_area: str,
    service_type: ServiceType,
    pickup_method: PickupMethod,
    return_method: ReturnMethod,
    whatsapp_opt_in: bool,
    weight_kg: float = 3.5,
    price: float = 40000.0,
) -> dict[str, Any]:
    """Create an order and matching pickup/delivery tasks as an authenticated Admin."""
    _validate_service_request(service_type, pickup_method, return_method)

    client = get_supabase_client(access_token)
    response = client.rpc(
        "create_dispatch_order",
        {
            "p_customer_name": customer_name,
            "p_customer_phone": customer_phone,
            "p_address": address,
            "p_zone_area": zone_area,
            "p_service_type": service_type,
            "p_pickup_method": pickup_method,
            "p_return_method": return_method,
            "p_whatsapp_opt_in": whatsapp_opt_in,
            "p_weight_kg": weight_kg,
            "p_total_price": price,
        },
    ).execute()
    return _record_from_response(response.data, "order creation")


def mark_laundry_received(
    access_token: str,
    order_id: str,
) -> dict[str, Any]:
    """Record outlet intake and start the service deadline as an Admin."""
    client = get_supabase_client(access_token)
    response = client.rpc(
        "mark_laundry_received",
        {"p_order_id": order_id},
    ).execute()
    return _record_from_response(response.data, "outlet intake")


def mark_order_ready(access_token: str, order_id: str) -> dict[str, Any]:
    """Mark a processed order ready for delivery or customer collection."""
    client = get_supabase_client(access_token)
    response = client.rpc(
        "mark_order_ready",
        {"p_order_id": order_id},
    ).execute()
    return _record_from_response(response.data, "ready status update")


def complete_customer_pickup(
    access_token: str,
    order_id: str,
) -> dict[str, Any]:
    """Complete an order collected by the customer at the outlet."""
    client = get_supabase_client(access_token)
    response = client.rpc(
        "complete_customer_pickup",
        {"p_order_id": order_id},
    ).execute()
    return _record_from_response(response.data, "customer collection")


def assign_courier_task(
    access_token: str,
    task_id: str,
    courier_id: str,
    priority_rank: int,
    shift_date: str,
) -> dict[str, Any]:
    """Assign a task; database policy restricts this operation to Admins."""
    client = get_supabase_client(access_token)
    response = (
        client.table("courier_tasks")
        .update(
            {
                "courier_id": courier_id,
                "priority_rank": priority_rank,
                "shift_date": shift_date,
            }
        )
        .eq("task_id", task_id)
        .select("task_id, courier_id, priority_rank, shift_date")
        .execute()
    )
    return _record_from_response(response.data, "courier task assignment")


def get_courier_staff(access_token: str) -> list[dict[str, Any]]:
    """List courier profiles for an authenticated Admin's assignment screen."""
    client = get_supabase_client(access_token)
    response = (
        client.table("users")
        .select("user_id, name, phone_number")
        .eq("role", "Courier")
        .order("name")
        .execute()
    )
    return response.data


def get_admin_workflow_orders(access_token: str) -> list[dict[str, Any]]:
    """List recent orders for an authenticated Admin's intake/ready workflow."""
    client = get_supabase_client(access_token)
    response = (
        client.table("orders")
        .select(
            "order_id, order_code, customer_name, customer_phone, address, "
            "zone_area, service_type, weight_kg, total_price, status, created_at, "
            "received_at, service_deadline, delivery_eligible_at"
        )
        .order("created_at", desc=True)
        .limit(50)
        .execute()
    )
    return response.data


def get_unassigned_courier_tasks(
    access_token: str,
    shift_date: str,
) -> list[dict[str, Any]]:
    """List pending tasks without a courier for an authenticated Admin."""
    client = get_supabase_client(access_token)
    response = (
        client.table("courier_tasks")
        .select(
            "task_id, order_id, task_type, priority_rank, shift_date, "
            "orders(order_code, customer_name, zone_area, service_type, status)"
        )
        .eq("shift_date", shift_date)
        .eq("status", "PENDING")
        .is_("courier_id", "null")
        .order("priority_rank")
        .execute()
    )
    return response.data


def group_tasks_by_zone(tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group tasks by the supplied area and sort tasks by priority within each area."""
    grouped: dict[str, dict[str, Any]] = {}

    for task in tasks:
        order = task.get("orders")
        if isinstance(order, list):
            order = order[0] if order else None
        if not isinstance(order, dict) or not order.get("zone_area"):
            raise ValueError("Each courier task must include its order's zone_area.")

        zone_area = str(order["zone_area"]).strip()
        normalized_zone = zone_area.casefold()
        if normalized_zone not in grouped:
            grouped[normalized_zone] = {"zone_area": zone_area, "tasks": []}
        grouped[normalized_zone]["tasks"].append(task)

    route = [grouped[key] for key in sorted(grouped)]
    for zone in route:
        zone["tasks"].sort(
            key=lambda task: (
                int(task.get("priority_rank", 999)),
                (
                    (_related_order(task).get("service_deadline"))
                    or (_related_order(task).get("delivery_eligible_at"))
                    or ""
                ),
                _related_order(task).get("order_code", ""),
                task.get("task_type", ""),
            )
        )
    return route


def _related_order(task: dict[str, Any]) -> dict[str, Any]:
    order = task.get("orders")
    if isinstance(order, list):
        order = order[0] if order else None
    return order if isinstance(order, dict) else {}


def get_zone_grouped_route(
    access_token: str,
    shift_date: str,
    task_type: Literal["PICKUP", "DELIVERY"] | None = None,
) -> list[dict[str, Any]]:
    """Get pending tasks grouped by zone; RLS limits couriers to assigned work."""
    client = get_supabase_client(access_token)
    query = (
        client.table("courier_tasks")
        .select(
            "task_id, order_id, courier_id, task_type, status, priority_rank, "
            "shift_date, orders(order_id, order_code, zone_area, service_type, "
            "service_deadline, delivery_eligible_at, address, customer_name, "
            "customer_phone, pickup_method, return_method, weight_kg, total_price, "
            "status)"
        )
        .eq("shift_date", shift_date)
        .eq("status", "PENDING")
    )
    if task_type is not None:
        if task_type not in ("PICKUP", "DELIVERY"):
            raise ValueError("task_type must be PICKUP or DELIVERY.")
        query = query.eq("task_type", task_type)

    return group_tasks_by_zone(query.execute().data)


def upload_delivery_proof(
    access_token: str,
    order_id: str,
    task_id: str,
    photo_file: str | Path,
) -> str:
    """Upload a private proof image for an assigned courier task."""
    path = Path(photo_file)
    if not path.is_file():
        raise FileNotFoundError(f"Proof photo not found: {path}")
    if path.stat().st_size > MAX_PROOF_SIZE_BYTES:
        raise ValueError("Proof photos must be 10 MB or smaller.")

    content_type, _ = mimetypes.guess_type(path.name)
    if content_type not in ("image/jpeg", "image/png", "image/webp"):
        raise ValueError("Proof photos must be JPEG, PNG, or WebP images.")

    client = get_supabase_client(access_token)
    object_path = f"{order_id}/{task_id}/{uuid.uuid4().hex}{path.suffix.lower()}"
    client.storage.from_(PROOF_BUCKET).upload(
        object_path,
        path.read_bytes(),
        {"content-type": content_type, "upsert": "false"},
    )
    return object_path


def _whatsapp_configuration(proof_required: bool) -> dict[str, str]:
    names = {
        "WHATSAPP_ACCESS_TOKEN": os.getenv("WHATSAPP_ACCESS_TOKEN"),
        "WHATSAPP_PHONE_NUMBER_ID": os.getenv("WHATSAPP_PHONE_NUMBER_ID"),
        "WHATSAPP_API_VERSION": os.getenv("WHATSAPP_API_VERSION"),
        "WHATSAPP_LANGUAGE_CODE": os.getenv("WHATSAPP_LANGUAGE_CODE", "id"),
        "WHATSAPP_STATUS_TEMPLATE_NAME": os.getenv("WHATSAPP_STATUS_TEMPLATE_NAME"),
    }
    if proof_required:
        names["WHATSAPP_PROOF_TEMPLATE_NAME"] = os.getenv(
            "WHATSAPP_PROOF_TEMPLATE_NAME"
        )

    missing = [name for name, value in names.items() if not value]
    if missing:
        raise RuntimeError(
            "Configure these WhatsApp settings in .env: " + ", ".join(missing)
        )
    return {name: value for name, value in names.items() if value is not None}


def _normalize_whatsapp_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone)
    if digits.startswith("0"):
        digits = "62" + digits[1:]
    if not digits:
        raise ValueError("Customer phone number is empty or invalid.")
    return digits


def _signed_proof_url(client: Client, proof_path: str) -> str:
    result = client.storage.from_(PROOF_BUCKET).create_signed_url(
        proof_path,
        3600,
    )
    signed_url = result.get("signedURL") or result.get("signedUrl")
    if not signed_url:
        raise RuntimeError("Supabase did not return a signed proof-photo URL.")
    if signed_url.startswith("http://") or signed_url.startswith("https://"):
        return signed_url

    supabase_url = os.getenv("SUPABASE_URL")
    if not supabase_url:
        raise RuntimeError("SUPABASE_URL is required to build the signed photo URL.")
    suffix = signed_url if signed_url.startswith("/") else f"/{signed_url}"
    if not suffix.startswith("/storage/v1/"):
        suffix = f"/storage/v1{suffix}"
    return f"{supabase_url.rstrip('/')}{suffix}"


def _build_whatsapp_template_payload(
    phone: str,
    customer_name: str,
    order_code: str,
    status: str,
    template_name: str,
    language_code: str,
    proof_url: str | None = None,
) -> dict[str, Any]:
    components: list[dict[str, Any]] = []
    if proof_url:
        components.append(
            {
                "type": "header",
                "parameters": [
                    {"type": "image", "image": {"link": proof_url}},
                ],
            }
        )

    components.append(
        {
            "type": "body",
            "parameters": [
                {"type": "text", "text": customer_name},
                {"type": "text", "text": order_code},
                {"type": "text", "text": STATUS_MESSAGES[status]},
            ],
        }
    )

    return {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": _normalize_whatsapp_phone(phone),
        "type": "template",
        "template": {
            "name": template_name,
            "language": {"code": language_code},
            "components": components,
        },
    }


def send_whatsapp_status_notification(
    client: Client,
    order: dict[str, Any],
    status: str,
    proof_path: str | None = None,
) -> dict[str, Any]:
    """Send an approved Meta template; proof statuses use an image-header template."""
    if status not in NOTIFIABLE_STATUSES:
        raise ValueError(f"Status '{status}' does not trigger a WhatsApp notification.")
    if not order.get("whatsapp_opt_in"):
        raise PermissionError("Customer has not opted in to WhatsApp updates.")

    proof_required = status in PROOF_REQUIRED_STATUSES
    if proof_required and not proof_path:
        raise ValueError("A proof photo is required before notifying this status.")

    config = _whatsapp_configuration(proof_required)
    template_name = (
        config["WHATSAPP_PROOF_TEMPLATE_NAME"]
        if proof_required
        else config["WHATSAPP_STATUS_TEMPLATE_NAME"]
    )
    proof_url = _signed_proof_url(client, proof_path) if proof_path else None
    payload = _build_whatsapp_template_payload(
        order["customer_phone"],
        order["customer_name"],
        order["order_code"],
        status,
        template_name,
        config["WHATSAPP_LANGUAGE_CODE"],
        proof_url,
    )

    api_version = config["WHATSAPP_API_VERSION"]
    if not re.fullmatch(r"v\d+\.\d+", api_version):
        raise ValueError("WHATSAPP_API_VERSION must look like vNN.N.")

    response = httpx.post(
        f"https://graph.facebook.com/{api_version}/"
        f"{config['WHATSAPP_PHONE_NUMBER_ID']}/messages",
        headers={"Authorization": f"Bearer {config['WHATSAPP_ACCESS_TOKEN']}"},
        json=payload,
        timeout=20.0,
    )
    response.raise_for_status()
    return response.json()


def update_delivery_progress(
    access_token: str,
    order_id: str,
    task_id: str,
    new_status: str,
    proof_file: str | Path | None = None,
    notes: str | None = None,
) -> dict[str, Any]:
    """Update an assigned courier task, record required proof, and notify opted-in customers."""
    if new_status not in (
        "On the way to pickup",
        "Picked up",
        "On the way to customer",
        "Delivered",
    ):
        raise ValueError(f"Status '{new_status}' tidak valid.")

    proof_required = new_status in PROOF_REQUIRED_STATUSES
    if proof_required and proof_file is None:
        raise ValueError(f"A proof photo is required for '{new_status}'.")
    if not proof_required and proof_file is not None:
        raise ValueError(f"A proof photo is not used for '{new_status}'.")

    client = get_supabase_client(access_token)
    order_response = (
        client.table("orders")
        .select("order_id, customer_name, customer_phone, order_code, whatsapp_opt_in")
        .eq("order_id", order_id)
        .limit(1)
        .execute()
    )
    order = _record_from_response(order_response.data, "order lookup")

    should_notify = bool(order.get("whatsapp_opt_in")) and new_status in NOTIFIABLE_STATUSES
    if should_notify:
        _whatsapp_configuration(proof_required)

    proof_path = (
        upload_delivery_proof(access_token, order_id, task_id, proof_file)
        if proof_file is not None
        else None
    )
    response = client.rpc(
        "update_order_progress",
        {
            "p_order_id": order_id,
            "p_task_id": task_id,
            "p_new_status": new_status,
            "p_proof_path": proof_path,
            "p_notes": notes,
        },
    ).execute()
    updated_order = _record_from_response(response.data, "courier progress update")

    if should_notify:
        try:
            send_whatsapp_status_notification(
                client,
                updated_order,
                new_status,
                proof_path,
            )
        except (httpx.HTTPError, RuntimeError) as error:
            raise RuntimeError(
                "Order status and proof were saved, but the WhatsApp notification "
                f"could not be sent ({type(error).__name__})."
            ) from error

    return updated_order


def generate_whatsapp_customer_link(
    customer_phone: str,
    customer_name: str,
    order_code: str,
    status: str,
) -> str:
    """Generate a manual WhatsApp link as a fallback to automatic notifications."""
    if status not in STATUS_MESSAGES:
        raise ValueError(f"Status '{status}' does not have a customer message.")

    message = (
        f"Halo {customer_name}, update pengiriman pesanan #{order_code} "
        f"dari Valient Laundry!\n{STATUS_MESSAGES[status]}"
    )
    phone = _normalize_whatsapp_phone(customer_phone)
    return f"https://wa.me/{phone}?text={quote(message)}"
