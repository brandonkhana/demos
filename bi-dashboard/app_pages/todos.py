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

WINDOW_PRESETS = {
    "3 Hari Terakhir": "last_3d",
    "7 Hari Terakhir": "last_7d",
    "14 Hari Terakhir": "last_14d",
    "28 Hari Terakhir": "last_28d",
    "30 Hari Terakhir": "last_30d",
}

WINDOW_DAYS = {
    "Semua Waktu": None,
    "3 Hari": 3,
    "7 Hari": 7,
    "14 Hari": 14,
    "28 Hari": 28,
}

# ==============================================================================
# SECTION 1: OVERVIEW CLIENT (3, 7, 14, 28 HARI) + ALERT BUDGET TOP-UP
# ==============================================================================
st.subheader("1. Client Overview & Budget Top-Up Alert")

ctrl1, ctrl2 = st.columns([1.2, 2.8])
with ctrl1:
    selected_window_label = st.selectbox(
        "Rentang Waktu Overview",
        options=list(WINDOW_PRESETS.keys()),
        index=1,  # Default: 7 Hari Terakhir
    )

date_preset = WINDOW_PRESETS[selected_window_label]
accounts_df = fetch_all_accounts_summary(date_preset=date_preset)

if not accounts_df.empty:
    # Deteksi klien dengan budget minim: Sisa Budget < Rp 500.000 ATAU Runway < 3 hari
    low_budget_df = accounts_df[
        (accounts_df["Daily Budget"] > 0)
        & ((accounts_df["Runway Days"] < 3.0) | (accounts_df["Sisa Budget"] < 500000))
    ].sort_values(by="Runway Days", ascending=True)

    with ctrl2:
        if not low_budget_df.empty:
            st.warning(
                f"⚠️ **{len(low_budget_df)} Klien Butuh Top-Up Segera** (Runway < 3 hari atau Sisa Budget < Rp 500.000). Klik detail di bawah."
            )
        else:
            st.success("✅ Semua klien aktif memiliki sisa budget aman (> 3 hari runway).")

    # Panel klik detail klien yang butuh top-up
    with st.expander(f"💳 Detail Klien Butuh Top-Up ({len(low_budget_df)})", expanded=not low_budget_df.empty):
        if low_budget_df.empty:
            st.write("Tidak ada klien yang membutuhkan top-up saat ini.")
        else:
            topup_view = low_budget_df[
                [c for c in ["Client", "Sisa Budget", "Daily Budget", "Runway Days", "CPR", "All Ad Account IDs"] if c in low_budget_df.columns]
            ].copy()
            topup_view["Rekomendasi Top-Up (7 Hari)"] = (topup_view["Daily Budget"] * 7).round(0)
            st.dataframe(
                topup_view,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Client": st.column_config.TextColumn("Client"),
                    "Sisa Budget": st.column_config.NumberColumn("Sisa Budget", format="Rp %d"),
                    "Daily Budget": st.column_config.NumberColumn("Daily Budget", format="Rp %d"),
                    "Runway Days": st.column_config.NumberColumn("Sisa Hari", format="%.1f hari"),
                    "CPR": st.column_config.NumberColumn(f"CPR ({selected_window_label})", format="Rp %d"),
                    "Rekomendasi Top-Up (7 Hari)": st.column_config.NumberColumn("Saran Top-Up (7 Hari)", format="Rp %d"),
                    "All Ad Account IDs": st.column_config.TextColumn("Ad Account ID"),
                },
            )

    # Tabel overview semua klien sesuai rentang 3 / 7 / 14 / 28 / 30 hari
    overview_cols = ["Client", "Window Spend", "Results", "CPR", "CTR", "Sisa Budget", "Daily Budget", "Runway Days", "Status"]
    st.dataframe(
        accounts_df[overview_cols],
        use_container_width=True,
        hide_index=True,
        column_config={
            "Client": st.column_config.TextColumn("Client"),
            "Window Spend": st.column_config.NumberColumn(f"Spend ({selected_window_label})", format="Rp %d"),
            "Results": st.column_config.NumberColumn("Leads / WA"),
            "CPR": st.column_config.NumberColumn("CPR", format="Rp %d"),
            "CTR": st.column_config.NumberColumn("CTR (%)", format="%.2f%%"),
            "Sisa Budget": st.column_config.NumberColumn("Sisa Budget", format="Rp %d"),
            "Daily Budget": st.column_config.NumberColumn("Daily Budget", format="Rp %d"),
            "Runway Days": st.column_config.NumberColumn("Runway", format="%.1f hari"),
            "Status": st.column_config.TextColumn("Status"),
        },
    )

st.divider()

# ==============================================================================
# SECTION 2: TAMBAH TO-DO BARU (SYNC KE TAB 'To Do' & CLIENT DARI 'Klien Aktif')
# ==============================================================================
st.subheader("2. Tambah To-Do Baru")

active_clients = fetch_active_clients()
client_choices = ["Internal - Finance", "Internal - Ops"] + active_clients
assignees = ["Hilmy", "Virginia", "Brandon", "Ivan", "Debora", "Avera"]

with st.expander("➕ Buat Task / To-Do Baru", expanded=False):
    with st.form("new_todo_form", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns([2, 1.3, 1.2, 1.3])
        with c1:
            new_client = st.selectbox("Client (Klien Aktif)", options=client_choices)
        with c2:
            new_assignee = st.selectbox("Assignee", options=assignees)
        with c3:
            new_priority = st.selectbox("Prioritas", options=["Normal", "Medium", "High"])
        with c4:
            new_due = st.date_input("Due Date", value=date.today() + timedelta(days=3))

        new_task = st.text_input("Deskripsi Task", placeholder="Contoh: Top-up budget iklan / Bikin 2 Reels baru")
        new_notes = st.text_input("Catatan Tambahan (Opsional)", placeholder="Detail brief atau nominal top-up")

        if st.form_submit_button("Simpan ke To-Do List", use_container_width=True):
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

# ==============================================================================
# SECTION 3: DAFTAR TO-DO + FILTER RENTANG WAKTU (3/7/14/28 HARI) + CHECKLIST
# ==============================================================================
st.subheader("3. Checklist To-Do List")

todo_df = fetch_todo_queue()

if todo_df.empty:
    st.info("Belum ada data di tab 'To Do'.")
    st.stop()

f1, f2, f3, f4 = st.columns([1.4, 1.2, 1.1, 1.1])
all_todo_clients = ["All Clients"] + sorted(set(active_clients) | {c for c in todo_df["Client"].unique() if c})
all_todo_assignees = ["All Assignees"] + sorted({a for a in todo_df["Assignee"].unique() if a})

with f1:
    filter_client = st.selectbox("Filter Client", options=all_todo_clients)
with f2:
    filter_assignee = st.selectbox("Filter Assignee", options=all_todo_assignees)
with f3:
    filter_days_label = st.selectbox("Rentang Waktu Task", options=list(WINDOW_DAYS.keys()), index=0)
with f4:
    filter_status = st.selectbox("Status", options=["Open Only", "All", "Done Only"])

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

st.caption(f"Menampilkan **{len(filtered)}** task — centang kotak **Selesai** untuk langsung menandai task selesai di Google Sheet.")

if filtered.empty:
    st.success("Tidak ada task yang cocok dengan filter ini.")
else:
    editable_cols = ["Done", "Client", "Task", "Assignee", "Due Date", "Priority", "Notes", "_sheet_row"]
    edited_df = st.data_editor(
        filtered[editable_cols],
        use_container_width=True,
        hide_index=True,
        disabled=["Client", "Task", "Assignee", "Due Date", "Priority", "Notes", "_sheet_row"],
        column_config={
            "Done": st.column_config.CheckboxColumn("Selesai", help="Centang jika task sudah beres", default=False),
            "Client": st.column_config.TextColumn("Client", width="medium"),
            "Task": st.column_config.TextColumn("Task", width="large"),
            "Assignee": st.column_config.TextColumn("Assignee", width="small"),
            "Due Date": st.column_config.TextColumn("Due Date", width="small"),
            "Priority": st.column_config.TextColumn("Prioritas", width="small"),
            "Notes": st.column_config.TextColumn("Notes", width="large"),
            "_sheet_row": None,  # Sembunyikan nomor baris sheet
        },
        key="todo_checklist_editor",
    )

    # Deteksi perubahan checkbox dan simpan langsung ke tab 'To Do'
    orig_map = dict(zip(filtered["_sheet_row"], filtered["Done"]))
    changed = False
    for _, row in edited_df.iterrows():
        s_row = int(row["_sheet_row"])
        new_done = bool(row["Done"])
        if s_row in orig_map and orig_map[s_row] != new_done:
            update_todo_status(s_row, new_done)
            changed = True

    if changed:
        st.toast("Status checklist diperbarui di Google Sheet!")
        st.rerun()