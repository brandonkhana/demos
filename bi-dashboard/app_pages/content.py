import copy
import urllib.parse
from pathlib import Path
import streamlit as st

from utils.data import fetch_active_clients
from utils.content_store import (
    DEFAULT_SCENES,
    generate_auto_filename,
    get_client_dirs,
    load_workspace,
    now_label,
    save_render_json,
    save_uploaded_file,
    save_workspace,
)
from utils.image_gen import STYLE_PRESETS, ensure_style_previews, render_carousel_zip, render_single_image

STATUS_COLORS = {
    "Draft": ("#F3F4F6", "#374151"),
    "Rendering": ("#FEF3C7", "#92400E"),
    "Need Review": ("#DBEAFE", "#1E40AF"),
    "Ready to Post": ("#DCFCE7", "#166534"),
    "Posted": ("#EDE9FE", "#5B21B6"),
}

st.markdown(
    """
    <style>
    .folder-card {
        border-radius: 14px;
        padding: 18px;
        border: 1px solid #E5E7EB;
        background: #FFFFFF;
    }
    .folder-card-dark {
        border-radius: 14px;
        padding: 18px;
        background: linear-gradient(135deg, #1E1B4B 0%, #312E81 100%);
        color: #FFFFFF;
    }
    .folder-title { font-size: 15px; font-weight: 700; margin-bottom: 4px; }
    .folder-meta { font-size: 12px; opacity: 0.78; }
    .status-pill {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 11px;
        font-weight: 600;
    }
    .format-badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 11px;
        font-weight: 700;
        background: #111827;
        color: #FFFFFF;
        margin-right: 6px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# 1. SIDEBAR: WORKSPACE SWITCHER + NAVIGASI LINEAR
# ---------------------------------------------------------
clients = fetch_active_clients() or ["PM Media", "DAB Architecture", "RDMA Design"]

with st.sidebar:
    st.markdown("### Workspace")
    selected_client = st.selectbox(
        "Client / Brand Aktif",
        options=clients,
        key="content_workspace_client",
        help="Semua Brand Kit, Raw Assets, Draft, dan Final Library otomatis terfilter ke klien ini.",
    )
    st.divider()
    section = st.radio(
        "Alur Kerja Konten",
        options=[
            "Overview / Content Board",
            "Creative Studio",
            "Brand Kit & Raw Assets",
            "Final Library",
        ],
        key="content_nav_section",
    )

workspace = load_workspace(selected_client)
brand = workspace["brand_kit"]
items = workspace["items"]
raw_assets = workspace["raw_assets"]

st.caption(f"Content Hub / **{selected_client}** / {section}")
st.title(section)

# ---------------------------------------------------------
# 4 FOLDER CARDS VISUAL
# ---------------------------------------------------------
draft_count = sum(1 for i in items if i["status"] in ("Draft", "Rendering", "Need Review"))
final_count = sum(1 for i in items if i["status"] in ("Ready to Post", "Posted"))

fc1, fc2, fc3, fc4 = st.columns(4)
with fc1:
    st.markdown(
        f"""<div class="folder-card-dark">
            <div class="folder-title">01. Brand Kit</div>
            <div class="folder-meta">{brand.get('primary_color')} • {brand.get('heading_font')}</div>
        </div>""",
        unsafe_allow_html=True,
    )
with fc2:
    st.markdown(
        f"""<div class="folder-card">
            <div class="folder-title">02. Raw Assets</div>
            <div class="folder-meta">{len(raw_assets)} file bahan mentah</div>
        </div>""",
        unsafe_allow_html=True,
    )
with fc3:
    st.markdown(
        f"""<div class="folder-card">
            <div class="folder-title">03. Work in Progress</div>
            <div class="folder-meta">{draft_count} project aktif</div>
        </div>""",
        unsafe_allow_html=True,
    )
with fc4:
    st.markdown(
        f"""<div class="folder-card">
            <div class="folder-title">04. Final Ready</div>
            <div class="folder-meta">{final_count} konten siap posting</div>
        </div>""",
        unsafe_allow_html=True,
    )

st.write("")


def render_style_picker(state_key: str) -> str:
    previews = ensure_style_previews(brand)
    if state_key not in st.session_state:
        st.session_state[state_key] = "diagonal_split"

    st.markdown("**Pilih Style Visual (Klik Preview)**")
    cols = st.columns(3)
    for idx, (s_key, meta) in enumerate(STYLE_PRESETS.items()):
        selected = st.session_state[state_key] == s_key
        with cols[idx % 3]:
            with st.container(border=True):
                if previews[s_key].exists():
                    st.image(str(previews[s_key]), use_container_width=True)
                st.caption(f"**{meta['name']}** — {meta['desc']}")
                if st.button(
                    "Terpilih" if selected else "Pilih Style",
                    key=f"pick_{state_key}_{s_key}",
                    type="primary" if selected else "secondary",
                    use_container_width=True,
                ):
                    st.session_state[state_key] = s_key
                    st.rerun()
    return st.session_state[state_key]


# =========================================================
# SECTION 1: OVERVIEW / CONTENT BOARD
# =========================================================
if section == "Overview / Content Board":
    view_mode = st.segmented_control(
        "Tampilan",
        options=["Kanban Board", "IG Grid Preview"],
        default="Kanban Board",
    )

    if not items:
        st.info(f"Belum ada konten untuk **{selected_client}**. Masuk ke **Creative Studio** di sidebar untuk mulai generate.")
    elif view_mode == "Kanban Board":
        statuses = ["Draft", "Rendering", "Need Review", "Ready to Post", "Posted"]
        cols = st.columns(len(statuses))
        for col, status in zip(cols, statuses):
            bg, fg = STATUS_COLORS[status]
            col_items = [i for i in items if i["status"] == status]
            with col:
                st.markdown(
                    f'<span class="status-pill" style="background:{bg};color:{fg};">{status} ({len(col_items)})</span>',
                    unsafe_allow_html=True,
                )
                st.write("")
                for item in col_items:
                    with st.container(border=True):
                        st.markdown(
                            f'<span class="format-badge">{item["format"]}</span> **{item["title"]}**',
                            unsafe_allow_html=True,
                        )
                        st.caption(f"`{item['filename']}`")
                        st.caption(f"Update: {item['updated_at']}")
                        new_status = st.selectbox(
                            "Pindah status",
                            options=statuses,
                            index=statuses.index(item["status"]),
                            key=f"status_{item['id']}",
                            label_visibility="collapsed",
                        )
                        if new_status != item["status"]:
                            item["status"] = new_status
                            item["updated_at"] = now_label()
                            save_workspace(selected_client, workspace)
                            st.rerun()
    else:
        st.caption("Preview estetika 3-kolom Instagram Feed (urutan terbaru di atas).")
        grid_cols = st.columns(3)
        for idx, item in enumerate(reversed(items)):
            with grid_cols[idx % 3]:
                with st.container(border=True):
                    bg, fg = STATUS_COLORS[item["status"]]
                    if item.get("preview_path") and Path(item["preview_path"]).exists():
                        st.image(item["preview_path"], use_container_width=True)
                    else:
                        st.markdown(
                            f"""<div style="height:180px;border-radius:8px;background:{brand['primary_color']};color:{brand['secondary_color']};
                            display:flex;flex-direction:column;justify-content:center;align-items:center;padding:16px;text-align:center;">
                            <div style="font-size:11px;letter-spacing:1.5px;opacity:0.7;">{item['type'].upper()} • {item['format']}</div>
                            <div style="font-size:15px;font-weight:700;margin-top:8px;">{item['title']}</div>
                            </div>""",
                            unsafe_allow_html=True,
                        )
                    st.markdown(
                        f'<div style="margin-top:8px;"><span class="status-pill" style="background:{bg};color:{fg};">{item["status"]}</span></div>',
                        unsafe_allow_html=True,
                    )
                    st.caption(item["filename"])


# =========================================================
# SECTION 2: CREATIVE STUDIO
# =========================================================
elif section == "Creative Studio":
    tab_img, tab_car, tab_vid = st.tabs(["Single Image", "Carousel Builder", "Video Studio (Per-Part)"])

    # --- TAB A: SINGLE IMAGE ---
    with tab_img:
        st.caption(f"Warna ({brand['primary_color']} / {brand['secondary_color']}) & font ({brand['heading_font']}) otomatis ditarik dari Brand Kit.")
        img_style_key = render_style_picker("single_img_style")
        st.divider()

        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**1. Pengaturan & Foto**")
            img_format = st.selectbox("Format", ["4:5", "1:1", "9:16"])
            img_variant = st.selectbox("Variasi Layout", [0, 1, 2, 3, 4, 5], format_func=lambda x: f"Variasi {x + 1}")
            img_upload = st.file_uploader("Upload Foto Proyek / Background", type=["png", "jpg", "jpeg"], key="single_img_up")
        with c2:
            st.markdown("**2. Isi Teks & Generate**")
            img_title = st.text_input("Judul Singkat (auto-naming)", placeholder="Misal: Arsitektur Performa")
            img_headline = st.text_input("Headline Utama", placeholder="Arsitektur bukan cuma soal bangunan.")
            img_body = st.text_area("Sub-teks / Body di Gambar", height=90, placeholder="Strategi ruang yang meningkatkan nilai bisnis dan pengalaman pengunjung.")

        if st.button("Generate Single Image", type="primary", use_container_width=True):
            if not img_title.strip():
                st.warning("Isi Judul Singkat dulu ya.")
            else:
                with st.spinner("Rendering PNG dengan Playwright..."):
                    fname = generate_auto_filename(selected_client, "Feed", img_title, "png", items)
                    raw_bg = save_uploaded_file(selected_client, "raw_assets", img_upload) if img_upload else None
                    out_path = get_client_dirs(selected_client)["final_ready"] / fname
                    render_single_image(
                        client_name=selected_client,
                        headline=img_headline or img_title,
                        body=img_body,
                        style_key=img_style_key,
                        fmt=img_format,
                        brand_kit=brand,
                        output_path=out_path,
                        bg_image_path=raw_bg,
                        is_cover=(img_variant == 0),
                        variant=img_variant,
                    )
                    items.append({
                        "id": f"item_{len(items)+1}_{now_label()}",
                        "title": img_title.strip(),
                        "type": "Single Image",
                        "preset": STYLE_PRESETS[img_style_key]["name"],
                        "format": img_format,
                        "filename": fname,
                        "headline": img_headline,
                        "caption": img_body,
                        "preview_path": str(out_path),
                        "file_path": str(out_path),
                        "status": "Ready to Post",
                        "updated_at": now_label(),
                    })
                    save_workspace(selected_client, workspace)
                st.success(f"Selesai! Disimpan sebagai `{fname}`.")
                st.image(str(out_path), width=360)
                st.download_button("Download PNG", data=out_path.read_bytes(), file_name=fname, mime="image/png")

    # --- TAB B: CAROUSEL BUILDER ---
    with tab_car:
        st.markdown("#### Step 1 — Pilih Style & Setup Carousel")
        car_style_key = render_style_picker("carousel_style")
        st.divider()

        cc1, cc2 = st.columns(2)
        with cc1:
            car_title = st.text_input("Judul Carousel", value="Arsitektur Performa", key="car_title")
        with cc2:
            car_format = st.selectbox("Format Slide", ["4:5", "1:1"], key="car_fmt")

        st.markdown("#### Step 2 — Edit Isi Per-Slide")
        slide_key = f"carousel_slides_{selected_client}"
        if slide_key not in st.session_state:
            st.session_state[slide_key] = [
                {"role": "Cover / Hook", "headline": "Kami tidak percaya arsitektur cuma soal bangunan.", "body": ""},
                {"role": "Slide Isi", "headline": "Arsitektur Performa.", "body": "Strategi yang mengubah ruang menjadi keunggulan kompetitif bisnis Anda."},
                {"role": "Slide Isi", "headline": "Ini tentang bisnis.", "body": "Ruang yang memperkuat brand, menarik klien, dan mendorong konversi."},
                {"role": "CTA Penutup", "headline": "Ini tentang hasil.", "body": "Arsitektur yang memberi nilai sebelum, selama, dan setelah proyek selesai."},
            ]

        slides = st.session_state[slide_key]
        for idx, sl in enumerate(slides):
            with st.container(border=True):
                sh1, sh2 = st.columns([3, 1])
                sh1.markdown(f"**Slide {idx + 1:02d} — {sl['role']}**")
                if len(slides) > 2 and sh2.button("Hapus", key=f"del_sl_{selected_client}_{idx}", use_container_width=True):
                    slides.pop(idx)
                    st.rerun()

                sl["headline"] = st.text_input("Headline Slide", value=sl["headline"], key=f"sl_head_{selected_client}_{idx}")
                sl["body"] = st.text_area("Body / Poin", value=sl["body"], height=68, key=f"sl_body_{selected_client}_{idx}")

        car_photos = st.file_uploader("Upload Foto Proyek (urut sesuai slide 01, 02, 03...)", type=["png", "jpg", "jpeg"], accept_multiple_files=True, key="car_photos")

        bc_add, bc_gen = st.columns([1, 2])
        if bc_add.button("+ Tambah Slide", use_container_width=True):
            slides.insert(max(len(slides) - 1, 1), {"role": "Slide Isi", "headline": "", "body": ""})
            st.rerun()

        if bc_gen.button("Generate Carousel (.ZIP)", type="primary", use_container_width=True):
            if not car_title.strip():
                st.warning("Isi Judul Carousel dulu ya.")
            else:
                with st.spinner(f"Rendering {len(slides)} slides Carousel..."):
                    fname = generate_auto_filename(selected_client, "Carousel", car_title, "zip", items)
                    saved_paths = [save_uploaded_file(selected_client, "raw_assets", f) for f in (car_photos or [])]
                    zip_out = get_client_dirs(selected_client)["final_ready"] / fname
                    zip_path, cover_png = render_carousel_zip(
                        client_name=selected_client,
                        slides=slides,
                        style_key=car_style_key,
                        fmt=car_format,
                        brand_kit=brand,
                        zip_output_path=zip_out,
                        asset_paths=saved_paths,
                    )
                    car_payload = {
                        "client": selected_client,
                        "output_filename": fname,
                        "template": STYLE_PRESETS[car_style_key]["name"],
                        "format": car_format,
                        "brand_kit": brand,
                        "slides": slides,
                        "assets": saved_paths,
                    }
                    json_path = save_render_json(selected_client, Path(fname).stem, car_payload)
                    items.append({
                        "id": f"car_{len(items)+1}_{now_label()}",
                        "title": car_title.strip(),
                        "type": f"Carousel ({len(slides)} Slides)",
                        "preset": STYLE_PRESETS[car_style_key]["name"],
                        "format": car_format,
                        "filename": fname,
                        "caption": "\n\n".join(f"{s['headline']}\n{s['body']}" for s in slides if s["headline"]),
                        "preview_path": str(cover_png),
                        "file_path": str(zip_path),
                        "config_json_path": json_path,
                        "status": "Ready to Post",
                        "updated_at": now_label(),
                    })
                    save_workspace(selected_client, workspace)
                st.success(f"Carousel `{fname}` ({len(slides)} slides) siap!")
                st.image(str(cover_png), caption="Preview Cover (Slide 01)", width=360)
                st.download_button("Download Semua Slide (.ZIP)", data=zip_path.read_bytes(), file_name=fname, mime="application/zip")

    # --- TAB C: VIDEO STUDIO (SCENE-BASED CARDS) ---
    with tab_vid:
        st.markdown("#### Step 1 — Setup Awal")
        v1, v2, v3 = st.columns(3)
        with v1:
            vid_title = st.text_input("Judul Video", value="Edukasi Desain Komersial", key="vid_title")
            vid_file = st.file_uploader("Upload Raw Video / VO", type=["mp4", "mov", "mp3", "wav"], key="vid_raw_up")
        with v2:
            base_template = st.selectbox("Base Template", ["TH1 — Talking Head", "MO1 — Full Motion", "ES1 — Slow Editorial"])
            caption_style = st.selectbox("Style Caption", ["Low Clean (<5 kata/baris)", "Bold Highlight", "Editorial Minimal"])
        with v3:
            color_mood = st.selectbox("Color Mood", ["Editorial 35mm Grain", "Warm Natural", "Deep Charcoal"])
            bgm_track = st.selectbox("Musik Latar", ["Non-Corporate Indie Lo-Fi", "Minimal Piano Pulse", "Ambient Architectural"])

        st.divider()
        st.markdown("#### Step 2 & 3 — Scene-Based Cards (Edit Per-Part)")
        scene_key = f"scenes_{selected_client}"
        if scene_key not in st.session_state:
            st.session_state[scene_key] = copy.deepcopy(DEFAULT_SCENES)

        scenes = st.session_state[scene_key]
        for idx, sc in enumerate(scenes):
            with st.container(border=True):
                h_col, t_col = st.columns([3, 1])
                h_col.markdown(f"**{sc['label']}**")
                t_col.caption(f"⏱ {sc['start']} – {sc['end']}")

                sc["caption"] = st.text_input("Teks / Caption", value=sc["caption"], key=f"sc_cap_{selected_client}_{idx}")
                c_style, c_trans, c_sfx = st.columns(3)
                style_opts = ["Talking Head Normal", "B-Roll + Grid", "Text-Only Gradient", "Subject Mask + Custom BG"]
                trans_opts = ["Light Leak", "Glare Shake", "Wipe Clean", "Paper Crumble"]
                sfx_opts = ["Whoosh Soft", "Pop Subtle", "Chime Minimal", "None"]

                sc["visual_style"] = c_style.selectbox(
                    "Visual Style", style_opts,
                    index=style_opts.index(sc["visual_style"]) if sc["visual_style"] in style_opts else 0,
                    key=f"sc_style_{selected_client}_{idx}",
                )
                sc["transition"] = c_trans.selectbox(
                    "Transisi", trans_opts,
                    index=trans_opts.index(sc["transition"]) if sc["transition"] in trans_opts else 0,
                    key=f"sc_trans_{selected_client}_{idx}",
                )
                sc["sfx"] = c_sfx.selectbox(
                    "SFX", sfx_opts,
                    index=sfx_opts.index(sc["sfx"]) if sc["sfx"] in sfx_opts else 0,
                    key=f"sc_sfx_{selected_client}_{idx}",
                )

        b_add, b_render = st.columns([1, 2])
        if b_add.button("+ Tambah Scene", use_container_width=True):
            n = len(scenes) + 1
            scenes.append({
                "scene_id": n,
                "label": f"Scene {n}: Poin {n-1}",
                "start": f"00:{(n-1)*5:02d}",
                "end": f"00:{n*5:02d}",
                "caption": "",
                "visual_style": "B-Roll + Grid",
                "transition": "Light Leak",
                "sfx": "Whoosh Soft",
            })
            st.rerun()

        if b_render.button("Apply & Render (Generate JSON Config)", type="primary", use_container_width=True):
            fname = generate_auto_filename(selected_client, "Reels", vid_title, "mp4", items)
            raw_path = save_uploaded_file(selected_client, "raw_assets", vid_file) if vid_file else ""
            render_payload = {
                "client": selected_client,
                "output_filename": fname,
                "base_template": base_template,
                "style": {"caption": caption_style, "mood": color_mood, "music": bgm_track},
                "brand_kit": brand,
                "raw_source": raw_path,
                "scenes": scenes,
            }
            json_path = save_render_json(selected_client, Path(fname).stem, render_payload)
            items.append({
                "id": f"vid_{len(items)+1}_{now_label()}",
                "title": vid_title.strip(),
                "type": "Reels Video",
                "preset": base_template,
                "format": "9:16",
                "filename": fname,
                "caption": "\n".join(s["caption"] for s in scenes if s["caption"]),
                "config_json_path": json_path,
                "status": "Rendering",
                "updated_at": now_label(),
            })
            save_workspace(selected_client, workspace)
            st.progress(65, text=f"Sedang render 65% (`{fname}`) — kamu boleh tutup halaman ini, nanti hasilnya muncul di Final Library.")
            with st.expander("Lihat JSON Config untuk Remotion / FFmpeg"):
                st.json(render_payload)


# =========================================================
# SECTION 3: BRAND KIT & RAW ASSETS
# =========================================================
elif section == "Brand Kit & Raw Assets":
    t_brand, t_raw = st.tabs(["01. Brand Kit", "02. Raw Assets"])

    with t_brand:
        bc1, bc2 = st.columns(2)
        with bc1:
            brand["primary_color"] = st.color_picker("Warna Utama", value=brand.get("primary_color", "#121212"))
            brand["secondary_color"] = st.color_picker("Warna Background / Sekunder", value=brand.get("secondary_color", "#E6E3DC"))
            brand["accent_color"] = st.color_picker("Warna Aksen", value=brand.get("accent_color", "#4F46E5"))
        with bc2:
            brand["heading_font"] = st.text_input("Font Heading", value=brand.get("heading_font", "Inter"))
            brand["body_font"] = st.text_input("Font Body", value=brand.get("body_font", "Inter"))
            brand["tone_of_voice"] = st.text_area("Tone of Voice", value=brand.get("tone_of_voice", ""), height=80)

        st.divider()
        lc1, lc2 = st.columns([2, 1])
        logo_up = lc1.file_uploader(
            "Upload Logo Klien (PNG transparan / SVG)",
            type=["png", "svg", "jpg", "jpeg"],
            key=f"logo_up_{selected_client}",
        )
        if logo_up:
            logo_path = save_uploaded_file(selected_client, "brand_kit", logo_up, f"logo{Path(logo_up.name).suffix.lower()}")
            brand["logo_path"] = logo_path
            save_workspace(selected_client, workspace)
            st.success("Logo berhasil disimpan ke Brand Kit.")

        if brand.get("logo_path") and Path(brand["logo_path"]).exists():
            lc2.image(brand["logo_path"], caption="Logo Aktif", width=140)

        if st.button("Simpan Brand Kit", type="primary"):
            save_workspace(selected_client, workspace)
            st.success(f"Brand Kit **{selected_client}** tersimpan.")

    with t_raw:
        r1, r2 = st.columns([2, 1])
        up_raw = r1.file_uploader("Upload Raw Assets (Foto / Video / VO)", accept_multiple_files=True)
        raw_tag = r2.selectbox("Tag Kategori", ["interior", "exterior", "talking-head", "b-roll", "voiceover"])
        if st.button("Simpan ke 02. Raw Assets") and up_raw:
            for f in up_raw:
                saved = save_uploaded_file(selected_client, "raw_assets", f)
                raw_assets.append({"name": f.name, "tag": raw_tag, "path": saved, "uploaded_at": now_label()})
            save_workspace(selected_client, workspace)
            st.success(f"{len(up_raw)} file masuk ke Raw Assets.")
            st.rerun()

        if raw_assets:
            filter_tag = st.selectbox("Filter Tag", ["Semua"] + sorted({a["tag"] for a in raw_assets}))
            shown = [a for a in raw_assets if filter_tag == "Semua" or a["tag"] == filter_tag]
            cols = st.columns(4)
            for idx, asset in enumerate(shown):
                with cols[idx % 4]:
                    with st.container(border=True):
                        p = Path(asset["path"])
                        if p.exists() and p.suffix.lower() in (".png", ".jpg", ".jpeg"):
                            st.image(str(p), use_container_width=True)
                        st.markdown(f"**{asset['name']}**")
                        st.caption(f"#{asset['tag']} • {asset['uploaded_at']}")


# =========================================================
# SECTION 4: FINAL LIBRARY
# =========================================================
elif section == "Final Library":
    finals = [i for i in items if i["status"] in ("Ready to Post", "Posted", "Need Review", "Rendering")]
    if not finals:
        st.info("Belum ada file di Final Library. Generate konten dulu di **Creative Studio**.")
    else:
        fmt_filter = st.segmented_control("Filter Format", ["Semua", "9:16", "4:5", "1:1"], default="Semua")
        filtered = [i for i in finals if fmt_filter == "Semua" or i["format"] == fmt_filter]

        cols = st.columns(3)
        for idx, item in enumerate(reversed(filtered)):
            with cols[idx % 3]:
                with st.container(border=True):
                    bg, fg = STATUS_COLORS[item["status"]]
                    st.markdown(
                        f'<span class="format-badge">{item["format"]}</span>'
                        f'<span class="status-pill" style="background:{bg};color:{fg};">{item["status"]}</span>',
                        unsafe_allow_html=True,
                    )
                    if item.get("preview_path") and Path(item["preview_path"]).exists():
                        st.image(item["preview_path"], use_container_width=True)
                    st.markdown(f"**{item['title']}**")
                    st.caption(f"`{item['filename']}`")

                    if item.get("file_path") and Path(item["file_path"]).exists():
                        fp = Path(item["file_path"])
                        mime = "application/zip" if fp.suffix == ".zip" else "image/png"
                        st.download_button("Download File", data=fp.read_bytes(), file_name=fp.name, mime=mime, key=f"dl_{item['id']}", use_container_width=True)

                    if item.get("caption"):
                        with st.expander("Caption"):
                            st.code(item["caption"], language=None)

                    wa_text = urllib.parse.quote(
                        f"Halo, berikut preview konten {selected_client} ({item['filename']}):\nhttps://app.averaagents.com"
                    )
                    a1, a2 = st.columns(2)
                    a1.link_button("Kirim ACC ke WA", f"https://wa.me/?text={wa_text}", use_container_width=True)
                    if a2.button("Mark Posted", key=f"post_{item['id']}", use_container_width=True):
                        item["status"] = "Posted"
                        item["updated_at"] = now_label()
                        save_workspace(selected_client, workspace)
                        st.rerun()