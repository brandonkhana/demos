import streamlit as st
import pandas as pd
from utils.data import fetch_todo_queue, fetch_active_clients

st.title("To-Do & Operations Queue")
st.caption("Sinkronisasi otomatis (read-only) dari tab **To Do** Avera / n8n.")

# 1. Tarik data live dari Google Sheets
todo_df = fetch_todo_queue()
active_clients = fetch_active_clients()

if todo_df.empty:
    st.info("Belum ada data di tab 'To Do' atau koneksi Google Sheets belum aktif.")
    st.stop()

# 2. KPI Ringkasan Task
total_tasks = len(todo_df)
open_tasks = int((~todo_df["Done"]).sum())
done_tasks = int(todo_df["Done"].sum())
high_priority_open = int(((~todo_df["Done"]) & (todo_df["Priority"] == "High")).sum())

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Tasks", total_tasks)
k2.metric("Open / Pending", open_tasks)
k3.metric("Critical / High (Open)", high_priority_open)
k4.metric("Completed (Done)", done_tasks)

st.divider()

# 3. Filter Bar (Client dari 'Klien Aktif', Assignee, Status)
f1, f2, f3 = st.columns([1.5, 1.2, 1])

# Gabungkan daftar resmi Klien Aktif + klien lain yang ada di tab To Do (mis. Internal - Finance)
all_client_options = ["All Clients"] + sorted(
    set(active_clients) | {c for c in todo_df["Client"].unique() if c}
)
all_assignees = ["All Assignees"] + sorted(
    {a for a in todo_df["Assignee"].unique() if a}
)

with f1:
    selected_client = st.selectbox("Filter Client", options=all_client_options)
with f2:
    selected_assignee = st.selectbox("Filter Assignee", options=all_assignees)
with f3:
    status_filter = st.selectbox("Status", options=["Open Only", "All", "Done Only"])

filtered = todo_df.copy()

if selected_client != "All Clients":
    filtered = filtered[filtered["Client"].str.lower() == selected_client.lower()]

if selected_assignee != "All Assignees":
    filtered = filtered[filtered["Assignee"].str.lower() == selected_assignee.lower()]

if status_filter == "Open Only":
    filtered = filtered[~filtered["Done"]]
elif status_filter == "Done Only":
    filtered = filtered[filtered["Done"]]

# 4. Tampilkan Daftar To Do
st.subheader(f"Daftar Task ({len(filtered)})")

if filtered.empty:
    st.success("Tidak ada task yang cocok dengan filter ini.")
else:
    display_df = filtered[["Todo ID", "Client", "Task", "Assignee", "Due Date", "Priority", "Done", "Notes"]].copy()
    display_df["Status"] = display_df["Done"].map(lambda x: "✅ Done" if x else "⏳ Open")

    st.dataframe(
        display_df[["Status", "Client", "Task", "Assignee", "Due Date", "Priority", "Notes", "Todo ID"]],
        use_container_width=True,
        hide_index=True,
        column_config={
            "Status": st.column_config.TextColumn("Status", width="small"),
            "Client": st.column_config.TextColumn("Client", width="medium"),
            "Task": st.column_config.TextColumn("Task", width="large"),
            "Assignee": st.column_config.TextColumn("Assignee", width="small"),
            "Due Date": st.column_config.TextColumn("Due Date", width="small"),
            "Priority": st.column_config.TextColumn("Priority", width="small"),
            "Notes": st.column_config.TextColumn("Notes / Log Avera", width="large"),
            "Todo ID": st.column_config.TextColumn("Todo ID", width="medium"),
        },
    )

st.caption("Catatan: Penambahan dan penyelesaian To Do dikelola otomatis oleh Avera (n8n) via WhatsApp agar ID & log tetap sinkron.")