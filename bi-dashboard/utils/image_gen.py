import base64
import html
import mimetypes
import zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright

FORMAT_SIZES = {
    "4:5": (1080, 1350),
    "1:1": (1080, 1080),
    "9:16": (1080, 1920),
}

STYLE_PRESETS = {
    "diagonal_split": {
        "name": "01. Diagonal Split Editorial",
        "desc": "Cover gelap full-bleed + variasi potongan miring warm stone",
    },
    "skyline_launch": {
        "name": "02. Skyline Luxury Launch",
        "desc": "Mix atmosfer terang, floating pills, split kolom & badge",
    },
    "bold_accent": {
        "name": "03. Bold Accent UI Card",
        "desc": "Mix hero card, blok warna aksen, split foto & search bar UI",
    },
    "deep_forest": {
        "name": "04. Deep Forest Residence",
        "desc": "Mix dark forest, floating cream card, split & full-photo",
    },
    "editorial_serif": {
        "name": "05. Editorial Serif Magazine",
        "desc": "Mix dark italic cover, clean editorial, framed & minimal",
    },
    "quiet_arch": {
        "name": "06. Quiet Luxury Arch",
        "desc": "6 layout adaptif: full-bleed, arch, split, list, moody, corner-arch",
    },
}

PREVIEW_DIR = Path("storage/style_previews")


def _img_to_data_uri(path: str | Path | None) -> str:
    if not path:
        return ""
    p = Path(path)
    if not p.exists():
        return ""
    mime, _ = mimetypes.guess_type(str(p))
    mime = mime or "image/png"
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _build_style_html(
    style_key: str,
    client_name: str,
    headline: str,
    body: str,
    brand_kit: dict,
    width: int,
    height: int,
    slide_num: str = "01",
    bg_uri: str = "",
    is_cover: bool = False,
    variant: int = 0,
) -> str:
    primary = brand_kit.get("primary_color", "#141414")
    secondary = brand_kit.get("secondary_color", "#E6E3DC")
    accent = brand_kit.get("accent_color", "#EA580C")

    h_text = html.escape(headline or client_name)
    b_text = html.escape(body or "")
    c_text = html.escape(client_name)
    s_num = html.escape(slide_num)
    num_int = str(int(slide_num)) if slide_num.isdigit() else s_num

    logo_uri = _img_to_data_uri(brand_kit.get("logo_path"))
    brand_badge = (
        f'<img src="{logo_uri}" style="height:40px;max-width:220px;object-fit:contain;vertical-align:middle;" />'
        if logo_uri
        else c_text
    )

    photo_css = (
        f"background-image:url('{bg_uri}'); background-size:cover; background-position:center;"
        if bg_uri
        else "background: linear-gradient(145deg, #3A3732 0%, #171614 100%);"
    )
    grain_css = """
    .grain { position:absolute; inset:0; z-index:9; pointer-events:none; opacity:0.045;
      background-image:url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E"); }
    """
    fonts = '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Playfair+Display:ital,wght@0,400;0,500;0,600;1,400;1,500&display=swap" rel="stylesheet">'

    # 01. DIAGONAL SPLIT EDITORIAL
    if style_key == "diagonal_split":
        if is_cover or variant % 4 == 0:
            return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
            *{{box-sizing:border-box;margin:0;padding:0;}}
            body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;background:{primary};color:#F5F4F0;}}
            .bg{{position:absolute;inset:0;{photo_css}}}
            .scrim{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(12,12,12,0.82) 0%,rgba(12,12,12,0.35) 60%,rgba(12,12,12,0.18) 100%);}}
            {grain_css}
            .wrap{{position:relative;z-index:2;height:100%;padding:80px;display:flex;flex-direction:column;justify-content:space-between;}}
            .num{{font-size:28px;opacity:0.85;}}
            .h1{{font-size:74px;font-weight:400;line-height:1.12;letter-spacing:-0.03em;max-width:780px;}}
            .p{{margin-top:26px;font-size:28px;font-weight:300;line-height:1.48;opacity:0.8;max-width:650px;}}
            .line{{width:64px;height:1.5px;background:rgba(245,244,240,0.6);margin-top:40px;}}
            .foot{{font-size:18px;letter-spacing:0.16em;text-transform:uppercase;opacity:0.85;}}
            </style></head><body><div class="bg"></div><div class="scrim"></div><div class="grain"></div>
            <div class="wrap"><div class="num">{s_num}</div><div><h1 class="h1">{h_text}</h1>{f'<p class="p">{b_text}</p>' if b_text else ''}<div class="line"></div></div><div class="foot">{brand_badge}</div></div></body></html>"""

        polys = [
            "polygon(0 0, 100% 0, 100% 59%, 0 49%)",
            "polygon(0 0, 100% 0, 100% 48%, 0 60%)",
            "polygon(0 0, 100% 0, 100% 56%, 0 51%)",
        ]
        poly = polys[(variant - 1) % len(polys)]
        return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
        *{{box-sizing:border-box;margin:0;padding:0;}}
        body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;background:#1A1A1A;color:{primary};}}
        .bg{{position:absolute;inset:0;{photo_css} background-position:center bottom;}}
        .panel{{position:absolute;inset:0;background:{secondary};clip-path:{poly};z-index:2;}}
        {grain_css}
        .wrap{{position:relative;z-index:4;padding:76px 84px 0 84px;max-width:840px;}}
        .top{{display:flex;justify-content:space-between;align-items:center;}}
        .num{{font-size:28px;opacity:0.7;}}
        .line{{width:48px;height:1.5px;background:rgba(20,20,20,0.45);margin:44px 0 36px 0;}}
        .h1{{font-size:64px;font-weight:500;line-height:1.12;letter-spacing:-0.03em;}}
        .p{{margin-top:24px;font-size:28px;line-height:1.48;opacity:0.76;max-width:680px;}}
        </style></head><body><div class="bg"></div><div class="panel"></div><div class="grain"></div>
        <div class="wrap"><div class="top"><span class="num">{s_num}</span><span>{brand_badge}</span></div><div class="line"></div><h1 class="h1">{h_text}</h1>{f'<p class="p">{b_text}</p>' if b_text else ''}</div></body></html>"""

    # 02. SKYLINE LUXURY LAUNCH
    if style_key == "skyline_launch":
        v = variant % 3
        if v == 1:
            return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
            *{{box-sizing:border-box;margin:0;padding:0;}}
            body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;background:#EBF2F7;color:#0F172A;display:flex;}}
            {grain_css}
            .left{{width:48%;padding:80px 56px;display:flex;flex-direction:column;justify-content:space-between;z-index:2;}}
            .right{{width:52%;height:100%;{photo_css}}}
            .tag{{font-size:18px;letter-spacing:0.18em;text-transform:uppercase;color:#475569;font-weight:600;}}
            .h1{{font-family:'Playfair Display',serif;font-size:58px;line-height:1.12;color:#0F172A;}}
            .p{{margin-top:24px;font-size:25px;line-height:1.55;color:#334155;}}
            .badge{{background:#FFFFFF;padding:16px 26px;border-radius:14px;font-size:20px;font-weight:600;width:fit-content;box-shadow:0 8px 20px rgba(15,23,42,0.08);}}
            </style></head><body><div class="grain"></div>
            <div class="left"><div class="tag">{brand_badge}</div><div><h1 class="h1">{h_text}</h1><p class="p">{b_text}</p></div><div class="badge">Detail →</div></div>
            <div class="right"></div></body></html>"""

        if v == 2:
            return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
            *{{box-sizing:border-box;margin:0;padding:0;}}
            body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;color:#FFFFFF;}}
            .bg{{position:absolute;inset:0;{photo_css}}}
            .scrim{{position:absolute;inset:0;background:linear-gradient(180deg,rgba(15,23,42,0.55) 0%,rgba(15,23,42,0.25) 50%,rgba(15,23,42,0.72) 100%);}}
            {grain_css}
            .wrap{{position:relative;z-index:3;height:100%;padding:80px;display:flex;flex-direction:column;justify-content:space-between;}}
            .top{{display:flex;justify-content:space-between;align-items:center;font-size:18px;letter-spacing:0.18em;text-transform:uppercase;opacity:0.9;}}
            .glass{{background:rgba(255,255,255,0.14);backdrop-filter:blur(14px);border:1px solid rgba(255,255,255,0.28);border-radius:24px;padding:48px;}}
            .h1{{font-family:'Playfair Display',serif;font-size:62px;line-height:1.1;}}
            .p{{margin-top:20px;font-size:26px;line-height:1.5;opacity:0.9;}}
            </style></head><body><div class="bg"></div><div class="scrim"></div><div class="grain"></div>
            <div class="wrap"><div class="top"><span>{brand_badge}</span><span>{s_num}</span></div>
            <div class="glass"><h1 class="h1">{h_text}</h1>{f'<p class="p">{b_text}</p>' if b_text else ''}</div>
            <div class="top"><span>LUXURY EDITION</span><span>SWIPE →</span></div></div></body></html>"""

        return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
        *{{box-sizing:border-box;margin:0;padding:0;}}
        body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;background:#9EB2C4;color:#1F2937;}}
        .bg{{position:absolute;inset:0;{photo_css}}}
        .sky{{position:absolute;inset:0;background:linear-gradient(180deg, rgba(226,238,248,0.96) 0%, rgba(203,221,238,0.88) 42%, rgba(20,30,45,0.18) 100%);}}
        {grain_css}
        .wrap{{position:relative;z-index:3;height:100%;padding:72px 76px;display:flex;flex-direction:column;justify-content:space-between;text-align:center;}}
        .top{{font-size:18px;letter-spacing:0.22em;text-transform:uppercase;color:#334155;font-weight:600;}}
        .h1{{font-family:'Playfair Display',serif;font-size:74px;font-weight:500;letter-spacing:0.03em;text-transform:uppercase;line-height:1.08;color:#0F172A;}}
        .p{{margin:22px auto 0;font-size:26px;color:#334155;max-width:740px;line-height:1.45;}}
        .pills{{display:flex;justify-content:center;gap:14px;margin-top:34px;}}
        .pill{{background:rgba(255,255,255,0.92);color:#0F172A;padding:14px 28px;border-radius:999px;font-size:21px;font-weight:500;box-shadow:0 8px 24px rgba(15,23,42,0.10);}}
        .cta{{align-self:center;background:#FFFFFF;color:#0F172A;padding:18px 42px;border-radius:14px;font-size:22px;font-weight:600;letter-spacing:0.06em;box-shadow:0 12px 30px rgba(0,0,0,0.18);}}
        </style></head><body><div class="bg"></div><div class="sky"></div><div class="grain"></div>
        <div class="wrap"><div class="top">{brand_badge}</div>
        <div><h1 class="h1">{h_text}</h1>{f'<p class="p">{b_text}</p>' if b_text else ''}<div class="pills"><span class="pill">Design & Build</span><span class="pill">Commercial Space</span></div></div>
        <div class="cta">{c_text.upper()}</div></div></body></html>"""

    # 03. BOLD ACCENT UI CARD
    if style_key == "bold_accent":
        v = variant % 3
        if v == 0:
            return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
            *{{box-sizing:border-box;margin:0;padding:0;}}
            body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;background:#F3F1EC;color:#141414;}}
            {grain_css}
            .wrap{{position:relative;z-index:2;height:100%;padding:68px;display:flex;flex-direction:column;justify-content:space-between;gap:32px;}}
            .head-row{{display:flex;justify-content:space-between;gap:36px;align-items:flex-start;}}
            .h1{{font-size:58px;font-weight:700;line-height:1.1;letter-spacing:-0.025em;max-width:600px;}}
            .p{{font-size:24px;line-height:1.5;color:#52525B;max-width:300px;}}
            .photo{{flex:1;border-radius:28px;{photo_css} position:relative;}}
            .cta{{position:absolute;bottom:28px;left:28px;background:#141414;color:#FFFFFF;padding:16px 30px;border-radius:999px;font-size:21px;font-weight:600;}}
            .foot{{display:flex;justify-content:space-between;align-items:center;font-size:19px;font-weight:600;color:#52525B;}}
            </style></head><body><div class="grain"></div>
            <div class="wrap"><div class="head-row"><h1 class="h1">{h_text}</h1><p class="p">{b_text or 'Dirancang khusus untuk pertumbuhan bisnis Anda.'}</p></div>
            <div class="photo"><div class="cta">Swipe →</div></div>
            <div class="foot"><span>{brand_badge}</span><span>{s_num}</span></div></div></body></html>"""

        if v == 2:
            return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
            *{{box-sizing:border-box;margin:0;padding:0;}}
            body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;color:#FFFFFF;}}
            .bg{{position:absolute;inset:0;{photo_css}}}
            .scrim{{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,0.15) 0%,rgba(0,0,0,0.68) 100%);}}
            {grain_css}
            .wrap{{position:relative;z-index:3;height:100%;padding:72px;display:flex;flex-direction:column;justify-content:flex-end;gap:20px;}}
            .search-bar{{background:{accent};color:#FFFFFF;padding:26px 36px;border-radius:20px;font-size:32px;font-weight:600;box-shadow:0 16px 36px rgba(0,0,0,0.25);}}
            .result-box{{background:rgba(20,20,20,0.72);backdrop-filter:blur(12px);border:1px solid rgba(255,255,255,0.18);border-radius:20px;padding:34px 36px;font-size:26px;line-height:1.5;color:#F4F4F5;}}
            .foot{{display:flex;justify-content:space-between;align-items:center;font-size:19px;font-weight:600;opacity:0.9;margin-top:16px;}}
            </style></head><body><div class="bg"></div><div class="scrim"></div><div class="grain"></div>
            <div class="wrap"><div class="search-bar">Q  |  {h_text}</div>
            <div class="result-box">{b_text or 'Solusi arsitektur & interior yang menggabungkan estetika dan efisiensi operasional.'}</div>
            <div class="foot"><span>{brand_badge}</span><span>{s_num}</span></div></div></body></html>"""

        return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
        *{{box-sizing:border-box;margin:0;padding:0;}}
        body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;background:#F3F1EC;color:#141414;}}
        {grain_css}
        .wrap{{position:relative;z-index:2;height:100%;padding:64px;display:flex;flex-direction:column;justify-content:space-between;gap:28px;}}
        .photo{{flex:1.15;border-radius:28px;{photo_css}}}
        .bottom{{display:flex;gap:28px;align-items:stretch;}}
        .accent-card{{flex:1.1;background:{accent};color:#FFFFFF;border-radius:28px;padding:42px;display:flex;flex-direction:column;justify-content:space-between;}}
        .h1{{font-size:46px;font-weight:700;line-height:1.12;letter-spacing:-0.02em;}}
        .cta{{display:inline-block;margin-top:28px;background:#141414;color:#FFFFFF;padding:14px 26px;border-radius:999px;font-size:20px;font-weight:600;width:fit-content;}}
        .info-card{{flex:0.9;background:#FFFFFF;border-radius:28px;padding:40px;display:flex;flex-direction:column;justify-content:space-between;border:1px solid #E5E3DD;}}
        .p{{font-size:26px;line-height:1.48;color:#3F3F46;}}
        .foot{{display:flex;justify-content:space-between;align-items:center;font-size:19px;font-weight:600;color:#52525B;}}
        </style></head><body><div class="grain"></div>
        <div class="wrap"><div class="photo"></div>
        <div class="bottom"><div class="accent-card"><h1 class="h1">{h_text}</h1><span class="cta">Swipe →</span></div>
        <div class="info-card"><p class="p">{b_text or 'Ruang yang bekerja optimal untuk brand Anda.'}</p><div style="font-size:22px;font-weight:700;color:{accent};">Slide {s_num}</div></div></div>
        <div class="foot"><span>{brand_badge}</span><span>{c_text}</span></div></div></body></html>"""

    # 04. DEEP FOREST RESIDENCE
    if style_key == "deep_forest":
        forest, cream = "#112A24", "#F4F1EA"
        v = variant % 3
        if v == 0:
            return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
            *{{box-sizing:border-box;margin:0;padding:0;}}
            body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;background:{forest};}}
            .bg{{position:absolute;inset:0;{photo_css}}}
            {grain_css}
            .card{{position:relative;z-index:3;margin:68px;width:540px;background:{forest};color:{cream};padding:48px;border-radius:28px;box-shadow:0 24px 50px rgba(0,0,0,0.35);}}
            .h1{{font-size:52px;font-weight:600;line-height:1.12;}}
            .p{{margin-top:20px;font-size:24px;line-height:1.5;opacity:0.85;}}
            .foot{{position:absolute;bottom:48px;left:68px;right:68px;z-index:3;display:flex;justify-content:space-between;align-items:center;color:#FFFFFF;font-size:20px;font-weight:600;text-shadow:0 2px 10px rgba(0,0,0,0.6);}}
            </style></head><body><div class="bg"></div><div class="grain"></div>
            <div class="card"><h1 class="h1">{h_text}</h1>{f'<p class="p">{b_text}</p>' if b_text else ''}</div>
            <div class="foot"><span>{brand_badge}</span><span>EDITION {s_num}</span></div></body></html>"""

        if v == 2:
            return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
            *{{box-sizing:border-box;margin:0;padding:0;}}
            body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;background:{cream};color:{forest};}}
            {grain_css}
            .wrap{{position:relative;z-index:2;height:100%;padding:72px;display:flex;flex-direction:column;justify-content:space-between;gap:36px;text-align:center;}}
            .top{{font-size:20px;font-weight:700;letter-spacing:0.12em;text-transform:uppercase;}}
            .h1{{font-size:60px;font-weight:600;line-height:1.12;letter-spacing:-0.02em;max-width:860px;margin:0 auto;}}
            .p{{font-size:26px;line-height:1.48;color:#364F49;max-width:740px;margin:18px auto 0;}}
            .photo{{flex:1;border-radius:28px;{photo_css}}}
            </style></head><body><div class="grain"></div>
            <div class="wrap"><div class="top">{brand_badge}</div>
            <div><h1 class="h1">{h_text}</h1>{f'<p class="p">{b_text}</p>' if b_text else ''}</div>
            <div class="photo"></div></div></body></html>"""

        return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
        *{{box-sizing:border-box;margin:0;padding:0;}}
        body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;background:{forest};color:{cream};}}
        {grain_css}
        .wrap{{position:relative;z-index:2;height:100%;padding:64px;display:flex;flex-direction:column;justify-content:space-between;gap:32px;}}
        .top{{display:flex;justify-content:space-between;align-items:center;font-size:18px;letter-spacing:0.14em;text-transform:uppercase;opacity:0.9;}}
        .pill{{background:{cream};color:{forest};padding:10px 22px;border-radius:999px;font-size:16px;font-weight:700;}}
        .photo{{flex:1;border-radius:26px;{photo_css}}}
        .card{{background:{cream};color:{forest};border-radius:26px;padding:44px 48px;}}
        .h1{{font-size:52px;font-weight:600;line-height:1.14;}}
        .p{{margin-top:18px;font-size:26px;line-height:1.48;color:#364F49;}}
        .foot{{display:flex;justify-content:space-between;align-items:center;font-size:20px;font-weight:600;opacity:0.85;}}
        </style></head><body><div class="grain"></div>
        <div class="wrap"><div class="top"><span>{brand_badge}</span><span class="pill">EDITION {s_num}</span></div>
        <div class="photo"></div><div class="card"><h1 class="h1">{h_text}</h1>{f'<p class="p">{b_text}</p>' if b_text else ''}</div>
        <div class="foot"><span>{c_text}</span><span>ARCHITECTURE & INTERIOR</span></div></div></body></html>"""

    # 05. EDITORIAL SERIF MAGAZINE
    if style_key == "editorial_serif":
        v = variant % 3
        if v == 1:
            return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
            *{{box-sizing:border-box;margin:0;padding:0;}}
            body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;background:#F7F5F0;color:#1C241E;}}
            {grain_css}
            .wrap{{position:relative;z-index:2;height:100%;padding:76px;display:flex;flex-direction:column;justify-content:space-between;text-align:center;gap:32px;}}
            .h1{{font-family:'Playfair Display',serif;font-size:74px;font-weight:400;line-height:1.08;}}
            .h1 em{{font-style:italic;}}
            .p{{margin:20px auto 0;font-size:25px;color:#52525B;max-width:720px;line-height:1.5;}}
            .photo{{flex:1;{photo_css}}}
            .foot{{display:flex;justify-content:space-between;align-items:center;font-size:16px;letter-spacing:0.18em;text-transform:uppercase;color:#71717A;}}
            </style></head><body><div class="grain"></div>
            <div class="wrap"><div><h1 class="h1"><em>{h_text}</em></h1>{f'<p class="p">{b_text}</p>' if b_text else ''}</div>
            <div class="photo"></div><div class="foot"><span>{brand_badge}</span><span>{s_num}</span></div></div></body></html>"""

        if v == 2:
            return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
            *{{box-sizing:border-box;margin:0;padding:0;}}
            body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;background:#232C24;color:#F5F2EB;}}
            {grain_css}
            .wrap{{position:relative;z-index:2;height:100%;padding:80px;display:flex;flex-direction:column;justify-content:space-between;align-items:center;text-align:center;gap:36px;}}
            .h1{{font-family:'Playfair Display',serif;font-size:70px;font-weight:400;line-height:1.1;}}
            .photo{{width:100%;flex:1;{photo_css}}}
            .p{{font-size:25px;font-weight:300;line-height:1.5;max-width:740px;opacity:0.85;}}
            .foot{{font-size:18px;letter-spacing:0.22em;text-transform:uppercase;opacity:0.85;}}
            </style></head><body><div class="grain"></div>
            <div class="wrap"><h1 class="h1">{h_text}</h1><div class="photo"></div>{f'<p class="p">{b_text}</p>' if b_text else ''}<div class="foot">{brand_badge}</div></div></body></html>"""

        return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
        *{{box-sizing:border-box;margin:0;padding:0;}}
        body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;background:#1C241E;color:#F5F2EB;}}
        .bg{{position:absolute;inset:0;{photo_css}}}
        .scrim{{position:absolute;inset:0;background:linear-gradient(180deg,rgba(20,26,22,0.78) 0%,rgba(20,26,22,0.45) 50%,rgba(20,26,22,0.86) 100%);}}
        {grain_css}
        .wrap{{position:relative;z-index:3;height:100%;padding:80px;display:flex;flex-direction:column;justify-content:space-between;text-align:center;}}
        .kicker{{font-size:18px;letter-spacing:0.22em;text-transform:uppercase;opacity:0.85;}}
        .h1{{font-family:'Playfair Display',serif;font-size:84px;font-weight:400;line-height:1.08;}}
        .p{{margin:28px auto 0;font-size:27px;font-weight:300;line-height:1.5;max-width:740px;opacity:0.88;}}
        .circle-arrow{{margin:36px auto 0;width:64px;height:64px;border-radius:50%;border:1.5px solid rgba(245,242,235,0.65);display:flex;align-items:center;justify-content:center;font-size:28px;}}
        .foot{{display:flex;justify-content:space-between;align-items:center;font-size:17px;letter-spacing:0.16em;text-transform:uppercase;opacity:0.8;border-top:1px solid rgba(245,242,235,0.22);padding-top:22px;}}
        </style></head><body><div class="bg"></div><div class="scrim"></div><div class="grain"></div>
        <div class="wrap"><div class="kicker">FEATURE {s_num}</div>
        <div><h1 class="h1"><em>{h_text}</em></h1>{f'<p class="p">{b_text}</p>' if b_text else ''}<div class="circle-arrow">→</div></div>
        <div class="foot"><span>SAVE</span><span>{brand_badge}</span><span>SHARE</span></div></div></body></html>"""

    # 06. QUIET LUXURY ARCH (6 Layout Adaptif)
    v = variant % 6
    if v == 0:
        return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
        *{{box-sizing:border-box;margin:0;padding:0;}}
        body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;background:#1A1816;color:#F5F4F0;}}
        .bg{{position:absolute;inset:0;{photo_css}}}
        .scrim{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(18,16,14,0.82) 0%,rgba(18,16,14,0.42) 52%,rgba(18,16,14,0.08) 100%);}}
        {grain_css}
        .wrap{{position:relative;z-index:3;height:100%;padding:76px;display:flex;flex-direction:column;justify-content:space-between;}}
        .brand{{font-size:20px;letter-spacing:0.28em;text-transform:uppercase;opacity:0.9;}}
        .mid{{max-width:660px;}}
        .h1{{font-family:'Playfair Display',serif;font-size:78px;font-weight:400;line-height:1.1;}}
        .line{{width:44px;height:1.5px;background:rgba(245,244,240,0.65);margin:32px 0 24px 0;}}
        .sub{{font-size:20px;letter-spacing:0.18em;text-transform:uppercase;opacity:0.82;}}
        .foot{{display:flex;align-items:center;gap:20px;}}
        .circle{{width:56px;height:56px;border-radius:50%;border:1.5px solid rgba(245,244,240,0.75);display:flex;align-items:center;justify-content:center;font-size:22px;}}
        .ftxt{{font-size:22px;font-weight:300;opacity:0.85;max-width:340px;line-height:1.35;}}
        </style></head><body><div class="bg"></div><div class="scrim"></div><div class="grain"></div>
        <div class="wrap"><div class="brand">{brand_badge}</div>
        <div class="mid"><h1 class="h1">{h_text}</h1><div class="line"></div><div class="sub">{b_text or 'INTELLIGENT ARCHITECTURE'}</div></div>
        <div class="foot"><div class="circle">{num_int}</div><div class="ftxt">Rethinking what matters</div></div></div></body></html>"""

    if v == 1:
        return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
        *{{box-sizing:border-box;margin:0;padding:0;}}
        body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;background:#F5F4F0;color:#1C1C1C;}}
        {grain_css}
        .wrap{{position:relative;z-index:2;height:100%;padding:84px 76px 0 76px;display:flex;flex-direction:column;justify-content:space-between;align-items:center;text-align:center;}}
        .h1{{font-family:'Playfair Display',serif;font-size:74px;font-weight:400;line-height:1.1;max-width:820px;}}
        .vline{{width:1.5px;height:44px;background:#A1A1AA;margin:28px auto;}}
        .p{{font-size:26px;font-weight:300;line-height:1.55;color:#52525B;max-width:720px;}}
        .arch{{width:100%;height:560px;margin-top:44px;border-radius:460px 460px 0 0;{photo_css} position:relative;}}
        .badge{{position:absolute;bottom:34px;left:50%;transform:translateX(-50%);width:56px;height:56px;border-radius:50%;border:1.5px solid rgba(255,255,255,0.8);background:rgba(18,18,18,0.35);color:#FFFFFF;display:flex;align-items:center;justify-content:center;font-size:22px;}}
        </style></head><body><div class="grain"></div>
        <div class="wrap"><div><h1 class="h1">{h_text}</h1><div class="vline"></div>
        <p class="p">{b_text or 'Kemewahan sejati bukan soal berlebihan, melainkan ruang yang cerdas dan tenang.'}</p></div>
        <div class="arch"><div class="badge">{num_int}</div></div></div></body></html>"""

    if v == 2:
        return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
        *{{box-sizing:border-box;margin:0;padding:0;}}
        body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;background:#E9EEF2;color:#1F2937;display:flex;}}
        {grain_css}
        .left{{width:54%;height:100%;{photo_css}}}
        .right{{width:46%;height:100%;padding:84px 56px;display:flex;flex-direction:column;justify-content:space-between;z-index:2;}}
        .h1{{font-family:'Playfair Display',serif;font-size:58px;font-weight:400;line-height:1.12;color:#111827;}}
        .line{{width:44px;height:1.5px;background:#64748B;margin:28px 0;}}
        .p{{font-size:25px;font-weight:300;line-height:1.6;color:#334155;}}
        .circle{{align-self:flex-end;width:56px;height:56px;border-radius:50%;border:1.5px solid #64748B;display:flex;align-items:center;justify-content:center;font-size:22px;color:#334155;}}
        </style></head><body><div class="grain"></div>
        <div class="left"></div>
        <div class="right"><div style="margin-top:80px;"><h1 class="h1">{h_text}</h1><div class="line"></div><p class="p">{b_text}</p></div>
        <div class="circle">{num_int}</div></div></body></html>"""

    if v == 3:
        raw_lines = [ln.strip() for ln in (body or "").replace(". ", ".\n").split("\n") if ln.strip()]
        if not raw_lines:
            raw_lines = ["Material berkelanjutan & tahan lama", "Efisiensi energi & pencahayaan alami", "Tata ruang yang mendukung kenyamanan"]
        rows_html = "".join(
            f'<div class="row"><div class="dot">0{i+1}</div><div class="rtxt">{html.escape(ln)}</div></div>'
            for i, ln in enumerate(raw_lines[:4])
        )
        return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
        *{{box-sizing:border-box;margin:0;padding:0;}}
        body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;background:#F5F4F0;color:#1C1C1C;}}
        {grain_css}
        .wrap{{position:relative;z-index:2;height:100%;padding:84px;display:flex;flex-direction:column;justify-content:space-between;}}
        .h1{{font-family:'Playfair Display',serif;font-size:70px;font-weight:400;line-height:1.1;max-width:780px;}}
        .list{{display:flex;flex-direction:column;gap:34px;margin:40px 0;}}
        .row{{display:flex;align-items:center;gap:28px;padding-bottom:28px;border-bottom:1px solid #E4E2DC;}}
        .dot{{width:64px;height:64px;border-radius:50%;border:1.5px solid #A1A1AA;display:flex;align-items:center;justify-content:center;font-size:20px;color:#52525B;flex-shrink:0;}}
        .rtxt{{font-size:28px;font-weight:300;line-height:1.45;color:#27272A;}}
        .circle{{width:56px;height:56px;border-radius:50%;border:1.5px solid #A1A1AA;display:flex;align-items:center;justify-content:center;font-size:22px;color:#52525B;}}
        </style></head><body><div class="grain"></div>
        <div class="wrap"><h1 class="h1">{h_text}</h1><div class="list">{rows_html}</div><div class="circle">{num_int}</div></div></body></html>"""

    if v == 4:
        return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
        *{{box-sizing:border-box;margin:0;padding:0;}}
        body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;background:#141311;color:#F5F4F0;}}
        .bg{{position:absolute;inset:0;{photo_css}}}
        .scrim{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(14,13,11,0.88) 0%,rgba(14,13,11,0.45) 55%,rgba(14,13,11,0.18) 100%);}}
        {grain_css}
        .wrap{{position:relative;z-index:3;height:100%;padding:84px;display:flex;flex-direction:column;justify-content:space-between;}}
        .mid{{margin:auto 0;max-width:560px;}}
        .h1{{font-family:'Playfair Display',serif;font-size:70px;font-weight:400;line-height:1.12;}}
        .line{{width:44px;height:1.5px;background:rgba(245,244,240,0.55);margin:32px 0;}}
        .p{{font-size:26px;font-weight:300;line-height:1.55;opacity:0.85;}}
        .circle{{align-self:center;width:56px;height:56px;border-radius:50%;border:1.5px solid rgba(245,244,240,0.7);display:flex;align-items:center;justify-content:center;font-size:22px;}}
        </style></head><body><div class="bg"></div><div class="scrim"></div><div class="grain"></div>
        <div class="wrap"><div></div><div class="mid"><h1 class="h1">{h_text}</h1><div class="line"></div><p class="p">{b_text}</p></div>
        <div class="circle">{num_int}</div></div></body></html>"""

    return f"""<!DOCTYPE html><html><head><meta charset="utf-8">{fonts}<style>
    *{{box-sizing:border-box;margin:0;padding:0;}}
    body{{width:{width}px;height:{height}px;overflow:hidden;position:relative;font-family:'Inter',sans-serif;background:#F5F4F0;color:#1C1C1C;}}
    {grain_css}
    .corner-photo{{position:absolute;right:0;bottom:0;width:540px;height:660px;border-radius:420px 0 0 0;{photo_css} z-index:1;}}
    .wrap{{position:relative;z-index:2;height:100%;padding:84px;display:flex;flex-direction:column;justify-content:space-between;}}
    .top{{max-width:620px;}}
    .h1{{font-family:'Playfair Display',serif;font-size:74px;font-weight:400;line-height:1.1;}}
    .line{{width:44px;height:1.5px;background:#A1A1AA;margin:34px 0;}}
    .p{{font-size:26px;font-weight:300;line-height:1.6;color:#52525B;max-width:440px;}}
    .foot{{display:flex;justify-content:space-between;align-items:center;}}
    .brand{{font-size:22px;letter-spacing:0.28em;text-transform:uppercase;color:#27272A;}}
    .circle{{width:56px;height:56px;border-radius:50%;border:1.5px solid rgba(255,255,255,0.85);background:rgba(18,18,18,0.35);color:#FFFFFF;display:flex;align-items:center;justify-content:center;font-size:22px;}}
    </style></head><body><div class="corner-photo"></div><div class="grain"></div>
    <div class="wrap"><div class="top"><h1 class="h1">{h_text}</h1><div class="line"></div><p class="p">{b_text}</p></div>
    <div class="foot"><div class="brand">{brand_badge}</div><div class="circle">{num_int}</div></div></div></body></html>"""


def _render_html_list_to_pngs(html_pages: list[str], output_paths: list[Path], width: int, height: int) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        for html_str, out_path in zip(html_pages, output_paths):
            out_path.parent.mkdir(parents=True, exist_ok=True)
            page.set_content(html_str, wait_until="networkidle")
            page.screenshot(path=str(out_path), type="png")
        browser.close()


def ensure_style_previews(brand_kit: dict | None = None) -> dict[str, Path]:
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    bk = brand_kit or {"primary_color": "#141414", "secondary_color": "#E6E3DC", "accent_color": "#EA580C"}

    missing_html, missing_paths = [], []
    result = {}

    for key in STYLE_PRESETS:
        p = PREVIEW_DIR / f"{key}.png"
        result[key] = p
        if not p.exists():
            missing_html.append(
                _build_style_html(
                    style_key=key,
                    client_name="PM MEDIA",
                    headline="Arsitektur Performa.",
                    body="Strategi ruang yang mengubah estetika menjadi keunggulan bisnis.",
                    brand_kit=bk,
                    width=1080,
                    height=1350,
                    slide_num="01",
                    is_cover=False,
                    variant=1,
                )
            )
            missing_paths.append(p)

    if missing_html:
        _render_html_list_to_pngs(missing_html, missing_paths, 1080, 1350)

    return result


def render_single_image(
    client_name: str,
    headline: str,
    body: str,
    style_key: str,
    fmt: str,
    brand_kit: dict,
    output_path: Path,
    bg_image_path: str | None = None,
    is_cover: bool = False,
    variant: int = 0,
) -> Path:
    width, height = FORMAT_SIZES.get(fmt, (1080, 1350))
    bg_uri = _img_to_data_uri(bg_image_path)
    html_str = _build_style_html(
        style_key=style_key,
        client_name=client_name,
        headline=headline,
        body=body,
        brand_kit=brand_kit,
        width=width,
        height=height,
        slide_num="01",
        bg_uri=bg_uri,
        is_cover=is_cover,
        variant=variant,
    )
    _render_html_list_to_pngs([html_str], [output_path], width, height)
    return output_path


def render_carousel_zip(
    client_name: str,
    slides: list[dict],
    style_key: str,
    fmt: str,
    brand_kit: dict,
    zip_output_path: Path,
    asset_paths: list[str] | None = None,
) -> tuple[Path, Path]:
    width, height = FORMAT_SIZES.get(fmt, (1080, 1350))
    asset_paths = asset_paths or []
    slide_dir = zip_output_path.parent / zip_output_path.stem
    slide_dir.mkdir(parents=True, exist_ok=True)

    html_pages, png_paths = [], []
    for idx, sl in enumerate(slides):
        bg_uri = _img_to_data_uri(asset_paths[idx]) if idx < len(asset_paths) else ""
        slide_num = f"{idx + 1:02d}"
        html_pages.append(
            _build_style_html(
                style_key=style_key,
                client_name=client_name,
                headline=sl.get("headline", ""),
                body=sl.get("body", ""),
                brand_kit=brand_kit,
                width=width,
                height=height,
                slide_num=slide_num,
                bg_uri=bg_uri,
                is_cover=(idx == 0),
                variant=idx,
            )
        )
        png_paths.append(slide_dir / f"slide_{slide_num}.png")

    _render_html_list_to_pngs(html_pages, png_paths, width, height)

    with zipfile.ZipFile(zip_output_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in png_paths:
            zf.write(p, arcname=p.name)

    return zip_output_path, png_paths[0]