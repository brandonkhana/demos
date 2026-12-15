import streamlit as st
from utils.data import fetch_active_clients, fetch_meetings
from utils.pdf_gen import generate_meeting_pdf

clients = fetch_active_clients()
meetings_df = fetch_meetings()

c1, c2, c3 = st.columns([2, 1.2, 1.2])
with c1:
    selected_client = st.selectbox("Pilih Klien", ["Semua Klien"] + clients)
with c2:
    period_choice = st.selectbox(
        "Periode Evaluasi PDF",
        ["Auto (Deteksi dari Meeting)", "Bulanan (30 Hari Terakhir)", "Mingguan (7 Hari Terakhir)", "14 Hari Terakhir", "Bulan Ini"],
        index=0,
    )
with c3:
    status_filter = st.segmented_control("Status", ["All", "Upcoming", "Completed"], default="All")
    if not status_filter:
        status_filter = "All"

st.divider()

if meetings_df.empty:
    st.info("Belum ada data di tab 'Meeting & Keputusan' pada Google Sheets.")
    st.stop()

filtered = meetings_df.copy()
if selected_client != "Semua Klien":
    filtered = filtered[filtered["Client"].str.lower() == selected_client.lower()]
if status_filter != "All":
    filtered = filtered[filtered["Status"].str.lower() == status_filter.lower()]

if filtered.empty:
    st.info(f"Tidak ada jadwal/ringkasan meeting untuk filter **{selected_client}** ({status_filter}).")
else:
    for idx, row in filtered.iterrows():
        raw_decisions = [d.strip(" -•") for d in str(row["Decisions"]).splitlines() if d.strip()]

        if period_choice == "Auto (Deteksi dari Meeting)":
            combined_text = f"{row['Title']} {row['Summary']}".lower()
            if any(k in combined_text for k in ("bulanan", "monthly", "30 hari", "per bulan")):
                resolved_period = "Bulanan (30 Hari Terakhir)"
            else:
                resolved_period = "7 Hari Terakhir"
        else:
            resolved_period = period_choice

        meeting_dict = {
            "title": row["Title"],
            "date": row["Date"],
            "period": resolved_period,
            "attendees": row["Attendees"],
            "summary": row["Summary"],
            "decisions": raw_decisions,
        }

        with st.container(border=True):
            left, right = st.columns([3, 1.1])
            with left:
                badge = "🟢 Upcoming" if row["Status"].lower() == "upcoming" else "⚪ Completed"
                st.markdown(f"**{row['Title']}**  •  `{row['Client']}`  •  {badge}")
                st.caption(f"Tanggal: **{row['Date']}**  •  Periode: **{resolved_period}**  •  Attendees: {row['Attendees']}")
            with right:
                if row["Status"].lower() == "upcoming" and str(row["Meet Link"]).startswith("http"):
                    st.link_button("Join Meeting", row["Meet Link"], use_container_width=True)
                else:
                    pdf_bytes = generate_meeting_pdf(row["Client"], meeting_dict)
                    safe_client = row["Client"].lower().replace(" ", "_")
                    st.download_button(
                        label="Download PDF",
                        data=pdf_bytes,
                        file_name=f"meeting_{safe_client}_{row['Date']}.pdf",
                        mime="application/pdf",
                        icon=":material/picture_as_pdf:",
                        use_container_width=True,
                        key=f"pdf_{idx}",
                    )

            with st.expander("Preview Ringkasan & Keputusan"):
                st.markdown("**Executive Summary**")
                st.write(row["Summary"])
                if raw_decisions:
                    st.markdown("**Key Decisions & Next Steps**")
                    for d in raw_decisions:
                        st.markdown(f"- {d}")