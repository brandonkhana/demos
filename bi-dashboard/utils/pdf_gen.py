from datetime import datetime, timezone, timedelta
import html
from weasyprint import HTML

WIB = timezone(timedelta(hours=7))


def _esc(val) -> str:
    if val is None:
        return "-"
    text = str(val).strip()
    return html.escape(text) if text else "-"


def _fmt_idr(val) -> str:
    try:
        return f"Rp{int(round(float(val))):,}".replace(",", ".")
    except Exception:
        return "Rp0"


def _split_paragraphs(text: str) -> list[str]:
    if not text:
        return []
    return [p.strip() for p in str(text).split("\n") if p.strip()]


def _parse_action_items(decisions: list[str]) -> tuple[list[dict], list[dict]]:
    """Pisahkan action items Client vs PM Media berdasarkan prefix [Client]/[Agency] atau keyword."""
    client_items = []
    agency_items = []

    for raw in decisions:
        line = str(raw).strip()
        if not line:
            continue

        done = line.startswith(("[x]", "[X]", "☑", "✅"))
        clean = line.lstrip("[]xX☑☐✅-• ").strip()

        lower = clean.lower()
        is_client = (
            lower.startswith(("client:", "klien:", "[client]", "[klien]"))
            or any(kw in lower for kw in ("top up", "top-up", "pembayaran", "bayar", "follow up", "survei", "visit"))
        )

        for prefix in ("client:", "klien:", "[client]", "[klien]", "pm media:", "agency:", "[agency]", "[pm media]"):
            if lower.startswith(prefix):
                clean = clean[len(prefix):].strip()
                break

        item = {"text": clean, "done": done}
        if is_client:
            client_items.append(item)
        else:
            agency_items.append(item)

    return client_items, agency_items


def generate_meeting_pdf(
    client_name: str,
    meeting: dict,
    meta_metrics: dict | None = None,
) -> bytes:
    title = _esc(meeting.get("title") or f"{client_name}: Performance Meeting")
    date_str = _esc(meeting.get("date") or datetime.now(WIB).strftime("%d %B %Y"))
    period_str = _esc(meeting.get("period") or "7 Hari Terakhir")
    attendees = _esc(meeting.get("attendees") or "-")
    summary_raw = str(meeting.get("summary") or "").strip()
    decisions_raw = meeting.get("decisions") or []

    paragraphs = _split_paragraphs(summary_raw)
    fokus_evaluasi = _esc(paragraphs[0]) if paragraphs else "-"
    discussion_points = paragraphs if paragraphs else ["Ringkasan pembahasan meeting belum tersedia."]

    points_html = ""
    for idx, pt in enumerate(discussion_points, start=1):
        points_html += f"""
        <div class="point-item">
            <div class="point-num">{idx}</div>
            <div class="point-body">
                <div class="point-meta"><span class="badge">Meta Ads</span></div>
                <p>{_esc(pt)}</p>
            </div>
        </div>
        """

    now_wib = datetime.now(WIB).strftime("%d %b %Y %H:%M WIB")
    if meta_metrics and meta_metrics.get("Status") not in (None, "NO META ADS", "NO ACCESS"):
        spend = float(meta_metrics.get("Window Spend", 0))
        leads = int(meta_metrics.get("Results", 0))
        cpr = float(meta_metrics.get("CPR", 0))
        ctr = float(meta_metrics.get("CTR", 0))
        freq = float(meta_metrics.get("Frequency", 0))
        sisa = float(meta_metrics.get("Sisa Budget", 0))
        daily = float(meta_metrics.get("Daily Budget", 0))
        runway = float(meta_metrics.get("Runway Days", 0))
        all_time = float(meta_metrics.get("All-Time Spend", 0))

        metrics_rows_html = f"""
        <tr>
            <td>Total Spend Periode ({period_str})</td>
            <td><strong>{_fmt_idr(spend)}</strong> (All-Time Spend: {_fmt_idr(all_time)})</td>
        </tr>
        <tr>
            <td>Total Leads & Rata-rata CPR</td>
            <td><strong>{leads:,} leads</strong>  •  CPR {_fmt_idr(cpr)}  •  CTR {ctr:.2f}%  •  Frequency {freq:.2f}</td>
        </tr>
        <tr>
            <td>Daily Budget Aktif</td>
            <td>{_fmt_idr(daily)} / hari</td>
        </tr>
        <tr>
            <td>Sisa Saldo Akun & Estimasi Runway</td>
            <td><strong>{_fmt_idr(sisa)}</strong> (estimasi cukup ±{runway:.1f} hari)</td>
        </tr>
        """

        cpr_note = f"Biaya rata-rata per percakapan/leads tercatat di {_fmt_idr(cpr)} dari total {leads:,} leads pada periode evaluasi."
        ctr_note = (
            f"Rasio klik iklan berada di {ctr:.2f}%, "
            + ("melampaui benchmark KPI minimal 1,00% sehingga materi kreatif terbukti menarik perhatian audiens." if ctr >= 1.0 else "masih di bawah benchmark KPI 1,00%, direkomendasikan refresh hook visual/copy pada batch kreatif berikutnya.")
        )
        freq_note = (
            f"Rata-rata tayangan per orang tercatat {freq:.2f}. "
            + ("Masih dalam batas sehat (< 2,00) sehingga jangkauan ke audiens baru masih optimal." if freq < 2.0 else "Mulai menyentuh fase saturasi (>= 2,00), disarankan rotasi kreatif atau refresh audiens.")
        )
    else:
        metrics_rows_html = """
        <tr>
            <td colspan="2" style="color:#666;">Data live Meta Ads tidak terhubung untuk akun klien ini pada saat dokumen dibuat.</td>
        </tr>
        """
        cpr_note = "Biaya rata-rata untuk menghasilkan satu prospek/percakapan WhatsApp dari kampanye iklan."
        ctr_note = "Persentase audiens yang mengklik iklan setelah melihatnya (KPI minimal agensi: 1,00%)."
        freq_note = "Rata-rata jumlah tayangan iklan ke orang yang sama selama periode evaluasi (batas sehat: < 2,00)."

    client_tasks, agency_tasks = _parse_action_items(decisions_raw)

    def _render_task_group(label: str, sublabel: str, tasks: list[dict]) -> str:
        if not tasks:
            return ""
        done_count = sum(1 for t in tasks if t["done"])
        items_html = ""
        for t in tasks:
            box = "☑" if t["done"] else "☐"
            cls = "task-done" if t["done"] else ""
            items_html += f"""
            <div class="task-row {cls}">
                <span class="checkbox">{box}</span>
                <span class="task-text">{_esc(t['text'])}</span>
            </div>
            """
        return f"""
        <div class="task-group">
            <div class="task-group-header">
                <div>
                    <div class="task-role">{_esc(label)}</div>
                    <div class="task-owner">{_esc(sublabel)}</div>
                </div>
                <div class="task-counter">{done_count}/{len(tasks)} selesai</div>
            </div>
            {items_html}
        </div>
        """

    tasks_html = _render_task_group("CLIENT", client_name, client_tasks) + _render_task_group("PM MEDIA", "Tim Agency", agency_tasks)
    if not tasks_html:
        tasks_html = '<p style="color:#666;font-size:10pt;">Belum ada daftar tindak lanjut yang tercatat.</p>'

    html_doc = f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<style>
    @page {{
        size: A4;
        margin: 22mm 16mm 20mm 16mm;
        @top-left {{
            content: "PM MEDIA";
            font-family: "Liberation Sans", Helvetica, Arial, sans-serif;
            font-size: 8pt;
            font-weight: 700;
            letter-spacing: 1.5px;
            color: #111111;
            border-bottom: 0.5pt solid #E2E2E2;
            padding-bottom: 6pt;
            margin-bottom: 8pt;
        }}
        @top-right {{
            content: "CONFIDENTIAL DOCUMENT";
            font-family: "Liberation Sans", Helvetica, Arial, sans-serif;
            font-size: 7.5pt;
            letter-spacing: 1px;
            color: #888888;
            border-bottom: 0.5pt solid #E2E2E2;
            padding-bottom: 6pt;
            margin-bottom: 8pt;
        }}
        @bottom-left {{
            content: "PM Media Confidential";
            font-family: "Liberation Sans", Helvetica, Arial, sans-serif;
            font-size: 8pt;
            color: #888888;
            border-top: 0.5pt solid #E2E2E2;
            padding-top: 6pt;
        }}
        @bottom-right {{
            content: "Halaman " counter(page) " / " counter(pages);
            font-family: "Liberation Sans", Helvetica, Arial, sans-serif;
            font-size: 8pt;
            color: #888888;
            border-top: 0.5pt solid #E2E2E2;
            padding-top: 6pt;
        }}
    }}

    * {{
        box-sizing: border-box;
    }}

    body {{
        font-family: "Liberation Sans", Helvetica, Arial, sans-serif;
        color: #1C1C1C;
        font-size: 9.5pt;
        line-height: 1.55;
        margin: 0;
        padding: 0;
    }}

    .doc-kicker {{
        font-size: 8pt;
        font-weight: 700;
        letter-spacing: 2px;
        color: #666666;
        text-transform: uppercase;
        margin-bottom: 4pt;
    }}

    h1 {{
        font-size: 20pt;
        font-weight: 700;
        color: #111111;
        margin: 0 0 14pt 0;
        line-height: 1.2;
    }}

    .meta-grid {{
        width: 100%;
        border-collapse: collapse;
        margin-bottom: 14pt;
        border-top: 1.5pt solid #111111;
        border-bottom: 1pt solid #DDDDDD;
    }}

    .meta-grid td {{
        padding: 8pt 10pt 8pt 0;
        vertical-align: top;
        width: 25%;
    }}

    .meta-label {{
        font-size: 7pt;
        font-weight: 700;
        letter-spacing: 1px;
        color: #777777;
        text-transform: uppercase;
        margin-bottom: 2pt;
    }}

    .meta-val {{
        font-size: 9.5pt;
        font-weight: 600;
        color: #111111;
    }}

    .focus-box {{
        background: #F6F6F4;
        border-left: 2.5pt solid #111111;
        padding: 10pt 12pt;
        margin-bottom: 12pt;
    }}

    .focus-box p {{
        margin: 3pt 0 0 0;
        font-size: 9.2pt;
        color: #2A2A2A;
    }}

    .attendees-line {{
        font-size: 8.8pt;
        color: #444444;
        margin-bottom: 18pt;
    }}

    .section-header {{
        display: flex;
        align-items: baseline;
        border-bottom: 1pt solid #111111;
        padding-bottom: 4pt;
        margin: 18pt 0 10pt 0;
        page-break-after: avoid;
    }}

    .section-num {{
        font-size: 16pt;
        font-weight: 700;
        color: #111111;
        margin-right: 10pt;
    }}

    .section-title {{
        font-size: 12.5pt;
        font-weight: 700;
        color: #111111;
    }}

    .section-sub {{
        font-size: 8.2pt;
        color: #777777;
        margin: -6pt 0 8pt 0;
    }}

    .point-item {{
        display: flex;
        margin-bottom: 10pt;
        page-break-inside: avoid;
    }}

    .point-num {{
        width: 20pt;
        height: 20pt;
        background: #111111;
        color: #FFFFFF;
        font-size: 8.5pt;
        font-weight: 700;
        text-align: center;
        line-height: 20pt;
        margin-right: 10pt;
        flex-shrink: 0;
    }}

    .point-body {{
        flex: 1;
    }}

    .point-body p {{
        margin: 3pt 0 0 0;
        text-align: justify;
    }}

    .badge {{
        display: inline-block;
        font-size: 7pt;
        font-weight: 700;
        letter-spacing: 0.5px;
        text-transform: uppercase;
        background: #ECECE8;
        color: #222222;
        padding: 1.5pt 6pt;
    }}

    table.data-table {{
        width: 100%;
        border-collapse: collapse;
        margin-bottom: 12pt;
        font-size: 9pt;
    }}

    table.data-table th {{
        background: #111111;
        color: #FFFFFF;
        text-align: left;
        font-size: 7.5pt;
        letter-spacing: 1px;
        text-transform: uppercase;
        padding: 6pt 8pt;
    }}

    table.data-table td {{
        padding: 7pt 8pt;
        border-bottom: 0.5pt solid #E2E2E2;
        vertical-align: top;
    }}

    table.data-table tr:nth-child(even) td {{
        background: #FAFAFA;
    }}

    .metric-card {{
        border: 0.6pt solid #E2E2E2;
        padding: 8pt 10pt;
        margin-bottom: 7pt;
        page-break-inside: avoid;
    }}

    .metric-card-title {{
        font-size: 9.5pt;
        font-weight: 700;
        color: #111111;
        margin-bottom: 3pt;
    }}

    .metric-card p {{
        margin: 0;
        font-size: 8.8pt;
        color: #3A3A3A;
    }}

    .task-group {{
        border: 0.6pt solid #DCDCDC;
        padding: 10pt 12pt;
        margin-bottom: 10pt;
        page-break-inside: avoid;
    }}

    .task-group-header {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        border-bottom: 0.5pt solid #E5E5E5;
        padding-bottom: 6pt;
        margin-bottom: 8pt;
    }}

    .task-role {{
        font-size: 7pt;
        font-weight: 700;
        letter-spacing: 1px;
        color: #777777;
    }}

    .task-owner {{
        font-size: 10pt;
        font-weight: 700;
        color: #111111;
    }}

    .task-counter {{
        font-size: 8pt;
        font-weight: 600;
        background: #F2F2EF;
        padding: 2pt 7pt;
        color: #333333;
    }}

    .task-row {{
        display: flex;
        align-items: flex-start;
        margin-bottom: 5pt;
        font-size: 9pt;
    }}

    .task-done {{
        color: #777777;
        text-decoration: line-through;
    }}

    .checkbox {{
        font-size: 10.5pt;
        margin-right: 7pt;
        line-height: 1.3;
    }}

    .disclaimer {{
        margin-top: 16pt;
        padding-top: 8pt;
        border-top: 0.5pt solid #E0E0E0;
        font-size: 7.8pt;
        color: #777777;
        font-style: italic;
    }}
</style>
</head>
<body>
    <div class="doc-kicker">MINUTES OF MEETING</div>
    <h1>{title}</h1>

    <table class="meta-grid">
        <tr>
            <td>
                <div class="meta-label">TANGGAL</div>
                <div class="meta-val">{date_str}</div>
            </td>
            <td>
                <div class="meta-label">PERIODE</div>
                <div class="meta-val">{period_str}</div>
            </td>
            <td>
                <div class="meta-label">KLIEN</div>
                <div class="meta-val">{_esc(client_name)}</div>
            </td>
            <td>
                <div class="meta-label">PLATFORM</div>
                <div class="meta-val">Meta Ads</div>
            </td>
        </tr>
    </table>

    <div class="focus-box">
        <div class="meta-label">FOKUS EVALUASI</div>
        <p>{fokus_evaluasi}</p>
    </div>

    <div class="attendees-line">
        <strong>PESERTA:</strong> {attendees}
    </div>

    <div class="section-header">
        <span class="section-num">01</span>
        <span class="section-title">Poin Pembahasan</span>
    </div>
    {points_html}

    <div class="section-header">
        <span class="section-num">02</span>
        <span class="section-title">Rekapitulasi Data & Metrik</span>
    </div>
    <div class="section-sub">Meta Ads {_esc(client_name)} (data live per {now_wib})</div>
    <table class="data-table">
        <thead>
            <tr>
                <th style="width: 38%;">METRIK</th>
                <th style="width: 62%;">NILAI</th>
            </tr>
        </thead>
        <tbody>
            {metrics_rows_html}
        </tbody>
    </table>

    <div class="section-header">
        <span class="section-num">03</span>
        <span class="section-title">Penjelasan Metrik</span>
    </div>
    <div class="metric-card">
        <div class="metric-card-title">1. CPR (Cost per Result / Biaya per Leads)</div>
        <p>{cpr_note}</p>
    </div>
    <div class="metric-card">
        <div class="metric-card-title">2. CTR (Click-Through Rate / Rasio Klik Iklan)</div>
        <p>{ctr_note}</p>
    </div>
    <div class="metric-card">
        <div class="metric-card-title">3. Frequency (Frekuensi Tayang)</div>
        <p>{freq_note}</p>
    </div>

    <div class="section-header">
        <span class="section-num">04</span>
        <span class="section-title">Daftar Tindak Lanjut</span>
    </div>
    {tasks_html}

    <div class="disclaimer">
        Dokumen ini disusun dengan bantuan AI dari transkrip meeting dan data live Meta Ads, serta telah direview oleh tim PM Media. Apabila ditemukan kekeliruan atau ketidaksesuaian data, mohon segera informasikan kepada tim PM Media untuk diklarifikasi.
    </div>
</body>
</html>
"""
    return HTML(string=html_doc).write_pdf()