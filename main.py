"""Production-style Streamlit UI for the multi-agent research assistant."""
import os
import re
import html
import math
import time
import logging
import tempfile
from datetime import datetime
from urllib.parse import urlsplit

import streamlit as st
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

MAX_QUERY_CHARS = 10_000
MAX_URLS = 10
MAX_URL_CHARS = 2_048
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_TOTAL_UPLOAD_BYTES = 30 * 1024 * 1024
MAX_EVENTS = 200
MAX_HISTORY = 20
MAX_CHAT_MESSAGES = 100


load_dotenv()

st.set_page_config(
    page_title="Research Assistant Studio",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

STAGE_LABELS = {
    "cache": "Cache",
    "memory": "Memory",
    "plan": "Planner",
    "web": "Web Agent",
    "arxiv": "ArXiv Agent",
    "multimodal": "Vision Agent",
    "validate": "Validator",
    "report": "Report Builder",
    "analyze": "Analysis Builder",
}
STAGE_ORDER = [
    "cache",
    "memory",
    "plan",
    "web",
    "arxiv",
    "multimodal",
    "validate",
    "report",
]
PROMPT_TEMPLATES = [
    "Summarize the latest breakthroughs in fusion energy and list major technical bottlenecks.",
    "Compare open-source LLMs for on-device use in 2026 with tradeoffs on latency, quality, and memory.",
    "Tell me about the Strait of Hormuz and why it matters for global energy markets.",
    "What are the safest and most effective ways to improve sleep quality backed by recent studies?",
]
STATUS_META = {
    "idle": {"label": "Idle", "color": "#6b7280", "bg": "#f3f4f6"},
    "running": {"label": "Running", "color": "#1d4ed8", "bg": "#e0edff"},
    "completed": {"label": "Completed", "color": "#166534", "bg": "#dcfce7"},
    "failed": {"label": "Failed", "color": "#991b1b", "bg": "#fee2e2"},
}
URL_RE = re.compile(r"^https?://\S+$", re.IGNORECASE)

st.markdown(
    """
<style>
:root {
  --ink: #0f223b;
  --muted: #475569;
  --soft: #eff6ff;
  --panel: #ffffff;
  --edge: #d7e3f3;
  --brand-a: #0ea5e9;
  --brand-b: #2563eb;
  --ok: #16a34a;
  --warn: #ea580c;
  --bad: #dc2626;
}
html, body, [class*="css"] {
  font-family: "Segoe UI", "Trebuchet MS", sans-serif;
}
.stApp {
  background:
    radial-gradient(900px 500px at -5% -20%, #dbeafe 0%, transparent 68%),
    radial-gradient(800px 500px at 110% -10%, #ccfbf1 0%, transparent 56%),
    linear-gradient(180deg, #f7fbff 0%, #f2f6fc 100%);
}
.topbar {
  border: 1px solid var(--edge);
  background: linear-gradient(120deg, #ffffff 0%, #f8fbff 100%);
  border-radius: 14px;
  padding: 14px 16px;
  margin-bottom: 10px;
}
.topbar-title {
  color: var(--ink);
  font-weight: 900;
  font-size: 1.25rem;
  letter-spacing: 0.2px;
}
.topbar-sub {
  color: var(--muted);
  font-size: 0.9rem;
}
.panel {
  border: 1px solid var(--edge);
  background: var(--panel);
  border-radius: 14px;
  padding: 14px;
  margin-bottom: 12px;
  box-shadow: 0 4px 14px rgba(15, 34, 59, 0.05);
}
.panel-title {
  color: var(--ink);
  font-weight: 800;
  margin-bottom: 8px;
}
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(145px, 1fr));
  gap: 8px;
