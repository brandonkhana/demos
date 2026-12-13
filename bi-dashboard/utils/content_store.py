import json
import re
from datetime import datetime
from pathlib import Path

BASE_STORAGE = Path("storage/clients")

DEFAULT_BRAND_KIT = {
    "primary_color": "#121212",
    "secondary_color": "#F3F2EE",
    "accent_color": "#4F46E5",
    "heading_font": "Inter / Editorial Serif",
    "body_font": "Inter",
    "tone_of_voice": "Editorial, percaya diri, ringkas, tanpa bahasa klise.",
    "logo_path": "",
}

DEFAULT_SCENES = [
    {
        "scene_id": 1,
        "label": "Scene 1: Hook",
        "start": "00:00",
        "end": "00:04",
        "caption": "Kenapa banyak ruang komersial bagus tapi sepi traffic?",
        "visual_style": "Talking Head Normal",
        "transition": "Light Leak",
        "sfx": "Whoosh Soft",
    },
    {
        "scene_id": 2,
        "label": "Scene 2: Poin 1",
        "start": "00:04",
        "end": "00:10",
        "caption": "Bukan cuma soal estetika, tapi alur ruang yang bikin betah.",
        "visual_style": "B-Roll + Grid",
        "transition": "Glare Shake",
        "sfx": "Pop Subtle",
    },
    {
        "scene_id": 3,
        "label": "Scene 3: CTA",
        "start": "00:10",
        "end": "00:15",
        "caption": "Konsultasi layout ruang komersial via link di bio.",
        "visual_style": "Text-Only Gradient",
        "transition": "Wipe Clean",
        "sfx": "Chime Minimal",
    },
]


def _slug(text: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9]+", "_", str(text or "item").strip()).strip("_")
    return clean or "item"


def get_client_dirs(client_name: str) -> dict[str, Path]:
    root = BASE_STORAGE / _slug(client_name).lower()
    dirs = {
        "root": root,
        "brand_kit": root / "01_brand_kit",
        "raw_assets": root / "02_raw_assets",
        "drafts": root / "03_drafts",
        "final_ready": root / "04_final_ready",
    }
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    return dirs


def _state_file(client_name: str) -> Path:
    return get_client_dirs(client_name)["root"] / "workspace_state.json"


def load_workspace(client_name: str) -> dict:
    sf = _state_file(client_name)
    if sf.exists():
        try:
            return json.loads(sf.read_text(encoding="utf-8"))
        except Exception:
            pass

    state = {
        "client": client_name,
        "brand_kit": DEFAULT_BRAND_KIT.copy(),
        "raw_assets": [],
        "items": [],  # Semua project (Draft, Rendering, Need Review, Ready to Post, Posted)
    }
    save_workspace(client_name, state)
    return state


def save_workspace(client_name: str, state: dict) -> None:
    sf = _state_file(client_name)
    sf.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def generate_auto_filename(client_name: str, content_type: str, short_title: str, ext: str, existing_items: list[dict]) -> str:
    base = f"{_slug(client_name)}_{_slug(content_type)}_{_slug(short_title)}"
    existing_names = {i.get("filename", "") for i in existing_items}
    version = 1
    while f"{base}_v{version}.{ext}" in existing_names:
        version += 1
    return f"{base}_v{version}.{ext}"


def save_uploaded_file(client_name: str, folder_key: str, uploaded_file, custom_name: str | None = None) -> str:
    dirs = get_client_dirs(client_name)
    fname = custom_name or uploaded_file.name
    dest = dirs[folder_key] / fname
    dest.write_bytes(uploaded_file.getbuffer())
    return str(dest)


def save_render_json(client_name: str, filename_stem: str, payload: dict) -> str:
    dirs = get_client_dirs(client_name)
    dest = dirs["drafts"] / f"{filename_stem}.json"
    dest.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return str(dest)


def now_label() -> str:
    return datetime.now().strftime("%d %b %Y, %H:%M")