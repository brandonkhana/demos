import os
from typing import Any
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

from utils.pdf_gen import generate_meeting_pdf

app = FastAPI()
API_KEY = os.getenv("PDF_API_KEY", "rahasia-pm-media")


class MomPayload(BaseModel):
    client: str = "Client"
    meeting_date: str = ""
    title: str = "Performance Meeting"
    period: str = "7 Hari Terakhir"
    attendees: str = "-"
    summary: str = ""
    decisions: str | list[str] = ""
    meta_metrics: dict[str, Any] | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/generate-mom-pdf")
def create_pdf(payload: MomPayload, x_api_key: str | None = Header(default=None)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API Key")

    # Ubah string decisions (dipisah \n) dari n8n menjadi list[str]
    if isinstance(payload.decisions, str):
        decisions_list = [line.strip() for line in payload.decisions.splitlines() if line.strip()]
    else:
        decisions_list = payload.decisions

    meeting_dict = {
        "title": payload.title,
        "date": payload.meeting_date,
        "period": payload.period,
        "attendees": payload.attendees,
        "summary": payload.summary,
        "decisions": decisions_list,
    }

    pdf_bytes = generate_meeting_pdf(
        client_name=payload.client,
        meeting=meeting_dict,
        meta_metrics=payload.meta_metrics,
    )

    safe_client = payload.client.replace(" ", "_").replace("/", "-")
    filename = f"MOM_{safe_client}_{payload.meeting_date}.pdf"

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )