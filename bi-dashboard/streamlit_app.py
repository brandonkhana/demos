from datetime import datetime
from pathlib import Path
import streamlit as st
from utils.data import has_live_meta_credentials, has_live_sheets_credentials

BASE_DIR = Path(__file__).parent
FAVICON_LOCAL = BASE_DIR / "assets" / "averaicon.png"
FAVICON_RAW_URL = "https://raw.githubusercontent.com/brandonkhana/demos/main/bi-dashboard/assets/averaicon.png"
favicon_source = str(FAVICON_LOCAL) if FAVICON_LOCAL.exists() else FAVICON_RAW_URL

st.set_page_config(
    page_title="PM Media | Client Portal",
    page_icon=favicon_source,
    layout="wide",
)

# --- MOBILE-FIRST UI & CLEANUP CSS ---
st.markdown(
    """
    <style>
        /* Sembunyikan HANYA tombol Deploy & menu titik tiga, biarkan top nav tetap tampil */
        [data-testid="stAppDeployButton"],
        [data-testid="stMainMenu"],
        #MainMenu,
        footer {
            display: none !important;
        }

        /* Rapatkan padding kontainer utama tanpa nabrak top nav */
        .block-container {
            padding-top: 4rem !important;
            padding-bottom: 2rem !important;
            padding-left: 1rem !important;
            padding-right: 1rem !important;
        }

        /* Styling kartu KPI dengan sharp corner */
        div[data-testid="stMetric"] {
            background-color: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(255, 255, 255, 0.12);
            padding: 12px 14px;
            border-radius: 0px;
        }

        /* Paksa 2 kolom berdampingan di layar HP untuk blok metrik */
        @media (max-width: 768px) {
            h1 {
                font-size: 1.55rem !important;
            }
            div[data-testid="stHorizontalBlock"] {
                display: grid !important;
                grid-template-columns: repeat(2, 1fr) !important;
                gap: 0.6rem !important;
            }
            div[data-testid="stHorizontalBlock"] > div {
                width: 100% !important;
                min-width: 0 !important;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)

LOGO_URL = "https://persadamarketing.com/wp-content/uploads/2026/06/pmmediaweb.png"
LOCAL_LOGO = BASE_DIR / "static" / "pmmediaweb.png"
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
        st.Page("app_pages/meetings.py", title="Meetings", icon=":material/calendar_month:"),
        st.Page("app_pages/content.py", title="Content", icon=":material/auto_awesome:"),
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