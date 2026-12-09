from collections.abc import Mapping


STAGING_SUPABASE_URL = "https://yyfgjruqmzmwrgxxfvaf.supabase.co"

DEMO_AREA_TO_ZONE = {
    "Jababeka I": "Jababeka I",
    "Jababeka II": "Jababeka II",
    "Jababeka III": "Jababeka III",
}


def get_demo_config_value(
    name: str,
    environment: Mapping[str, str],
    secrets: Mapping[str, str],
) -> str:
    return environment.get(name) or secrets.get(name, "")


def is_staging_supabase_url(url: str | None) -> bool:
    return bool(url) and url.rstrip("/") == STAGING_SUPABASE_URL


def get_demo_zone_for_area(area_name: str) -> str:
    try:
        return DEMO_AREA_TO_ZONE[area_name]
    except KeyError as exc:
        raise ValueError(f"Unknown demo pickup area: {area_name}") from exc
