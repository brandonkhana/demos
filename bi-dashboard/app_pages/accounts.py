import streamlit as st
import pandas as pd
from utils.data import (
    fetch_all_accounts_summary,
    fetch_client_campaigns,
    fetch_active_creatives,
    fetch_daily_cpr_trend,
)

RANGE_OPTIONS = {
    "3 Hari Terakhir": "last_3d",
    "7 Hari Terakhir": "last_7d",
    "14 Hari Terakhir": "last_14d",
    "28 Hari Terakhir": "last_28d",
    "30 Hari Terakhir": "last_30d",
    "All Time (Maximum)": "maximum",
}

# --- TOP CONTROLS: RENTANG WAKTU + SEARCH + STATUS FILTER ---
c_range, c_search, c_status = st.columns([1.4, 2.0, 1.1])

with c_range:
    selected_range_label = st.selectbox(
        "Rentang Waktu Metrik",
        options=list(RANGE_OPTIONS.keys()),
        index=1,  # Default: 7 Hari Terakhir
    )
with c_search:
    search_query = st.text_input(
        "Cari Klien / Ad Account ID",
        placeholder="Ketik nama klien (misal: Inspace, RDMA, Interbox)...",
    )
with c_status:
    status_filter = st.selectbox(
        "Filter Status & Budget",
        options=["Semua Klien", "Active Only", "Butuh Top-Up (< 3 Hari)"],
    )

date_preset = RANGE_OPTIONS[selected_range_label]
df = fetch_all_accounts_summary(date_preset=date_preset)

if df.empty:
    st.warning("Belum ada data akun Meta Ads yang ditemukan. Pastikan token Meta di secrets.toml aktif.")
    st.stop()

# Filter pencarian & status
filtered_df = df.copy()
if search_query.strip():
    q = search_query.strip().lower()
    filtered_df = filtered_df[
        filtered_df["Client"].str.lower().str.contains(q, na=False)
        | filtered_df["All Ad Account IDs"].str.lower().str.contains(q, na=False)
    ]

if status_filter == "Active Only":
    filtered_df = filtered_df[filtered_df["Status"] == "ACTIVE"]
elif status_filter == "Butuh Top-Up (< 3 Hari)":
    filtered_df = filtered_df[
        (filtered_df["Daily Budget"] > 0)
        & ((filtered_df["Runway Days"] < 3.0) | (filtered_df["Sisa Budget"] < 500000))
    ]

# --- RINGKASAN KPI SESUAI RENTANG WAKTU ---
total_window_spend = int(filtered_df["Window Spend"].sum())
total_results = int(filtered_df["Results"].sum())
avg_cpr = round(total_window_spend / total_results) if total_results > 0 else 0
total_sisa_budget = int(filtered_df["Sisa Budget"].sum())
low_budget_count = int(
    (
        (filtered_df["Daily Budget"] > 0)
        & ((filtered_df["Runway Days"] < 3.0) | (filtered_df["Sisa Budget"] < 500000))
    ).sum()
)

k1, k2, k3, k4 = st.columns(4)
k1.metric(f"Total Spend ({selected_range_label})", f"Rp {total_window_spend:,.0f}")
k2.metric(f"Total Leads / WA ({selected_range_label})", f"{total_results:,}")
k3.metric("Blended CPR", f"Rp {avg_cpr:,.0f}")
k4.metric(
    "Total Sisa Budget",
    f"Rp {total_sisa_budget:,.0f}",
    delta=f"{low_budget_count} klien butuh top-up" if low_budget_count > 0 else "Semua runway aman",
    delta_color="inverse" if low_budget_count > 0 else "normal",
)

st.divider()

# --- TABEL PERBANDINGAN SEMUA KLIEN ---
st.subheader(f"Performa Akun Klien ({selected_range_label})")

table_df = filtered_df[
    [
        "Client",
        "All Ad Account IDs",
        "Window Spend",
        "Results",
        "CPR",
        "CTR",
        "Sisa Budget",
        "Daily Budget",
        "Runway Days",
        "All-Time Spend",
        "Status",
    ]
].copy()

st.dataframe(
    table_df,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Client": st.column_config.TextColumn("Client (Klien Aktif)", width="medium"),
        "All Ad Account IDs": st.column_config.TextColumn("Ad Account ID(s)", width="medium"),
        "Window Spend": st.column_config.NumberColumn(f"Spend ({selected_range_label})", format="Rp %d"),
        "Results": st.column_config.NumberColumn("Leads / WA"),
        "CPR": st.column_config.NumberColumn("CPR", format="Rp %d"),
        "CTR": st.column_config.NumberColumn("CTR (%)", format="%.2f%%"),
        "Sisa Budget": st.column_config.NumberColumn("Sisa Budget", format="Rp %d"),
        "Daily Budget": st.column_config.NumberColumn("Daily Budget", format="Rp %d"),
        "Runway Days": st.column_config.NumberColumn("Runway", format="%.1f hari"),
        "All-Time Spend": st.column_config.NumberColumn("All-Time Spend", format="Rp %d"),
        "Status": st.column_config.TextColumn("Status"),
    },
)

st.divider()

# --- DEEP-DIVE PER KLIEN (CAMPAIGNS, ACTIVE ADS, & TREND HARIAN) ---
st.subheader("Detail & Breakdown per Klien")

if not filtered_df.empty:
    selected_client_name = st.selectbox(
        "Pilih Klien untuk Lihat Campaign & Active Ads",
        options=filtered_df["Client"].tolist(),
    )
    client_row = filtered_df[filtered_df["Client"] == selected_client_name].iloc[0]
    acct_ids = [a.strip() for a in str(client_row["All Ad Account IDs"]).split(",") if a.strip()]

    # Jika klien punya >1 ad account (mis. Inspace Studio, Interbox, Mergath, Arcadia), pilih akun spesifik
    if len(acct_ids) > 1:
        selected_acct_id = st.selectbox(
            f"{selected_client_name} memiliki {len(acct_ids)} Ad Account — pilih akun detail:",
            options=acct_ids,
        )
    else:
        selected_acct_id = acct_ids[0]

    # Info cepat runway & top-up klien terpilih
    if client_row["Daily Budget"] > 0 and (client_row["Runway Days"] < 3.0 or client_row["Sisa Budget"] < 500000):
        saran_topup = int(client_row["Daily Budget"] * 7)
        st.warning(
            f"⚠️ **{selected_client_name}** butuh top-up! Sisa budget **Rp {client_row['Sisa Budget']:,.0f}** "
            f"(Runway **{client_row['Runway Days']} hari** dengan daily budget **Rp {client_row['Daily Budget']:,.0f}**). "
            f"Rekomendasi top-up 7 hari: **Rp {saran_topup:,.0f}**."
        )

    tab_camp, tab_ads, tab_trend = st.tabs(["📊 Breakdown Campaign", "🎨 Active Ads (Iklan Berjalan)", "📈 Trend Harian"])

    with tab_camp:
        camp_df = fetch_client_campaigns(selected_acct_id, date_preset=date_preset)
        if camp_df.empty:
            st.info(f"Tidak ada data campaign untuk {selected_acct_id} pada rentang {selected_range_label}.")
        else:
            st.dataframe(
                camp_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Spend": st.column_config.NumberColumn("Spend", format="Rp %d"),
                    "CPR": st.column_config.NumberColumn("CPR", format="Rp %d"),
                    "CTR (%)": st.column_config.NumberColumn("CTR (%)", format="%.2f%%"),
                },
            )

    with tab_ads:
        ads_df = fetch_active_creatives(selected_acct_id)
        if ads_df.empty:
            st.info(f"Tidak ada iklan yang sedang ACTIVE di {selected_acct_id}.")
        else:
            st.dataframe(
                ads_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Thumbnail": st.column_config.ImageColumn("Preview", width="small"),
                    "Spend": st.column_config.NumberColumn("Spend (7d)", format="Rp %d"),
                    "CPR": st.column_config.NumberColumn("CPR (7d)", format="Rp %d"),
                    "CTR (%)": st.column_config.NumberColumn("CTR (%)", format="%.2f%%"),
                },
            )

    with tab_trend:
        trend_preset = "last_7d" if date_preset == "maximum" else date_preset
        trend_df = fetch_daily_cpr_trend(selected_acct_id, date_preset=trend_preset)
        if not trend_df.empty:
            t1, t2 = st.columns(2)
            with t1:
                st.caption(f"Daily Spend ({selected_range_label})")
                st.bar_chart(trend_df.set_index("Date")["Daily Spend"])
            with t2:
                st.caption(f"Daily CPR ({selected_range_label})")
                st.line_chart(trend_df.set_index("Date")["CPR"])