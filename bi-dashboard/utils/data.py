from datetime import datetime, timezone, timedelta
import streamlit as st
import pandas as pd
import requests

try:
    import gspread
    from google.oauth2.service_account import Credentials
    GSPREAD_AVAILABLE = True
except ImportError:
    GSPREAD_AVAILABLE = False

CLIENT_ACCOUNTS = [
    {"Client": "RDMA Design", "Ad Account IDs": ["act_1782536002300982"], "Aliases": ["RDMA"], "Industry": "Architecture & Design"},
    {"Client": "Interbox", "Ad Account IDs": ["act_1093204939961227", "act_916304569434955"], "Aliases": ["interbox new fix"], "Industry": "Modular Fit-Out"},
    {"Client": "ADR", "Ad Account IDs": ["act_25751586794520106"], "Aliases": ["ADR Architect"], "Industry": "Interior Build"},
]

GRAPH_API_VERSION = "v26.0"
LEAD_ACTION_TYPES = {
    "onsite_conversion.messaging_conversation_started_7d",
    "lead",
    "offsite_conversion.fb_pixel_lead",
}
WIB = timezone(timedelta(hours=7))


def get_meta_tokens() -> list[str]:
    try:
        if "META_ACCESS_TOKENS" in st.secrets:
            return [t.strip() for t in st.secrets["META_ACCESS_TOKENS"] if t and t.strip()]
        if "META_ACCESS_TOKEN" in st.secrets and st.secrets["META_ACCESS_TOKEN"]:
            return [st.secrets["META_ACCESS_TOKEN"].strip()]
    except Exception:
        pass
    return []


def has_live_meta_credentials() -> bool:
    return len(get_meta_tokens()) > 0


def has_live_sheets_credentials() -> bool:
    try:
        return (
            GSPREAD_AVAILABLE
            and "gcp_service_account" in st.secrets
            and "GOOGLE_SHEET_ID" in st.secrets
        )
    except Exception:
        return False


def _extract_results(actions: list) -> int:
    if not actions:
        return 0
    total = 0
    for act in actions:
        if act.get("action_type") in LEAD_ACTION_TYPES:
            total += int(float(act.get("value", 0)))
    return total


def _parse_ad_account_ids(raw_ids: str) -> list[str]:
    if not raw_ids:
        return []
    result = []
    for part in str(raw_ids).split(","):
        val = part.strip()
        if not val:
            continue
        result.append(val if val.startswith("act_") else f"act_{val}")
    return result


def _get_gspread_client():
    scopes = ["https://www.googleapis.com/auth/spreadsheets"]
    creds = Credentials.from_service_account_info(st.secrets["gcp_service_account"], scopes=scopes)
    return gspread.authorize(creds)


@st.cache_data(ttl=120)
def fetch_klien_aktif_directory() -> list[dict]:
    if not has_live_sheets_credentials():
        return CLIENT_ACCOUNTS

    try:
        gc = _get_gspread_client()
        spreadsheet = gc.open_by_key(st.secrets["GOOGLE_SHEET_ID"])
        sheet = spreadsheet.worksheet("Klien Aktif")
        records = sheet.get_all_records()
        if not records:
            return CLIENT_ACCOUNTS

        directory = []
        seen = set()
        for row in records:
            client_name = str(row.get("client_name", "")).strip()
            if not client_name or client_name in seen:
                continue

            seen.add(client_name)
            aliases = [a.strip() for a in str(row.get("aliases", "")).split(",") if a.strip()]
            acct_ids = _parse_ad_account_ids(row.get("ad_account_ids", ""))
            notes = str(row.get("notes", "")).strip()

            directory.append({
                "Client": client_name,
                "Aliases": aliases,
                "Ad Account IDs": acct_ids,
                "Industry": notes if notes else "Client Account",
            })

        return directory if directory else CLIENT_ACCOUNTS
    except Exception as e:
        st.warning(f"Gagal membaca tab 'Klien Aktif': {e}")
        return CLIENT_ACCOUNTS


@st.cache_data(ttl=120)
def discover_client_accounts() -> list[dict]:
    directory = fetch_klien_aktif_directory()
    tokens = get_meta_tokens()

    # 1. Tarik semua Ad Account yang bisa diakses oleh semua token Meta
    meta_by_id = {}
    for token in tokens:
        url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/me/adaccounts"
        try:
            res = requests.get(
                url,
                params={"fields": "id,name,account_status", "limit": 200, "access_token": token},
                timeout=15,
            ).json()
            if "error" in res:
                st.error(f"Meta Token Error: {res['error'].get('message')}")
                continue
            for acct in res.get("data", []):
                acct_id = acct["id"]
                if acct_id not in meta_by_id:
                    meta_by_id[acct_id] = {
                        "id": acct_id,
                        "meta_name": acct.get("name", acct_id),
                        "_token": token,
                    }
        except Exception as e:
            st.warning(f"Account discovery failed: {e}")

    # 2. Masukkan SEMUA klien dari Google Sheets (ada atau tanpa Ad Account ID)
    mapped = []
    mapped_ad_ids = set()
    for entry in directory:
        acct_ids = entry.get("Ad Account IDs", [])
        mapped_ad_ids.update(acct_ids)
        matched_tokens = {aid: meta_by_id[aid]["_token"] for aid in acct_ids if aid in meta_by_id}
        primary_token = next(iter(matched_tokens.values()), tokens[0] if tokens else "")
        mapped.append({
            "Client": entry["Client"],
            "Ad Account ID": acct_ids[0] if acct_ids else "",
            "Ad Account IDs": acct_ids,
            "Industry": entry["Industry"],
            "_token": primary_token,
            "_token_map": matched_tokens,
        })

    # 3. Auto-fetch Ad Account baru dari Meta yang belum terdaftar di Google Sheets
    for acct_id, info in meta_by_id.items():
        if acct_id not in mapped_ad_ids:
            mapped.append({
                "Client": info["meta_name"],
                "Ad Account ID": acct_id,
                "Ad Account IDs": [acct_id],
                "Industry": "Auto-Discovered Meta",
                "_token": info["_token"],
                "_token_map": {acct_id: info["_token"]},
            })

    return mapped


@st.cache_data(ttl=120)
def fetch_active_clients() -> list[str]:
    return [row["Client"] for row in discover_client_accounts()]


def _token_for_account(ad_account_id: str) -> str:
    for acct in discover_client_accounts():
        if ad_account_id in acct.get("_token_map", {}):
            return acct["_token_map"][ad_account_id]
        if ad_account_id in acct.get("Ad Account IDs", []) and acct.get("_token"):
            return acct["_token"]
    tokens = get_meta_tokens()
    return tokens[0] if tokens else ""


@st.cache_data(ttl=120)
def fetch_all_accounts_summary(date_preset: str = "last_7d") -> pd.DataFrame:
    if not has_live_meta_credentials():
        return _mock_accounts_df()

    clients = discover_client_accounts()
    rows = []

    for client in clients:
        name = client["Client"]
        acct_ids = client.get("Ad Account IDs", [])

        total_all_time = 0.0
        total_sisa = 0.0
        total_daily = 0.0
        total_window_spend = 0.0
        total_window_results = 0
        ctr_values = []
        freq_values = []
        any_active = False
        fetched_any = False

        for acct_id in acct_ids:
            token = _token_for_account(acct_id)
            try:
                acct_res = requests.get(
                    f"https://graph.facebook.com/{GRAPH_API_VERSION}/{acct_id}",
                    params={
                        "fields": "name,account_status,balance,spend_cap,amount_spent,currency",
                        "access_token": token,
                    },
                    timeout=15,
                ).json()

                if "error" in acct_res:
                    continue

                fetched_any = True
                divisor = 100 if acct_res.get("currency") == "USD" else 1
                balance = float(acct_res.get("balance", 0)) / divisor
                spend_cap = float(acct_res.get("spend_cap", 0)) / divisor
                amount_spent = float(acct_res.get("amount_spent", 0)) / divisor

                total_sisa += max(0.0, spend_cap - amount_spent) if spend_cap > 0 else balance
                if acct_res.get("account_status", 1) == 1:
                    any_active = True

                camp_res = requests.get(
                    f"https://graph.facebook.com/{GRAPH_API_VERSION}/{acct_id}/campaigns",
                    params={
                        "fields": "name,status,daily_budget",
                        "effective_status": '["ACTIVE"]',
                        "access_token": token,
                    },
                    timeout=15,
                ).json()
                total_daily += sum(
                    float(c.get("daily_budget", 0)) / divisor
                    for c in camp_res.get("data", [])
                )

                ins_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{acct_id}/insights"
                max_res = requests.get(
                    ins_url,
                    params={"date_preset": "maximum", "fields": "spend", "access_token": token},
                    timeout=15,
                ).json()
                max_data = max_res.get("data", [])
                total_all_time += float(max_data[0].get("spend", amount_spent)) if max_data else amount_spent

                recent_res = requests.get(
                    ins_url,
                    params={
                        "date_preset": date_preset,
                        "fields": "spend,actions,ctr,frequency",
                        "access_token": token,
                    },
                    timeout=15,
                ).json()
                recent_data = recent_res.get("data", [])
                if recent_data:
                    total_window_spend += float(recent_data[0].get("spend", 0))
                    total_window_results += _extract_results(recent_data[0].get("actions", []))
                    ctr_values.append(float(recent_data[0].get("ctr", 0)))
                    freq_values.append(float(recent_data[0].get("frequency", 0)))

            except Exception:
                pass

        if not fetched_any:
            rows.append({
                "Client": name,
                "Account Name": name,
                "Ad Account ID": acct_ids[0] if acct_ids else "-",
                "All Ad Account IDs": ", ".join(acct_ids) if acct_ids else "-",
                "Industry": client["Industry"],
                "All-Time Spend": 0,
                "All-Time Spend (IDR)": 0,
                "Window Spend": 0,
                "Results": 0,
                "Sisa Budget": 0,
                "Sisa Budget (IDR)": 0,
                "Daily Budget": 0,
                "Daily Budget (IDR)": 0,
                "Runway Days": 0.0,
                "CPR": 0,
                "CPR (IDR)": 0,
                "CTR": 0.0,
                "Frequency": 0.0,
                "Status": "NO META ADS" if not acct_ids else "NO ACCESS",
            })
            continue

        cpr = (total_window_spend / total_window_results) if total_window_results > 0 else 0
        avg_ctr = (sum(ctr_values) / len(ctr_values)) if ctr_values else 0.0
        avg_freq = (sum(freq_values) / len(freq_values)) if freq_values else 0.0
        runway_days = round(total_sisa / total_daily, 1) if total_daily > 0 else 999.0

        rows.append({
            "Client": name,
            "Account Name": name,
            "Ad Account ID": acct_ids[0],
            "All Ad Account IDs": ", ".join(acct_ids),
            "Industry": client["Industry"],
            "All-Time Spend": round(total_all_time),
            "All-Time Spend (IDR)": round(total_all_time),
            "Window Spend": round(total_window_spend),
            "Results": total_window_results,
            "Sisa Budget": round(total_sisa),
            "Sisa Budget (IDR)": round(total_sisa),
            "Daily Budget": round(total_daily),
            "Daily Budget (IDR)": round(total_daily),
            "Runway Days": runway_days,
            "CPR": round(cpr),
            "CPR (IDR)": round(cpr),
            "CTR": round(avg_ctr, 2),
            "Frequency": round(avg_freq, 2),
            "Status": "ACTIVE" if any_active else "INACTIVE",
        })

    return pd.DataFrame(rows) if rows else _mock_accounts_df()


@st.cache_data(ttl=600)
def fetch_active_creatives(ad_account_id: str) -> pd.DataFrame:
    if not has_live_meta_credentials() or not ad_account_id or ad_account_id == "-":
        return pd.DataFrame()

    token = _token_for_account(ad_account_id)
    url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{ad_account_id}/ads"
    params = {
        "effective_status": '["ACTIVE"]',
        "fields": "name,adset{name},creative{thumbnail_url,body},insights.date_preset(last_7d){spend,actions,ctr}",
        "limit": 25,
        "access_token": token,
    }
    try:
        res = requests.get(url, params=params, timeout=15).json()
        rows = []
        for ad in res.get("data", []):
            creative = ad.get("creative", {})
            adset_name = ad.get("adset", {}).get("name", "-")
            insights_list = ad.get("insights", {}).get("data", [])
            if insights_list:
                ins = insights_list[0]
                spend = float(ins.get("spend", 0))
                results = _extract_results(ins.get("actions", []))
                cpr = round(spend / results) if results > 0 else 0
                ctr = round(float(ins.get("ctr", 0)), 2)
            else:
                spend, results, cpr, ctr = 0, 0, 0, 0.0

            body_text = creative.get("body", "") or ""
            rows.append({
                "Thumbnail": creative.get("thumbnail_url", ""),
                "Ad Name": ad.get("name", "Untitled Ad"),
                "Ad Set": adset_name,
                "Spend": round(spend),
                "Results": results,
                "CPR": cpr,
                "CTR (%)": ctr,
                "Caption": body_text[:90] + ("..." if len(body_text) > 90 else ""),
            })
        return pd.DataFrame(rows)
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=600)
def fetch_client_campaigns(ad_account_id: str, date_preset: str = "last_7d") -> pd.DataFrame:
    if not has_live_meta_credentials() or not ad_account_id or ad_account_id == "-":
        return pd.DataFrame()

    token = _token_for_account(ad_account_id)
    res = requests.get(
        f"https://graph.facebook.com/{GRAPH_API_VERSION}/{ad_account_id}/insights",
        params={
            "level": "campaign",
            "date_preset": date_preset,
            "fields": "campaign_name,spend,actions,ctr,frequency",
            "access_token": token,
        },
        timeout=15,
    ).json()

    rows = []
    for item in res.get("data", []):
        spend = float(item.get("spend", 0))
        results = _extract_results(item.get("actions", []))
        cpr = (spend / results) if results > 0 else 0
        rows.append({
            "Campaign": item.get("campaign_name"),
            "Spend": round(spend),
            "Results": results,
            "CPR": round(cpr),
            "CTR (%)": round(float(item.get("ctr", 0)), 2),
            "Freq": round(float(item.get("frequency", 0)), 2),
            "Status": "ACTIVE",
        })
    return pd.DataFrame(rows)


@st.cache_data(ttl=600)
def fetch_daily_cpr_trend(ad_account_id: str = None, date_preset: str = "last_7d") -> pd.DataFrame:
    fallback_trend = pd.DataFrame({
        "Date": ["Nov 25", "Nov 26", "Nov 27", "Nov 28", "Nov 29", "Nov 30", "Dec 01"],
        "Daily Spend": [0, 0, 0, 0, 0, 0, 0],
        "CPR": [0, 0, 0, 0, 0, 0, 0],
        "CPR (IDR)": [0, 0, 0, 0, 0, 0, 0],
    })
    if not has_live_meta_credentials() or not ad_account_id or ad_account_id == "-":
        return fallback_trend

    token = _token_for_account(ad_account_id)
    try:
        res = requests.get(
            f"https://graph.facebook.com/{GRAPH_API_VERSION}/{ad_account_id}/insights",
            params={
                "date_preset": date_preset,
                "time_increment": 1,
                "fields": "date_start,spend,actions",
                "access_token": token,
            },
            timeout=15,
        ).json()
        rows = []
        for item in res.get("data", []):
            spend = float(item.get("spend", 0))
            results = _extract_results(item.get("actions", []))
            cpr = round(spend / results) if results > 0 else 0
            rows.append({
                "Date": item.get("date_start", "")[5:],
                "Daily Spend": round(spend),
                "CPR": cpr,
                "CPR (IDR)": cpr,
            })
        return pd.DataFrame(rows) if rows else fallback_trend
    except Exception:
        return fallback_trend


@st.cache_data(ttl=120)
def fetch_todo_queue() -> pd.DataFrame:
    cols = ["Client", "Assignee", "Task", "Priority", "Created At", "Due Date", "Done", "Notes", "Todo ID", "_sheet_row"]
    if not has_live_sheets_credentials():
        return pd.DataFrame(columns=cols)

    try:
        gc = _get_gspread_client()
        sheet = gc.open_by_key(st.secrets["GOOGLE_SHEET_ID"]).worksheet("To Do")
        records = sheet.get_all_records()
        if not records:
            return pd.DataFrame(columns=cols)

        rows = []
        for idx, r in enumerate(records):
            status_val = str(r.get("status", "open")).strip().lower()
            task_text = str(r.get("task", "")).strip()
            rows.append({
                "Client": str(r.get("client", "")).strip(),
                "Assignee": str(r.get("assignee", "")).strip(),
                "Task": task_text,
                "Priority": "High" if "🔴" in task_text else ("Medium" if "🟠" in task_text else "Normal"),
                "Created At": str(r.get("created_at", "")).strip(),
                "Due Date": str(r.get("due_date", "")).strip(),
                "Done": status_val == "done",
                "Notes": str(r.get("notes", "")).strip(),
                "Todo ID": str(r.get("todo_id", "")).strip(),
                "_sheet_row": idx + 2,
            })
        return pd.DataFrame(rows)
    except Exception as e:
        st.warning(f"Gagal membaca tab 'To Do': {e}")
        return pd.DataFrame(columns=cols)


def update_todo_status(sheet_row: int, done: bool) -> None:
    if not has_live_sheets_credentials():
        return

    gc = _get_gspread_client()
    sheet = gc.open_by_key(st.secrets["GOOGLE_SHEET_ID"]).worksheet("To Do")
    headers = sheet.row_values(1)
    now_iso = datetime.now(WIB).isoformat(timespec="milliseconds")

    if "status" in headers:
        sheet.update_cell(sheet_row, headers.index("status") + 1, "done" if done else "open")
    if "last_updated_at" in headers:
        sheet.update_cell(sheet_row, headers.index("last_updated_at") + 1, now_iso)
    fetch_todo_queue.clear()


def append_todo_item(client: str, assignee: str, task: str, priority: str = "Normal", due_date: str = "", notes: str = "") -> None:
    if not has_live_sheets_credentials():
        return

    gc = _get_gspread_client()
    sheet = gc.open_by_key(st.secrets["GOOGLE_SHEET_ID"]).worksheet("To Do")
    now = datetime.now(WIB)
    todo_id = f"TD-{now.strftime('%Y%m%d-%H%M%S')}"
    now_iso = now.isoformat(timespec="milliseconds")

    prefix = "🔴 " if priority == "High" else ("🟠 " if priority == "Medium" else "")
    formatted_task = task if task.startswith(("🔴", "🟠", "🟡")) else f"{prefix}{task}".strip()

    sheet.append_row(
        [todo_id, now_iso, client, formatted_task, assignee, "Brandon (Dashboard)", due_date, "open", "Streamlit BI", notes, now_iso],
        value_input_option="USER_ENTERED",
    )
    fetch_todo_queue.clear()


@st.cache_data(ttl=120)
def fetch_content_queue(default_quota: int = 12) -> pd.DataFrame:
    active_directory = fetch_klien_aktif_directory()
    todo_df = fetch_todo_queue()

    content_keywords = ("konten", "reel", "carousel", "video", "desain", "talking head")
    open_pending_map = {}
    if not todo_df.empty:
        open_todos = todo_df[~todo_df["Done"]]
        for _, t in open_todos.iterrows():
            task_lower = t["Task"].lower()
            if any(kw in task_lower for kw in content_keywords):
                c_name = t["Client"].lower()
                open_pending_map[c_name] = open_pending_map.get(c_name, 0) + 1

    sheet_content_map = {}
    if has_live_sheets_credentials():
        try:
            gc = _get_gspread_client()
            sheet = gc.open_by_key(st.secrets["GOOGLE_SHEET_ID"]).worksheet("Content")
            for r in sheet.get_all_records():
                c_key = str(r.get("Client", "")).strip().lower()
                if c_key:
                    sheet_content_map[c_key] = r
        except Exception:
            pass

    rows = []
    for entry in active_directory:
        client_name = entry["Client"]
        aliases = [a.lower() for a in entry.get("Aliases", [])]
        match_keys = [client_name.lower()] + aliases

        existing = next((sheet_content_map[k] for k in match_keys if k in sheet_content_map), None)
        delivered = int(existing.get("Delivered", 0)) if existing and str(existing.get("Delivered", "")).isdigit() else 0
        quota = int(existing.get("Quota", default_quota)) if existing and str(existing.get("Quota", "")).isdigit() else default_quota

        auto_pending = sum(open_pending_map.get(k, 0) for k in match_keys)
        sheet_pending = int(existing.get("Pending_Queue", 0)) if existing and str(existing.get("Pending_Queue", "")).isdigit() else 0

        rows.append({
            "Client": client_name,
            "Delivered": delivered,
            "Quota": quota,
            "Pending_Queue": max(auto_pending, sheet_pending),
        })

    return pd.DataFrame(rows)


def _mock_accounts_df() -> pd.DataFrame:
    return pd.DataFrame([
        {"Client": "RDMA Design", "Account Name": "RDMA Design", "Ad Account ID": "act_1782536002300982", "All Ad Account IDs": "act_1782536002300982", "Industry": "Architecture & Design", "All-Time Spend": 148500000, "All-Time Spend (IDR)": 148500000, "Window Spend": 2450000, "Results": 45, "Sisa Budget": 420000, "Sisa Budget (IDR)": 420000, "Daily Budget": 350000, "Daily Budget (IDR)": 350000, "Runway Days": 1.2, "CPR": 54500, "CPR (IDR)": 54500, "CTR": 1.92, "Frequency": 2.8, "Status": "ACTIVE"},
    ])


@st.cache_data(ttl=120)
def fetch_meetings() -> pd.DataFrame:
    expected_cols = ["Client", "Date", "Title", "Attendees", "Summary", "Decisions", "Meet Link", "Status"]
    if not has_live_sheets_credentials():
        return pd.DataFrame(columns=expected_cols)

    try:
        gc = _get_gspread_client()
        ws = gc.open_by_key(st.secrets["GOOGLE_SHEET_ID"]).worksheet("Meeting & Keputusan")
        records = ws.get_all_records()
        if not records:
            return pd.DataFrame(columns=expected_cols)

        df = pd.DataFrame(records)

        rename_map = {
            "client": "Client",
            "meeting_date": "Date",
            "date": "Date",
            "title": "Title",
            "attendees": "Attendees",
            "summary": "Summary",
            "decisions": "Decisions",
            "meet_link": "Meet Link",
            "status": "Status",
        }
        df.columns = [str(c).strip() for c in df.columns]
        df = df.rename(columns={c: rename_map.get(c.lower(), c) for c in df.columns})

        for col in expected_cols:
            if col not in df.columns:
                df[col] = ""

        df = df[expected_cols].fillna("").astype(str)
        return df.sort_values(by="Date", ascending=False).reset_index(drop=True)
    except Exception as e:
        st.warning(f"Gagal membaca tab 'Meeting & Keputusan': {e}")
        return pd.DataFrame(columns=expected_cols)