from datetime import datetime
import streamlit as st
import pandas as pd
from utils.data import (
    fetch_all_accounts_summary,
    fetch_daily_cpr_trend,
    fetch_todo_queue,
    fetch_content_queue,
)

RANGE_OPTIONS = {
    "3 Hari Terakhir": "last_3d",
    "7 Hari Terakhir": "last_7d",
    "14 Hari Terakhir": "last_14d",
    "28 Hari Terakhir": "last_28d",
    "30 Hari Terakhir": "last_30d",
    "All Time (Maximum)": "maximum",
}


def _build_whatsapp_summary(
    df: pd.DataFrame,
    scope_label: str,
    range_label: str,
    low_budget_df: pd.DataFrame,
    open_todos: pd.DataFrame,
) -> str:
    today_str = datetime.now().strftime("%d %b %Y")

    if scope_label != "Semua Klien (Agensi)" and len(df) == 1:
        row = df.iloc[0]
        spend = int(row["Window Spend"])
        results = int(row["Results"])
        cpr = int(row["CPR"])
        ctr = float(row["CTR"])
        sisa = int(row["Sisa Budget"])
        daily = int(row["Daily Budget"])
        runway = float(row["Runway Days"])

        lines = [
            f"*Update Performa Meta Ads — {row['Client']}*",
            f"Periode: {range_label} (per {today_str})",
            "",
            f"• *Total Spend:* Rp {spend:,.0f}",
            f"• *Leads / WA Masuk:* {results:,} leads",
            f"• *Cost per Result (CPR):* Rp {cpr:,.0f}",
            f"• *CTR:* {ctr:.2f}%",
            f"• *Sisa Budget:* Rp {sisa:,.0f} (Daily: Rp {daily:,.0f}/hari)",
        ]

        if daily > 0 and (runway < 3.0 or sisa < 500000):
            saran_topup = int(daily * 7)
            lines.extend([
                "",
                f"⚠️ *Info Top-Up:* Sisa budget cukup untuk ~{runway:.1f} hari lagi. "
                f"Rekomendasi top-up 7 hari ke depan sekitar *Rp {saran_topup:,.0f}* agar iklan tetap jalan tanpa terputus.",
            ])

        if not open_todos.empty:
            lines.extend(["", "*Next Action / Progress Tim:*"])
            for _, t in open_todos.head(3).iterrows():
                lines.append(f"• {t['Task']}")

        lines.extend(["", "Kabari jika ada feedback atau penyesuaian target ya. Terima kasih! 🙏"])
        return "\n".join(lines)

    # Agency-wide summary across all active clients
    total_spend = int(df["Window Spend"].sum())
    total_results = int(df["Results"].sum())
    blended_cpr = round(total_spend / total_results) if total_results > 0 else 0
    total_sisa = int(df["Sisa Budget"].sum())

    lines = [
        f"*PM Media — Meta Ads Agency Digest*",
        f"Periode: {range_label} (per {today_str})",
        "",
        f"• *Total Agency Spend:* Rp {total_spend:,.0f}",
        f"• *Total Leads / WA:* {total_results:,} leads",
        f"• *Blended CPR:* Rp {blended_cpr:,.0f}",
        f"• *Total Sisa Budget:* Rp {total_sisa:,.0f}",
        "",
        "*Breakdown per Klien:*",
    ]

    for _, r in df.iterrows():
        lines.append(
            f"• *{r['Client']}:* Spend Rp {int(r['Window Spend']):,.0f} | "
            f"{int(r['Results'])} leads (CPR Rp {int(r['CPR']):,.0f}) | "
            f"Sisa Rp {int(r['Sisa Budget']):,.0f}"
        )

    if not low_budget_df.empty:
        lines.extend(["", "⚠️ *Klien Butuh Top-Up (< 3 Hari Runway):*"])
        for _, lb in low_budget_df.iterrows():
            saran = int(lb["Daily Budget"] * 7)
            lines.append(
                f"• *{lb['Client']}* — sisa Rp {int(lb['Sisa Budget']):,.0f} "
                f"({lb['Runway Days']:.1f} hari) → saran top-up Rp {saran:,.0f}"
            )

    return "\n".join(lines)


# --- TOP FILTER BAR ---
f_range, f_client = st.columns([1.3, 2.7])

with f_range:
    selected_range_label = st.selectbox(
        "Rentang Waktu Overview",
        options=list(RANGE_OPTIONS.keys()),
        index=1,  # Default: 7 Hari Terakhir
    )

date_preset = RANGE_OPTIONS[selected_range_label]
accounts_df = fetch_all_accounts_summary(date_preset=date_preset)

if accounts_df.empty:
    st.warning("Data akun Meta Ads belum tersedia. Cek kredensial di secrets.toml.")
    st.stop()

with f_client:
    client_choices = ["Semua Klien (Agensi)"] + accounts_df["Client"].tolist()
    selected_scope = st.selectbox("Scope Klien", options=client_choices)

scoped_df = (
    accounts_df
    if selected_scope == "Semua Klien (Agensi)"
    else accounts_df[accounts_df["Client"] == selected_scope]
)

# --- KPI UTAMA SESUAI RENTANG WAKTU ---
window_spend = int(scoped_df["Window Spend"].sum())
total_results = int(scoped_df["Results"].sum())
blended_cpr = round(window_spend / total_results) if total_results > 0 else 0
sisa_budget = int(scoped_df["Sisa Budget"].sum())
daily_budget = int(scoped_df["Daily Budget"].sum())

low_budget_df = scoped_df[
    (scoped_df["Daily Budget"] > 0)
    & ((scoped_df["Runway Days"] < 3.0) | (scoped_df["Sisa Budget"] < 500000))
].sort_values(by="Runway Days", ascending=True)

k1, k2, k3, k4 = st.columns(4)
k1.metric(f"Spend ({selected_range_label})", f"Rp {window_spend:,.0f}")
k2.metric(f"Leads / WA ({selected_range_label})", f"{total_results:,}")
k3.metric("Blended CPR", f"Rp {blended_cpr:,.0f}")
k4.metric(
    "Total Sisa Budget",
    f"Rp {sisa_budget:,.0f}",
    delta=f"Daily: Rp {daily_budget:,.0f}/hari",
)

# --- ALERT BUDGET MINIM / BUTUH TOP-UP ---
if not low_budget_df.empty:
    with st.expander(f"⚠️ {len(low_budget_df)} Klien Butuh Top-Up Segera (Klik untuk Detail)", expanded=False):
        topup_df = low_budget_df[["Client", "Sisa Budget", "Daily Budget", "Runway Days", "CPR"]].copy()
        topup_df["Saran Top-Up (7 Hari)"] = (topup_df["Daily Budget"] * 7).round(0)
        st.dataframe(
            topup_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Sisa Budget": st.column_config.NumberColumn("Sisa Budget", format="Rp %d"),
                "Daily Budget": st.column_config.NumberColumn("Daily Budget", format="Rp %d"),
                "Runway Days": st.column_config.NumberColumn("Runway", format="%.1f hari"),
                "CPR": st.column_config.NumberColumn(f"CPR ({selected_range_label})", format="Rp %d"),
                "Saran Top-Up (7 Hari)": st.column_config.NumberColumn("Saran Top-Up (7 Hari)", format="Rp %d"),
            },
        )

st.divider()

# --- TABEL RINGKASAN PERFORMA KLIEN ---
st.subheader(f"Ringkasan Performa Klien ({selected_range_label})")

display_cols = ["Client", "Window Spend", "Results", "CPR", "CTR", "Sisa Budget", "Daily Budget", "Runway Days", "Status"]
st.dataframe(
    scoped_df[display_cols],
    use_container_width=True,
    hide_index=True,
    column_config={
        "Client": st.column_config.TextColumn("Client", width="medium"),
        "Window Spend": st.column_config.NumberColumn(f"Spend ({selected_range_label})", format="Rp %d"),
        "Results": st.column_config.NumberColumn("Leads / WA"),
        "CPR": st.column_config.NumberColumn("CPR", format="Rp %d"),
        "CTR": st.column_config.NumberColumn("CTR (%)", format="%.2f%%"),
        "Sisa Budget": st.column_config.NumberColumn("Sisa Budget", format="Rp %d"),
        "Daily Budget": st.column_config.NumberColumn("Daily Budget", format="Rp %d"),
        "Runway Days": st.column_config.NumberColumn("Runway", format="%.1f hari"),
        "Status": st.column_config.TextColumn("Status"),
    },
)

# --- TREND HARIAN ---
trend_acct_id = scoped_df.iloc[0]["Ad Account ID"]
trend_client_name = scoped_df.iloc[0]["Client"]
trend_preset = "last_7d" if date_preset == "maximum" else date_preset
trend_df = fetch_daily_cpr_trend(trend_acct_id, date_preset=trend_preset)

if not trend_df.empty:
    st.subheader(f"Trend Harian — {trend_client_name} ({selected_range_label})")
    c_chart1, c_chart2 = st.columns(2)
    with c_chart1:
        st.caption("Daily Spend (IDR)")
        st.bar_chart(trend_df.set_index("Date")["Daily Spend"])
    with c_chart2:
        st.caption("Daily CPR (IDR)")
        st.line_chart(trend_df.set_index("Date")["CPR"])

st.divider()

# --- OPERATIONAL QUEUES: TO-DO LIST & CONTENT QUEUE ---
todo_df = fetch_todo_queue()
open_todos_scoped = pd.DataFrame()
if not todo_df.empty:
    open_todos_scoped = todo_df[~todo_df["Done"]].copy()
    if selected_scope != "Semua Klien (Agensi)":
        open_todos_scoped = open_todos_scoped[
            open_todos_scoped["Client"].str.lower() == selected_scope.lower()
        ]

col_todo, col_content = st.columns([1.3, 1])

with col_todo:
    st.subheader("Open To-Do Queue (Avera / n8n)")
    if todo_df.empty:
        st.info("Tidak ada data di tab 'To Do'.")
    elif open_todos_scoped.empty:
        st.success("Semua task sudah selesai!")
    else:
        st.dataframe(
            open_todos_scoped[["Client", "Task", "Assignee", "Due Date", "Priority"]],
            use_container_width=True,
            hide_index=True,
            column_config={
                "Client": st.column_config.TextColumn("Client", width="medium"),
                "Task": st.column_config.TextColumn("Task", width="large"),
                "Assignee": st.column_config.TextColumn("Assignee", width="small"),
                "Due Date": st.column_config.TextColumn("Due Date", width="small"),
                "Priority": st.column_config.TextColumn("Prioritas", width="small"),
            },
        )

with col_content:
    st.subheader("Content Production Queue")
    content_df = fetch_content_queue()
    if not content_df.empty:
        if selected_scope != "Semua Klien (Agensi)":
            content_df = content_df[content_df["Client"].str.lower() == selected_scope.lower()]

        st.dataframe(
            content_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Client": st.column_config.TextColumn("Client"),
                "Delivered": st.column_config.NumberColumn("Delivered"),
                "Quota": st.column_config.NumberColumn("Quota"),
                "Pending_Queue": st.column_config.NumberColumn("Antrean (To Do)"),
            },
        )

st.divider()

# --- COPYABLE WHATSAPP SUMMARY & CSV EXPORT ---
st.subheader("WhatsApp Client Performance Summary")
st.caption("Klik ikon copy di pojok kanan atas kotak di bawah untuk langsung paste ke WhatsApp klien atau grup tim.")

wa_summary_text = _build_whatsapp_summary(
    df=scoped_df,
    scope_label=selected_scope,
    range_label=selected_range_label,
    low_budget_df=low_budget_df,
    open_todos=open_todos_scoped,
)

st.code(wa_summary_text, language=None)

csv_bytes = scoped_df[display_cols].to_csv(index=False).encode("utf-8")
safe_scope_slug = selected_scope.lower().replace(" ", "_").replace("(", "").replace(")", "")
st.download_button(
    label=f"Download CSV ({selected_scope} — {selected_range_label})",
    data=csv_bytes,
    file_name=f"pm_media_{safe_scope_slug}_{date_preset}.csv",
    mime="text/csv",
    icon=":material/download:",
)