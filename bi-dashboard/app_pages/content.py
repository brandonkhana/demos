import streamlit as st
from utils.data import fetch_active_clients, fetch_content_requests, append_content_request

clients = fetch_active_clients()
selected_client = st.selectbox("Pilih Klien", ["Semua Klien"] + clients)

tab_lib, tab_req = st.tabs(["🎨 Content Generate (Library)", "📝 Request Konten Baru"])

requests_df = fetch_content_requests()

# --- TAB 1: CONTENT LIBRARY (IMAGE, CAROUSEL, VIDEO) ---
with tab_lib:
    ctype = st.segmented_control("Tipe Konten", ["All", "Image", "Carousel", "Video"], default="All")
    if not ctype:
        ctype = "All"

    # Ambil item yang sudah punya Media URLs dari tab 'Content Requests'
    ready_df = requests_df[requests_df["Media URLs"].astype(str).str.strip() != ""] if not requests_df.empty else requests_df
    if not ready_df.empty and selected_client != "Semua Klien":
        ready_df = ready_df[ready_df["Client"].str.lower() == selected_client.lower()]
    if not ready_df.empty and ctype != "All":
        ready_df = ready_df[ready_df["Type"].str.lower() == ctype.lower()]

    if ready_df.empty:
        st.info("Belum ada hasil konten dengan Media URLs. Isi kolom `Media URLs` di tab Google Sheets **Content Requests** (pisahkan koma untuk slide Carousel) agar tampil di sini.")
    else:
        cols = st.columns(2)
        for i, (_, item) in enumerate(ready_df.iterrows()):
            media_list = [u.strip() for u in str(item["Media URLs"]).split(",") if u.strip()]
            item_id = item["Request ID"] or f"item_{i}"

            with cols[i % 2]:
                with st.container(border=True):
                    st.markdown(f"**{item['Client']} — {item['Platform']}**")
                    st.caption(f"Type: `{item['Type']}` • Status: `{item['Status']}` • Deadline: `{item['Deadline']}`")

                    if item["Type"] == "Image" and media_list:
                        st.image(media_list[0], use_container_width=True)
                    elif item["Type"] == "Carousel" and media_list:
                        skey = f"slide_{item_id}"
                        if skey not in st.session_state:
                            st.session_state[skey] = 0
                        curr = st.session_state[skey] % len(media_list)
                        st.image(media_list[curr], use_container_width=True)
                        b1, b2, b3 = st.columns([1, 2, 1])
                        with b1:
                            if st.button("Prev", key=f"prev_{item_id}", use_container_width=True):
                                st.session_state[skey] = (curr - 1) % len(media_list)
                                st.rerun()
                        with b2:
                            st.markdown(f"<p style='text-align:center'>Slide {curr+1} / {len(media_list)}</p>", unsafe_allow_html=True)
                        with b3:
                            if st.button("Next", key=f"next_{item_id}", use_container_width=True):
                                st.session_state[skey] = (curr + 1) % len(media_list)
                                st.rerun()
                    elif item["Type"] == "Video" and media_list:
                        st.video(media_list[0])

                    st.write(item["Brief"])

# --- TAB 2: CONTENT REQUESTER ---
with tab_req:
    with st.form("form_request_konten", clear_on_submit=True):
        st.subheader("Form Request Konten")
        c1, c2 = st.columns(2)
        with c1:
            req_client = st.selectbox("Klien", clients, index=clients.index(selected_client) if selected_client in clients else 0)
            req_type = st.selectbox("Tipe Konten", ["Image", "Carousel", "Video"])
        with c2:
            req_platform = st.selectbox("Platform", ["Instagram Feed", "Instagram Reels", "TikTok", "Meta Ads", "LinkedIn"])
            req_deadline = st.date_input("Target Deadline")

        req_ref = st.text_input("Link Referensi (opsional)", placeholder="https://...")
        req_brief = st.text_area("Brief / Topik / Angle Konten", placeholder="Jelaskan hook, poin utama, atau CTA...")
        submitted = st.form_submit_button("Kirim Request", type="primary")

        if submitted:
            if not req_brief.strip():
                st.error("Brief tidak boleh kosong.")
            else:
                append_content_request(
                    client=req_client,
                    content_type=req_type,
                    platform=req_platform,
                    brief=req_brief.strip(),
                    reference=req_ref.strip(),
                    deadline=str(req_deadline),
                )
                st.success(f"Request konten **{req_type}** untuk **{req_client}** berhasil masuk antrean!")
                st.rerun()

    st.divider()
    st.subheader("Antrean Request Konten")
    if requests_df.empty:
        st.info("Belum ada request konten.")
    else:
        view_req = requests_df.copy()
        if selected_client != "Semua Klien":
            view_req = view_req[view_req["Client"].str.lower() == selected_client.lower()]
        st.dataframe(
            view_req[["Created At", "Client", "Type", "Platform", "Brief", "Deadline", "Status"]],
            use_container_width=True,
            hide_index=True,
        )