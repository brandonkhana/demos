import streamlit as st
import pandas as pd
from utils.data import (
    fetch_all_accounts_summary,
    fetch_client_campaigns,
    fetch_active_creatives,
    fetch_daily_cpr_trend,
)

RANGE_OPTIONS = {
    "3d": "last_3d",
    "7d": "last_7d",
    "14d": "last_14d",
    "28d": "last_28d",
    "30d": "last_30d",
    "All": "maximum",
}

RANGE_LABELS = {
    "3d": "3 Hari Terakhir",
    "7d": "7 Hari Terakhir",
    "14d": "14 Hari Terakhir",
    "28d": "28 Hari Terakhir",
    "30d": "30 Hari Terakhir",
    "All": "All Time (Maximum)",
}

# --- TOP CONTROLS ---
selected_short_range = st.segmented_control(
    "Rentang Waktu Metrik",
    options=list(RANGE_OPTIONS.keys()),
    default="7d",
)
if not selected_short_range:
    selected_short_range = "7d"

date_preset = RANGE_OPTIONS[selected_short_range]
selected_range_label = RANGE_LABELS[selected_short_range]

c_search, c_status = st.columns([1.8, 1.2])
with c_search:
    search_query = st.text_input(
        "Cari Klien / Ad Account ID",
        placeholder="Ketik nama klien (Inspace, RDMA, Interbox)...",
    )
with c_status:
    status_filter = st.selectbox(
        "Filter Status",
        options=["Semua Klien", "Active Only", "Butuh Top-Up (< 3 Hari)"],
    )

df = fetch_all_accounts_summary(date_preset=date_preset)

if df.empty:
    st.warning("Belum ada data akun Meta Ads yang ditemukan. Pastikan token Meta di secrets.toml aktif.")
    st.stop()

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

# --- RINGKASAN KPI (2x2 DI HP) ---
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
k1.metric(f"Spend ({selected_short_range})", f"Rp {total_window_spend:,.0f}")
k2.metric(f"Leads ({selected_short_range})", f"{total_results:,}")
k3.metric("Blended CPR", f"Rp {avg_cpr:,.0f}")
k4.metric(
    "Total Sisa Budget",
    f"Rp {total_sisa_budget:,.0f}",
    delta=f"{low_budget_count} butuh top-up" if low_budget_count > 0 else "Runway aman",
    delta_color="inverse" if low_budget_count > 0 else "normal",
)

st.divider()

# --- DEEP-DIVE PER KLIEN DI TARUH ATAS AGAR CEPAT DIAKSES DI HP ---
st.subheader("Detail & Breakdown per Klien")

if not filtered_df.empty:
    selected_client_name = st.selectbox(
        "Pilih Klien",
        options=filtered_df["Client"].tolist(),
    )
    client_row = filtered_df[filtered_df["Client"] == selected_client_name].iloc[0]
    acct_ids = [a.strip() for a in str(client_row["All Ad Account IDs"]).split(",") if a.strip()]

    if len(acct_ids) > 1:
        selected_acct_id = st.selectbox(
            f"Pilih Ad Account ({len(acct_ids)} akun):",
            options=acct_ids,
        )
    else:
        selected_acct_id = acct_ids[0]

    # Ringkasan singkat klien terpilih
    c_m1, c_m2, c_m3, c_m4 = st.columns(4)
    c_m1.metric("Spend", f"Rp {int(client_row['Window Spend']):,.0f}")
    c_m2.metric("Leads", f"{int(client_row['Results']):,}")
    c_m3.metric("CPR", f"Rp {int(client_row['CPR']):,.0f}")
    c_m4.metric("Sisa Budget", f"Rp {int(client_row['Sisa Budget']):,.0f}", delta=f"{client_row['Runway Days']:.1f} hari")

    if client_row["Daily Budget"] > 0 and (client_row["Runway Days"] < 3.0 or client_row["Sisa Budget"] < 500000):
        saran_topup = int(client_row["Daily Budget"] * 7)
        st.warning(
            f"⚠️ **{selected_client_name}** butuh top-up! Sisa **Rp {client_row['Sisa Budget']:,.0f}** "
            f"(Runway **{client_row['Runway Days']} hari**). Rekomendasi top-up 7 hari: **Rp {saran_topup:,.0f}**."
        )

    tab_camp, tab_ads, tab_trend = st.tabs(["📊 Campaigns", "🎨 Active Ads", "📈 Trend"])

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
            st.info(f"Tidak ada iklan ACTIVE di {selected_acct_id}.")
        else:
            for _, ad in ads_df.iterrows():
                with st.container(border=True):
                    ad_name = ad.get("Ad Name", ad.get("Name", "Active Ad"))
                    st.markdown(f"**{ad_name}**")
                    if "Thumbnail" in ad and pd.notna(ad["Thumbnail"]) and str(ad["Thumbnail"]).startswith("http"):
                        st.image(ad["Thumbnail"], width=140)
                    st.caption(
                        f"Spend (7d): **Rp {int(ad.get('Spend', 0)):,.0f}** • "
                        f"CPR: **Rp {int(ad.get('CPR', 0)):,.0f}** • "
                        f"CTR: **{float(ad.get('CTR (%)', 0)):.2f}%**"
                    )

    with tab_trend:
        trend_preset = "last_7d" if date_preset == "maximum" else date_preset
        trend_df = fetch_daily_cpr_trend(selected_acct_id, date_preset=trend_preset)
        if not trend_df.empty:
            st.caption(f"Daily Spend ({selected_range_label})")
            st.bar_chart(trend_df.set_index("Date")["Daily Spend"], height=200)
            st.caption(f"Daily CPR ({selected_range_label})")
            st.line_chart(trend_df.set_index("Date")["CPR"], height=200)

st.divider()

# --- TABEL SEMUA AKUN DI BAGIAN BAWAH ---
with st.expander("📋 Tabel Perbandingan Semua Akun Klien", expanded=False):
    table_df = filtered_df[
        [
            "Client",
            "Window Spend",
            "Results",
            "CPR",
            "CTR",
            "Sisa Budget",
            "Daily Budget",
            "Runway Days",
            "Status",
        ]
    ].copy()

    st.dataframe(
        table_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Client": st.column_config.TextColumn("Client", width="medium"),
            "Window Spend": st.column_config.NumberColumn(f"Spend ({selected_short_range})", format="Rp %d"),
            "Results": st.column_config.NumberColumn("Leads"),
            "CPR": st.column_config.NumberColumn("CPR", format="Rp %d"),
            "CTR": st.column_config.NumberColumn("CTR (%)", format="%.2f%%"),
            "Sisa Budget": st.column_config.NumberColumn("Sisa Budget", format="Rp %d"),
            "Daily Budget": st.column_config.NumberColumn("Daily Budget", format="Rp %d"),
            "Runway Days": st.column_config.NumberColumn("Runway", format="%.1f hari"),
            "Status": st.column_config.TextColumn("Status"),
        },
    )