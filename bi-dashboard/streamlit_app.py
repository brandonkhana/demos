from datetime import datetime
from pathlib import Path
import streamlit as st
from utils.data import has_live_meta_credentials, has_live_sheets_credentials

st.set_page_config(
    page_title="PM Media | Client Portal",
    page_icon=":material/insights:",
    layout="wide",
)

LOGO_URL = "https://persadamarketing.com/wp-content/uploads/2026/06/pmmediaweb.png"
LOCAL_LOGO = Path(__file__).parent / "static" / "pmmediaweb.png"
logo_source = str(LOCAL_LOGO) if LOCAL_LOGO.exists() else LOGO_URL

st.logo(logo_source, icon_image=logo_source, size="large")

page = st.navigation(
    [
        st.Page(
            "app_pages/overview.py",
            title="Overview",
            icon=":material/insights:",
            default=True,
        ),
        st.Page("app_pages/accounts.py", title="Accounts", icon=":material/groups:"),
        st.Page("app_pages/todos.py", title="To-Do List", icon=":material/checklist:"),
    ],
    position="top",
)

# --- GLOBAL TOP ACTION BAR ---
with st.container(horizontal=True, vertical_alignment="center"):
    with st.container(gap=None):
        st.title(page.title, icon=page.icon, anchor=False)
        meta_status = "Meta Ads: Live" if has_live_meta_credentials() else "Meta Ads: Demo"
        sheets_status = "Sheets: Live" if has_live_sheets_credentials() else "Sheets: Demo"
        last_sync = st.session_state.get("last_sync_time", datetime.now().strftime("%H:%M"))
        st.caption(f"**{meta_status}**  •  **{sheets_status}**  •  Last synced: {last_sync} WIB")

    if st.button(
        "Refresh Data",
        icon=":material/refresh:",
        help="Clear cache and reload live Meta Ads & Google Sheets data",
    ):
        st.cache_data.clear()
        st.session_state["last_sync_time"] = datetime.now().strftime("%H:%M")
        st.toast("Cache cleared — reloading live data...")
        st.rerun()

page.run()