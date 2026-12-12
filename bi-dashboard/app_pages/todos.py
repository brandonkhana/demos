from datetime import datetime, date, timedelta
import streamlit as st
import pandas as pd
from utils.data import (
    fetch_all_accounts_summary,
    fetch_todo_queue,
    fetch_active_clients,
    update_todo_status,
    append_todo_item,
)

WINDOW_DAYS = {
    "Semua": None,
    "3d": 3,
    "7d": 7,
    "14d": 14,
    "28d": 28,
}

# --- RINGKASAN BUDGET TOP-UP RINGKAS DI ATAS ---
accounts_df = fetch_all_accounts_summary(date_preset="last_7d")
if not accounts_df.empty:
    low_budget_df = accounts_df[
        (accounts_df["Daily Budget"] > 0)
        & ((accounts_df["Runway Days"] < 3.0) | (accounts_df["Sisa Budget"] < 500000))
    ].sort_values(by="Runway Days", ascending=True)

    if not low_budget_df.empty:
        with st.expander(f"⚠️ {len(low_budget_df)} Klien Butuh Top-Up (< 3 Hari)", expanded=False):
            for _, lb in low_budget_df.iterrows():
                saran = int(lb["Daily Budget"] * 7)
                st.markdown(
                    f"**{lb['Client']}** — Sisa **Rp {int(lb['Sisa Budget']):,.0f}** "
                    f"(`{lb['Runway Days']:.1f} hari`) → Saran top-up: **Rp {saran:,.0f}**"
                )

# --- TAMBAH TO-DO BARU ---
active_clients = fetch_active_clients()
client_choices = ["Internal - Finance", "Internal - Ops"] + active_clients
assignees = ["Hilmy", "Virginia", "Brandon", "Ivan", "Debora", "Avera"]

with st.expander("➕ Buat Task / To-Do Baru", expanded=False):
    with st.form("new_todo_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            new_client = st.selectbox("Client", options=client_choices)
        with c2:
            new_assignee = st.selectbox("Assignee", options=assignees)

        c3, c4 = st.columns(2)
        with c3:
            new_priority = st.selectbox("Prioritas", options=["Normal", "Medium", "High"])
        with c4:
            new_due = st.date_input("Due Date", value=date.today() + timedelta(days=3))

        new_task = st.text_input("Deskripsi Task", placeholder="Contoh: Top-up budget iklan / Bikin 2 Reels baru")
        new_notes = st.text_input("Catatan (Opsional)", placeholder="Detail brief atau nominal top-up")

        if st.form_submit_button("Simpan ke To-Do List", use_container_width=True, type="primary"):
            if not new_task.strip():
                st.warning("Deskripsi task tidak boleh kosong.")
            else:
                append_todo_item(
                    client=new_client,
                    assignee=new_assignee,
                    task=new_task.strip(),
                    priority=new_priority,
                    due_date=new_due.strftime("%Y-%m-%d"),
                    notes=new_notes.strip(),
                )
                st.success(f"Task baru untuk **{new_client}** berhasil ditambahkan!")
                st.rerun()

st.divider()

# --- CHECKLIST TO-DO LIST ---
todo_df = fetch_todo_queue()

if todo_df.empty:
    st.info("Belum ada data di tab 'To Do'.")
    st.stop()

filter_status = st.segmented_control(
    "Status Task",
    options=["Open Only", "All", "Done Only"],
    default="Open Only",
)
if not filter_status:
    filter_status = "Open Only"

f1, f2, f3 = st.columns([1.4, 1.2, 1])
all_todo_clients = ["All Clients"] + sorted(set(active_clients) | {c for c in todo_df["Client"].unique() if c})
all_todo_assignees = ["All Assignees"] + sorted({a for a in todo_df["Assignee"].unique() if a})

with f1:
    filter_client = st.selectbox("Client", options=all_todo_clients)
with f2:
    filter_assignee = st.selectbox("Assignee", options=all_todo_assignees)
with f3:
    filter_days_label = st.selectbox("Waktu", options=list(WINDOW_DAYS.keys()), index=0)

filtered = todo_df.copy()

if filter_client != "All Clients":
    filtered = filtered[filtered["Client"].str.lower() == filter_client.lower()]

if filter_assignee != "All Assignees":
    filtered = filtered[filtered["Assignee"].str.lower() == filter_assignee.lower()]

days_limit = WINDOW_DAYS[filter_days_label]
if days_limit is not None:
    cutoff = pd.Timestamp.now(tz="Asia/Jakarta") - pd.Timedelta(days=days_limit)
    parsed_dates = pd.to_datetime(filtered["Created At"], errors="coerce", utc=True).dt.tz_convert("Asia/Jakarta")
    filtered = filtered[parsed_dates >= cutoff]

if filter_status == "Open Only":
    filtered = filtered[~filtered["Done"]]
elif filter_status == "Done Only":
    filtered = filtered[filtered["Done"]]

st.caption(f"Menampilkan **{len(filtered)}** task:")

if filtered.empty:
    st.success("Tidak ada task yang cocok dengan filter ini.")
else:
    for _, row in filtered.iterrows():
        s_row = int(row["_sheet_row"])
        current_done = bool(row["Done"])
        prio = str(row.get("Priority", "Normal"))
        prio_badge = "🔴 High" if prio == "High" else ("🟠 Medium" if prio == "Medium" else "⚪ Normal")

        with st.container(border=True):
            checked = st.checkbox(
                f"**{row['Task']}**",
                value=current_done,
                key=f"todo_chk_{s_row}",
            )
            st.caption(
                f"Client: **{row['Client']}** • PIC: **{row['Assignee']}** • "
                f"Due: `{row['Due Date']}` • {prio_badge}"
            )
            if pd.notna(row.get("Notes")) and str(row["Notes"]).strip():
                st.caption(f"📝 {row['Notes']}")

            if checked != current_done:
                update_todo_status(s_row, checked)
                st.toast("Status checklist diperbarui di Google Sheet!")
                st.rerun()