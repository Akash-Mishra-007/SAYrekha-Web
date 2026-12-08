"""
SAYrekha | Landing page

A dark, animated introduction to the toolkit. The animations are drawn live in the
browser by running the real algorithms (golden section, Newton, gradient descent,
interpolation) step by step, not by playing a recorded video.

Run:  streamlit run Home.py        (the optimizer lives in pages/1_Optimizer.py)

Suggestions sent from the "Help us improve" form are saved to suggestions.jsonl next to this file
(one JSON object per line). They can also be emailed to the creators: see send_by_email() below.
"""

import requests
import contextlib
import html
import io
import json
import os
import re
import smtplib
import threading
import time
from contextlib import contextmanager
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import quote

import streamlit as st
import streamlit.components.v1 as components

try:
    import fcntl          # file locks (macOS and Linux); without it the in-process lock is used
except ImportError:  # pragma: no cover
    fcntl = None

# ─────────────────────────────────────────────
# Content you will probably want to edit
# ─────────────────────────────────────────────
# Fill in each person's details. Leave a field as "" to hide that link.
CREATORS = [
    dict(name="Akash Sunil Mishra", role="Lead Developer & Algorithm Design",
         gmail="akash.mishra.researcher@gmail.com",
         linkedin="https://www.linkedin.com/in/akash-mishra--/",
         github="https://github.com/Akash-Mishra-007"),
    dict(name="Yugant Kiran Tandel", role="Web App & Visualization",
         gmail="yuganttandel04@gmail.com",
         linkedin="https://www.linkedin.com/in/yugant-tandel-b08a793b2/"),
    dict(name="Satyam Ramakant Prajapati", role="Testing, Documentation & Examples",
         gmail="satyamprajapati9960@gmail.com",
         linkedin="https://www.linkedin.com/in/satyam-prajapati-012b6b283/"),
]
OPTIMIZER_PAGE = "pages/1_Optimizer.py"
METHOD_NAMES = [
    "Bisection", "Trisection", "Dichotomous search", "Fibonacci search",
    "Golden section search", "Newton–Raphson", "Secant", "Gradient descent",
    "Quadratic interpolation", "Cubic interpolation",
]

# ─────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="SAYrekha | Home",
    page_icon="📐",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def flat(markup: str) -> str:
    """Strip indentation: Markdown would turn indented HTML into a code block."""
    return " ".join(line.strip() for line in markup.splitlines() if line.strip())


# ─────────────────────────────────────────────
# Shared look (page level)
# ─────────────────────────────────────────────
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Geist:wght@300;400;500;600&display=swap');

:root {
    --bg: #0D0710;
    --line: rgba(255, 255, 255, 0.09);
    --text: #F6EDF4;
    --muted: #B7A5B6;
    --rose: #FF4D8D;
    --rose-2: #FF7AB0;
    --lilac: #B79CFF;
    --serif: 'Instrument Serif', Georgia, 'Times New Roman', serif;
    --sans: 'Geist', system-ui, -apple-system, 'Segoe UI', sans-serif;
}

/* graph paper + two soft glows behind everything */
.stApp {
    background:
        radial-gradient(900px 520px at 88% -6%, rgba(255, 77, 141, 0.22), transparent 62%),
        radial-gradient(720px 500px at -8% 34%, rgba(183, 156, 255, 0.13), transparent 62%),
        linear-gradient(rgba(255, 255, 255, 0.035) 1px, transparent 1px) 0 0 / 44px 44px,
        linear-gradient(90deg, rgba(255, 255, 255, 0.035) 1px, transparent 1px) 0 0 / 44px 44px,
        var(--bg);
    color: var(--text);
    font-family: var(--sans);
}
.block-container { max-width: 1200px; padding-top: 1.2rem; padding-bottom: 3rem; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stHeader"] button, [data-testid="stHeader"] svg { color: var(--text); }
[data-testid="stToolbar"], #MainMenu, footer { display: none !important; visibility: hidden; }
iframe { border: 0; background: transparent; }

/* ---------- hero ---------- */
.brand { display: flex; align-items: center; gap: 0.6rem; font-family: var(--serif); font-size: 1.7rem; margin-bottom: 2.2rem; }
.brand svg { width: 34px; height: 24px; }
.h-title {
    font-family: var(--serif); font-weight: 400; color: #fff;
    font-size: clamp(3.1rem, 6vw, 5.5rem); line-height: 0.98; letter-spacing: -0.02em;
    margin: 0 0 1.3rem 0;
}
.h-title em { display: block; color: var(--rose-2); }
.h-sub { font-size: 1.12rem; line-height: 1.65; color: var(--muted); max-width: 31rem; margin: 0 0 1.8rem 0; }
.h-stats { display: flex; flex-wrap: wrap; gap: 0.6rem 2.4rem; margin-top: 2.2rem; }
.h-stats div { min-width: 5rem; }
.h-stats b { display: block; font-family: var(--serif); font-weight: 400; font-size: 2.5rem; line-height: 1; color: #fff; }
.h-stats span { font-size: 0.86rem; color: var(--muted); }

/* buttons: primary = real call to action, secondary = quiet */
.stButton > button { font-family: var(--sans); font-weight: 600; border-radius: 999px; padding: 0.7rem 1.6rem; transition: transform 0.12s ease, box-shadow 0.2s ease, background 0.2s ease; }
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #FF4D8D, #E0267A); color: #fff; border: 0;
    box-shadow: 0 10px 34px rgba(255, 77, 141, 0.38);
}
.stButton > button[kind="primary"]:hover { box-shadow: 0 14px 44px rgba(255, 77, 141, 0.55); transform: translateY(-2px); color: #fff; }
.stButton > button:active { transform: translateY(1px); }
.stButton > button:focus-visible { outline: 3px solid rgba(255, 122, 176, 0.6); outline-offset: 3px; }
a.ghost {
    display: inline-block; padding: 0.68rem 1.4rem; border-radius: 999px; border: 1px solid rgba(255,255,255,0.22);
    color: var(--text) !important; text-decoration: none !important; font-weight: 500; font-size: 1rem; transition: border-color 0.2s ease, background 0.2s ease;
}
a.ghost:hover { border-color: var(--rose-2); background: rgba(255, 77, 141, 0.1); }

/* ---------- ticker ---------- */
.ticker { overflow: hidden; margin: 3.4rem 0 1rem 0; padding: 1.1rem 0; border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); }
.ticker-track { display: flex; width: max-content; animation: slide 46s linear infinite; }
.ticker:hover .ticker-track { animation-play-state: paused; }
.ticker span { font-family: var(--serif); font-style: italic; font-size: 1.9rem; color: rgba(246, 237, 244, 0.82); white-space: nowrap; padding-right: 2.6rem; }
.ticker span::after { content: ""; display: inline-block; width: 7px; height: 7px; margin-left: 2.6rem; border-radius: 50%; background: var(--rose); vertical-align: middle; }
@keyframes slide { to { transform: translateX(-50%); } }

/* ---------- sections ---------- */
.sec { margin-top: 5rem; }
.sec-title { font-family: var(--serif); font-weight: 400; color: #fff; font-size: clamp(2.2rem, 4vw, 3.4rem); line-height: 1.05; letter-spacing: -0.015em; margin: 0 0 0.8rem 0; }
.sec0 { margin: 0; }
.sec-lead { color: var(--muted); font-size: 1.06rem; line-height: 1.65; max-width: 36rem; margin: 0 0 1.8rem 0; }

.facts { margin-top: 1.4rem; }
.fact { border-top: 1px solid var(--line); padding: 0.95rem 0; }
.fact b { font-weight: 600; color: #fff; display: block; margin-bottom: 0.15rem; }
.fact span { color: var(--muted); font-size: 0.97rem; line-height: 1.55; }

.sheet { background: linear-gradient(180deg, rgba(255,255,255,0.055), rgba(255,255,255,0.02)); border: 1px solid rgba(255,255,255,0.11); border-radius: 18px; padding: 1.3rem 1.5rem 1.1rem 1.5rem; box-shadow: 0 30px 80px rgba(0,0,0,0.35); }
.sheet-cap { color: var(--muted); font-size: 0.88rem; margin-bottom: 0.9rem; }
.tbl { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; font-size: 0.95rem; }
.tbl th { text-align: right; font-weight: 500; color: var(--muted); font-size: 0.82rem; padding: 0.35rem 0.5rem 0.6rem 0.5rem; border-bottom: 1px solid var(--line); }
.tbl td { text-align: right; padding: 0.5rem 0.5rem; color: var(--text); border-bottom: 1px solid rgba(255,255,255,0.05); }
.tbl th:first-child, .tbl td:first-child { text-align: left; color: var(--muted); }
.tbl td.w { color: var(--rose-2); }
.tbl tr.r { animation: rowin 0.6s ease-out both; animation-delay: calc(var(--i) * 0.14s); }
@keyframes rowin { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }

.steps { display: grid; grid-template-columns: repeat(3, 1fr); gap: 2.2rem; }
.step .n { font-family: var(--serif); font-size: 4.4rem; line-height: 1; color: var(--rose); }
.step h4 { font-family: var(--serif); font-weight: 400; font-size: 1.7rem; color: #fff; margin: 0.4rem 0 0.4rem 0; }
.step p { color: var(--muted); line-height: 1.6; margin: 0; }
.step { border-top: 1px solid var(--line); padding-top: 1rem; }

.people { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.2rem; margin-top: 1.4rem; }
.person { display: flex; align-items: center; gap: 1rem; padding: 1.1rem 1.2rem; border: 1px solid var(--line); border-radius: 16px; background: rgba(255,255,255,0.03); }
.avatar { flex: 0 0 auto; width: 3.1rem; height: 3.1rem; border-radius: 50%; display: grid; place-items: center; font-family: var(--serif); font-size: 1.6rem; color: #fff; background: linear-gradient(135deg, #FF4D8D, #7B4DFF); }
.person b { display: block; font-family: var(--serif); font-weight: 400; font-size: 1.35rem; color: #fff; }
.person .role { display: block; color: var(--muted); font-size: 0.9rem; }
.person { align-items: flex-start; }
.links { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-top: 0.7rem; }
.links a {
    display: inline-flex; align-items: center; gap: 0.4rem; padding: 0.26rem 0.7rem; border-radius: 999px;
    border: 1px solid rgba(255, 255, 255, 0.2); color: var(--text) !important; text-decoration: none !important;
    font-size: 0.82rem; font-weight: 500; transition: border-color 0.2s ease, background 0.2s ease, transform 0.12s ease;
}
.links a:hover { border-color: var(--rose-2); background: rgba(255, 77, 141, 0.14); transform: translateY(-1px); }
.links a:focus-visible { outline: 2px solid var(--rose-2); outline-offset: 2px; }
.links svg { width: 14px; height: 14px; fill: currentColor; flex: 0 0 auto; }

/* ---------- suggestion box ---------- */
.tips { margin: 1.2rem 0 0 0; padding: 0; list-style: none; }
.tips li { position: relative; padding: 0.35rem 0 0.35rem 1.3rem; color: var(--muted); line-height: 1.55; }
.tips li::before { content: ""; position: absolute; left: 0; top: 0.95rem; width: 0.5rem; height: 0.5rem; border-radius: 50%; background: var(--rose); }
.mail-direct { margin-top: 1.4rem; color: var(--muted); font-size: 0.95rem; }
.mail-direct a { color: var(--rose-2) !important; text-decoration: underline !important; text-underline-offset: 3px; }
[data-testid="stForm"] { border: 1px solid rgba(255, 255, 255, 0.12); border-radius: 20px; padding: 1.5rem 1.6rem 1.2rem 1.6rem; background: linear-gradient(180deg, rgba(255,255,255,0.055), rgba(255,255,255,0.02)); }
[data-testid="stForm"] label p, [data-testid="stWidgetLabel"] p { color: var(--muted); }
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="input"] > div, [data-baseweb="select"] > div, [data-baseweb="textarea"] {
    background: rgba(255, 255, 255, 0.05) !important; border-radius: 10px !important; border-color: rgba(255, 255, 255, 0.16) !important;
}
.stTextInput input, .stTextArea textarea, [data-baseweb="select"] div {
    color: var(--text) !important; -webkit-text-fill-color: var(--text) !important; caret-color: var(--rose-2); background-color: transparent !important;
}
.stTextInput input::placeholder, .stTextArea textarea::placeholder { color: rgba(246, 237, 244, 0.4) !important; -webkit-text-fill-color: rgba(246, 237, 244, 0.4) !important; }
[data-baseweb="input"]:focus-within, [data-baseweb="base-input"]:focus-within, [data-baseweb="textarea"]:focus-within, [data-baseweb="select"] > div:focus-within {
    border-color: var(--rose) !important; box-shadow: 0 0 0 3px rgba(255, 77, 141, 0.25) !important;
}
[data-baseweb="popover"] ul { background: #1B0F21 !important; }
[data-baseweb="popover"] li { color: var(--text) !important; }
[data-baseweb="popover"] li:hover, [data-baseweb="popover"] li[aria-selected="true"] { background: rgba(255, 77, 141, 0.18) !important; }
[data-testid="stFormSubmitButton"] button { font-family: var(--sans); font-weight: 600; border-radius: 999px; padding: 0.65rem 1.7rem; background: linear-gradient(135deg, #FF4D8D, #E0267A); color: #fff; border: 0; box-shadow: 0 10px 32px rgba(255, 77, 141, 0.36); transition: transform 0.12s ease, box-shadow 0.2s ease; }
[data-testid="stFormSubmitButton"] button:hover { box-shadow: 0 14px 42px rgba(255, 77, 141, 0.54); transform: translateY(-2px); color: #fff; }
[data-testid="stAlert"] { background: rgba(255, 77, 141, 0.09) !important; border: 1px solid rgba(255, 77, 141, 0.35); border-radius: 12px; }
[data-testid="stAlert"] p { color: var(--text); }
[data-testid="stTextAreaRootElement"] + div, [data-testid="InputInstructions"] { color: var(--muted); }

.cta { margin-top: 6rem; padding: 3.2rem 1.5rem 1.6rem 1.5rem; text-align: center; border-top: 1px solid var(--line); background: radial-gradient(620px 240px at 50% 0%, rgba(255, 77, 141, 0.2), transparent 70%); }
.foot { text-align: center; color: var(--muted); font-size: 0.88rem; margin-top: 3rem; padding-top: 1.4rem; border-top: 1px solid var(--line); }

@media (max-width: 800px) {
    .steps, .people { grid-template-columns: 1fr; }
    .ticker span { font-size: 1.5rem; }
}
@media (prefers-reduced-motion: reduce) {
    .ticker-track { animation: none; }
    .tbl tr.r { animation: none; }
}

:root { color-scheme: dark; }

/* inputs readable on any Streamlit version */
[data-testid="stTextInputRootElement"],
[data-testid="stNumberInputContainer"],
[data-testid="stTextAreaRootElement"],
[data-testid="stSelectbox"] [data-baseweb="select"] > div {
    background-color: rgba(255, 255, 255, 0.06) !important;
    border: 1px solid rgba(255, 255, 255, 0.18) !important;
    border-radius: 10px !important;
}
[data-testid="stTextInputRootElement"]:focus-within,
[data-testid="stNumberInputContainer"]:focus-within,
[data-testid="stTextAreaRootElement"]:focus-within {
    border-color: #FF4D8D !important;
    box-shadow: 0 0 0 3px rgba(255, 77, 141, 0.25) !important;
}
[data-testid="stTextInputRootElement"] input,
[data-testid="stNumberInputContainer"] input,
[data-testid="stTextAreaRootElement"] textarea {
    background: transparent !important;
    color: #F6EDF4 !important;
    -webkit-text-fill-color: #F6EDF4 !important;
    caret-color: #FF7AB0;
}
[data-testid="stNumberInputContainer"] button {
    background: transparent !important;
    color: #F6EDF4 !important;
}
[data-testid="stSelectbox"] * { color: #F6EDF4 !important; }

/* secondary and download buttons (the white "Compare all" button) */
[data-testid="stBaseButton-secondary"],
[data-testid="stDownloadButton"] button {
    background: transparent !important;
    color: #F6EDF4 !important;
    border: 1px solid rgba(255, 255, 255, 0.24) !important;
    border-radius: 999px !important;
}
[data-testid="stBaseButton-secondary"]:hover,
[data-testid="stDownloadButton"] button:hover {
    border-color: #FF7AB0 !important;
    background: rgba(255, 77, 141, 0.1) !important;
}

/* select boxes: make every layer dark and the text light */
[data-baseweb="select"],
[data-baseweb="select"] > div,
[data-baseweb="select"] > div > div,
[data-testid="stSelectbox"] [data-baseweb="select"] > div {
    background-color: #1E1224 !important;
    border-color: rgba(255, 255, 255, 0.18) !important;
    border-radius: 10px !important;
}
[data-baseweb="select"] *,
[data-testid="stSelectbox"] * {
    color: #F6EDF4 !important;
    -webkit-text-fill-color: #F6EDF4 !important;
}
[data-baseweb="select"] svg { fill: #F6EDF4 !important; }
[data-baseweb="select"] > div:focus-within {
    border-color: #FF4D8D !important;
    box-shadow: 0 0 0 3px rgba(255, 77, 141, 0.25) !important;
}

/* the dropdown list that opens */
[data-baseweb="popover"] ul,
[data-baseweb="menu"] {
    background-color: #1B0F21 !important;
}
[data-baseweb="popover"] li,
[data-baseweb="menu"] li {
    color: #F6EDF4 !important;
    background-color: transparent !important;
}
[data-baseweb="popover"] li:hover,
[data-baseweb="menu"] li:hover,
[data-baseweb="popover"] li[aria-selected="true"] {
    background-color: rgba(255, 77, 141, 0.18) !important;
}

/* select boxes: make every layer dark and the text light */
[data-baseweb="select"],
[data-baseweb="select"] > div,
[data-baseweb="select"] > div > div,
[data-testid="stSelectbox"] [data-baseweb="select"] > div {
    background-color: #1E1224 !important;
    border-color: rgba(255, 255, 255, 0.18) !important;
    border-radius: 10px !important;
}
[data-baseweb="select"] *,
[data-testid="stSelectbox"] * {
    color: #F6EDF4 !important;
    -webkit-text-fill-color: #F6EDF4 !important;
}
[data-baseweb="select"] svg { fill: #F6EDF4 !important; }
[data-baseweb="select"] > div:focus-within {
    border-color: #FF4D8D !important;
    box-shadow: 0 0 0 3px rgba(255, 77, 141, 0.25) !important;
}

/* the dropdown list that opens */
[data-baseweb="popover"] ul,
[data-baseweb="menu"] {
    background-color: #1B0F21 !important;
}
[data-baseweb="popover"] li,
[data-baseweb="menu"] li {
    color: #F6EDF4 !important;
    background-color: transparent !important;
}
[data-baseweb="popover"] li:hover,
[data-baseweb="menu"] li:hover,
[data-baseweb="popover"] li[aria-selected="true"] {
    background-color: rgba(255, 77, 141, 0.18) !important;
}

/* select boxes: target by data-testid (works when data-baseweb does not) */
[data-testid="stSelectbox"] div,
[data-testid="stSelectbox"] [role="combobox"],
[data-testid="stSelectbox"] input {
    background-color: #1E1224 !important;
    color: #F6EDF4 !important;
    -webkit-text-fill-color: #F6EDF4 !important;
}
[data-testid="stSelectbox"] > div > div {
    border: 1px solid rgba(255, 255, 255, 0.18) !important;
    border-radius: 10px !important;
    overflow: hidden;
}
[data-testid="stSelectbox"] svg { fill: #F6EDF4 !important; color: #F6EDF4 !important; }

/* the list that opens when you click a select box */
[role="listbox"],
[data-testid="stSelectboxVirtualDropdown"],
[data-testid="stSelectboxVirtualDropdown"] ul {
    background-color: #1B0F21 !important;
}
[role="option"],
[role="option"] * {
    background-color: transparent !important;
    color: #F6EDF4 !important;
}
[role="option"]:hover,
[role="option"][aria-selected="true"] {
    background-color: rgba(255, 77, 141, 0.18) !important;
}

/* ===== lively tables ===== */
table.tbl {
    width: 100%;
    border-collapse: separate !important;
    border-spacing: 0 !important;
    border: 0 !important;
    font-variant-numeric: tabular-nums;
    font-size: 0.95rem;
}

/* removes the white grid lines */
table.tbl th, table.tbl td {
    border: 0 !important;
    border-bottom: 1px solid rgba(255, 255, 255, 0.06) !important;
    padding: 0.6rem 1rem !important;
    text-align: right;
}

/* header */
table.tbl thead th {
    background: linear-gradient(180deg, rgba(255, 77, 141, 0.26), rgba(255, 77, 141, 0.08)), #1B0F21 !important;
    color: #FFB3D1 !important;
    font-size: 0.74rem;
    font-weight: 600;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    border-bottom: 2px solid #FF4D8D !important;
}
table.tbl thead th:first-child { border-top-left-radius: 12px; text-align: left; }
table.tbl thead th:last-child  { border-top-right-radius: 12px; }

/* rows */
table.tbl tbody td { background: transparent; color: #F6EDF4; }
table.tbl tbody tr:nth-child(even) td { background: rgba(255, 255, 255, 0.03); }
table.tbl tbody tr { transition: background 0.15s ease; }
table.tbl tbody tr:hover td { background: rgba(255, 77, 141, 0.13) !important; color: #fff; }
table.tbl tbody tr:hover td:first-child { box-shadow: inset 3px 0 0 #FF4D8D; }

/* step column */
table.tbl td:first-child {
    text-align: left;
    color: #FF7AB0;
    font-weight: 600;
    width: 4.2rem;
}

/* last row of the iteration history = the answer */
.tbl-wrap table.tbl:not(.cmp) tbody tr:last-child td {
    background: rgba(255, 77, 141, 0.18) !important;
    color: #fff;
    font-weight: 600;
    border-bottom: 0 !important;
}
.tbl-wrap table.tbl:not(.cmp) tbody tr:last-child td:first-child::after {
    content: " ●";
    color: #FF4D8D;
    text-shadow: 0 0 10px #FF4D8D;
}

/* home page table */
.sheet table.tbl tbody tr:last-child td { border-bottom: 0 !important; }
.sheet table.tbl td.w { color: #FF7AB0; font-weight: 600; }

/* optimizer table frame */
.tbl-wrap {
    border: 1px solid rgba(255, 122, 176, 0.28) !important;
    background: rgba(255, 255, 255, 0.02) !important;
    box-shadow: 0 24px 60px -30px rgba(255, 77, 141, 0.4);
}
.tbl-wrap::-webkit-scrollbar { width: 10px; height: 10px; }
.tbl-wrap::-webkit-scrollbar-track { background: transparent; }
.tbl-wrap::-webkit-scrollbar-thumb {
    background: rgba(255, 77, 141, 0.45);
    border-radius: 999px;
    border: 2px solid #14091A;
}

/* email / name fields: dark on focus and on Chrome autofill, text always visible */
[data-testid="stTextInput"] [data-baseweb="input"],
[data-testid="stTextInput"] [data-baseweb="base-input"],
[data-testid="stTextInputRootElement"],
[data-testid="stTextInputRootElement"] > div,
[data-testid="stTextInputRootElement"]:focus-within,
[data-testid="stTextInputRootElement"]:focus-within > div {
    background-color: #1E1224 !important;
}
[data-testid="stTextInput"] input,
[data-testid="stTextInput"] input:focus {
    background: transparent !important;
    color: #F6EDF4 !important;
    -webkit-text-fill-color: #F6EDF4 !important;
    caret-color: #FF7AB0 !important;
}
input:-webkit-autofill,
input:-webkit-autofill:hover,
input:-webkit-autofill:focus {
    -webkit-box-shadow: 0 0 0 1000px #1E1224 inset !important;
    -webkit-text-fill-color: #F6EDF4 !important;
    caret-color: #FF7AB0 !important;
}

/* hides the "Press Enter to submit form" hint that sits on top of the typed text */
[data-testid="InputInstructions"] { display: none !important; }

/* message shown after sending */
.notice {
    display: flex; align-items: center; gap: 0.9rem;
    margin-top: 1rem; padding: 1rem 1.2rem; border-radius: 14px;
    color: #F6EDF4; font-size: 1rem; line-height: 1.5;
    border: 1px solid rgba(255, 255, 255, 0.16);
    background: rgba(255, 255, 255, 0.05);
    animation: pop 0.35s ease-out both;
}
.notice .ico {
    flex: 0 0 auto; width: 1.9rem; height: 1.9rem; border-radius: 50%;
    display: grid; place-items: center; font-weight: 700; color: #0D0710;
}
.notice.success { border-color: rgba(94, 224, 160, 0.55); background: rgba(94, 224, 160, 0.10); }
.notice.success .ico { background: #5EE0A0; box-shadow: 0 0 16px rgba(94, 224, 160, 0.6); }
.notice.error { border-color: rgba(255, 138, 138, 0.55); background: rgba(255, 138, 138, 0.10); }
.notice.error .ico { background: #FF8A8A; }
.notice.info { border-color: rgba(255, 122, 176, 0.55); background: rgba(255, 77, 141, 0.10); }
.notice.info .ico { background: #FF7AB0; }
@keyframes pop { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }

</style>
"""

# ─────────────────────────────────────────────
# Live animation engine (runs inside the iframes)
# Every scene computes real algorithm steps, then replays them with easing.
# ─────────────────────────────────────────────
ENGINE_JS = r"""
(function () {
'use strict';
var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
var ROSE = '#FF4D8D', ROSE2 = '#FF7AB0', LILAC = '#B79CFF', TEXT = '#F6EDF4', MUTED = '#B7A5B6';
var SERIF = '"Instrument Serif", Georgia, serif', SANS = '"Geist", system-ui, sans-serif';
var REVEAL = 1300, HOLD = 2800;

function ease(t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
function lerp(a, b, t) { return a + (b - a) * t; }
function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
function mix(A, B, t) { var o = {}; for (var k in A) o[k] = lerp(A[k], B[k], t); return o; }

/* ---------- problems ---------- */
var P = {
  xsinx: { tex: 'f(x) = x sin x',
    f: function (x) { return x * Math.sin(x); },
    d: function (x) { return Math.sin(x) + x * Math.cos(x); },
    dd: function (x) { return 2 * Math.cos(x) - x * Math.sin(x); } },
  expm: { tex: 'f(x) = e\u02E3 \u2212 2x',
    f: function (x) { return Math.exp(x) - 2 * x; },
    d: function (x) { return Math.exp(x) - 2; },
    dd: function (x) { return Math.exp(x); } },
  dwell: { tex: 'f(x) = x\u2074 \u2212 3x\u00B2 + x',
    f: function (x) { return x * x * x * x - 3 * x * x + x; },
    d: function (x) { return 4 * x * x * x - 6 * x + 1; },
    dd: function (x) { return 12 * x * x - 6; } }
};

/* ---------- the algorithms (same logic as the SAYrekha package) ---------- */
function goldenSteps(f, a, b, n) {
  var r = (3 - Math.sqrt(5)) / 2, x1 = a + r * (b - a), x2 = a + (1 - r) * (b - a), f1 = f(x1), f2 = f(x2);
  var S = [{ a: a, b: b, x1: x1, x2: x2 }];
  for (var i = 0; i < n; i++) {
    if (f1 < f2) { b = x2; x2 = x1; f2 = f1; x1 = a + r * (b - a); f1 = f(x1); }
    else { a = x1; x1 = x2; f1 = f2; x2 = a + (1 - r) * (b - a); f2 = f(x2); }
    S.push({ a: a, b: b, x1: x1, x2: x2 });
  }
  return S;
}
function bisSteps(Pr, a, b, n) {
  var S = [];
  for (var i = 0; i <= n; i++) {
    var m = (a + b) / 2; S.push({ a: a, b: b, x1: m, x2: m });
    if (Pr.d(m) < 0) a = m; else b = m;
  }
  return S;
}
function newtonSteps(Pr, x, n) {
  var S = [{ x: x }];
  for (var i = 0; i < n; i++) { var dd = Pr.dd(x); if (!dd) break; x = x - Pr.d(x) / dd; S.push({ x: x }); }
  return S;
}
function gdSteps(Pr, x, eta, n) {
  var S = [{ x: x }];
  for (var i = 0; i < n; i++) { x = x - eta * Pr.d(x); S.push({ x: x }); }
  return S;
}
function quadSteps(f, p1, p2, p3, n) {
  var S = [{ p1: p1, p2: p2, p3: p3 }], f1 = f(p1), f2 = f(p2), f3 = f(p3);
  for (var i = 0; i < n; i++) {
    var a = (p2 - p1) * (p2 - p1) * (f2 - f3) - (p2 - p3) * (p2 - p3) * (f2 - f1);
    var b = (p2 - p1) * (f2 - f3) - (p2 - p3) * (f2 - f1);
    if (Math.abs(b) < 1e-12) break;
    var xn = p2 - 0.5 * a / b, fn = f(xn);
    if (Math.abs(xn - p2) < 1e-6) break;
    if (p2 < xn) { if (f2 < fn) { p3 = xn; f3 = fn; } else { p1 = p2; f1 = f2; p2 = xn; f2 = fn; } }
    else { if (f2 < fn) { p1 = xn; f1 = fn; } else { p3 = p2; f3 = f2; p2 = xn; f2 = fn; } }
    S.push({ p1: p1, p2: p2, p3: p3 });
  }
  return S;
}
function vertex(f, s) {
  var f1 = f(s.p1), f2 = f(s.p2), f3 = f(s.p3);
  var a = (s.p2 - s.p1) * (s.p2 - s.p1) * (f2 - f3) - (s.p2 - s.p3) * (s.p2 - s.p3) * (f2 - f1);
  var b = (s.p2 - s.p1) * (f2 - f3) - (s.p2 - s.p3) * (f2 - f1);
  return Math.abs(b) < 1e-12 ? s.p2 : s.p2 - 0.5 * a / b;
}
function lag(f, s, t) {
  var xs = [s.p1, s.p2, s.p3], r = 0;
  for (var i = 0; i < 3; i++) {
    var term = f(xs[i]);
    for (var j = 0; j < 3; j++) if (j !== i) term *= (t - xs[j]) / (xs[i] - xs[j]);
    r += term;
  }
  return r;
}

/* ---------- scenes ---------- */
function scene(name, tag, type, pr, dom, stepMs, steps) {
  var f = P[pr].f, lo = 1e9, hi = -1e9;
  for (var i = 0; i <= 200; i++) { var y = f(dom[0] + (dom[1] - dom[0]) * i / 200); lo = Math.min(lo, y); hi = Math.max(hi, y); }
  var pad = (hi - lo) * 0.12;
  return { name: name, tag: tag, type: type, P: P[pr], dom: dom, stepMs: stepMs, steps: steps, ylo: lo - pad, yhi: hi + pad };
}
var SC = {
  golden:  scene('Golden section search', 'Interval method', 'interval', 'xsinx', [2.6, 6.4], 950, goldenSteps(P.xsinx.f, 3.3, 6.2, 9)),
  newton:  scene('Newton\u2013Raphson', 'Derivative method', 'newton', 'expm', [-1.2, 2.6], 1150, newtonSteps(P.expm, 2.5, 5)),
  gd:      scene('Gradient descent', 'Derivative method', 'gd', 'dwell', [-2, 2.1], 520, gdSteps(P.dwell, 0.5, 0.08, 14)),
  quad:    scene('Quadratic interpolation', 'Interpolation method', 'quad', 'dwell', [-2, 2.1], 1100, quadSteps(P.dwell.f, 0.4, 1, 2, 6)),
  bis:     scene('Bisection', 'Interval method', 'interval', 'xsinx', [3.2, 6.4], 900, bisSteps(P.xsinx, 4, 6, 8)),
  newton2: scene('Newton\u2013Raphson', 'Derivative method', 'newton', 'xsinx', [3.2, 6.4], 1150, newtonSteps(P.xsinx, 4.0, 6)),
  quad2:   scene('Quadratic interpolation', 'Interpolation method', 'quad', 'xsinx', [3.2, 6.4], 1100, quadSteps(P.xsinx.f, 4, 5, 6, 6))
};
function finalX(sc, s) {
  if (sc.type === 'interval') return (s.a + s.b) / 2;
  if (sc.type === 'quad') return vertex(sc.P.f, s);
  return s.x;
}

var FORMULAS = ['f\u2032(x) = 0', 'x \u2190 x \u2212 f\u2032(x) / f\u2033(x)', '\u03C6 = (1 + \u221A5) / 2', '|b \u2212 a| < tol',
  'min f(x)', 'f\u2033(x) > 0', 'x\u2096\u208A\u2081 = x\u2096 \u2212 \u03B7 f\u2032(x\u2096)', 'x* = ?'];

/* ---------- stage: one canvas that replays scenes ---------- */
function Stage(canvas, keys, o) {
  var ctx = canvas.getContext('2d'), W = 320, H = o.h, dpr = 1, idx = 0, t = 0, last = null, vis = true, chips = [];
  var m = { l: 16, r: 16, t: o.hud ? 84 : 40, b: o.hud ? 62 : 30 };
  var self = this;

  function size() {
    var r = canvas.parentNode.getBoundingClientRect();
    W = Math.max(240, r.width || 320);
    dpr = Math.min(2, window.devicePixelRatio || 1);
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  function total(s) { return REVEAL + (s.steps.length - 1) * s.stepMs + HOLD; }
  function doneAt(s) { return REVEAL + (s.steps.length - 1) * s.stepMs; }
  function set(i) {
    idx = i; var s = SC[keys[i]];
    t = reduce ? doneAt(s) + 1 : 0;
    for (var j = 0; j < chips.length; j++) chips[j].className = j === i ? 'on' : '';
    draw();
  }
  self.set = set;

  function dot(x, y, r, fill, glow) {
    ctx.save(); ctx.shadowColor = glow || fill; ctx.shadowBlur = glow ? 16 : 0;
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fillStyle = fill; ctx.fill(); ctx.restore();
  }
  function ring(x, y, r, stroke, w) {
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.lineWidth = w || 1.6; ctx.strokeStyle = stroke; ctx.stroke();
  }
  function star(x, y, R) {
    ctx.beginPath();
    for (var i = 0; i < 10; i++) { var a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? R * 0.42 : R; ctx.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr); }
    ctx.closePath(); ctx.fill();
  }

  function draw() {
    var sc = SC[keys[idx]], S = sc.steps, Pr = sc.P, now = performance.now();
    var x0 = sc.dom[0], x1 = sc.dom[1];
    function X(x) { return m.l + (x - x0) / (x1 - x0) * (W - m.l - m.r); }
    function Y(y) { return m.t + (1 - (y - sc.ylo) / (sc.yhi - sc.ylo)) * (H - m.t - m.b); }
    var plotW = W - m.l - m.r, plotH = H - m.t - m.b;

    ctx.clearRect(0, 0, W, H);

    /* drifting equations (hero only) */
    if (o.formulas) {
      ctx.save(); ctx.font = 'italic 400 21px ' + SERIF; ctx.fillStyle = 'rgba(255,255,255,0.07)'; ctx.textBaseline = 'alphabetic';
      for (var q = 0; q < FORMULAS.length; q++) {
        var span = W + 260, px = ((q * 197 + (reduce ? 0 : now * (0.012 + q * 0.0025))) % span) - 220;
        var py = m.t + 24 + ((q * 61) % Math.max(60, plotH - 30));
        ctx.fillText(FORMULAS[q], px, py);
      }
      ctx.restore();
    }

    /* axis line */
    ctx.strokeStyle = 'rgba(255,255,255,0.12)'; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(m.l, H - m.b + 0.5); ctx.lineTo(W - m.r, H - m.b + 0.5); ctx.stroke();

    var reveal = clamp(t / REVEAL, 0, 1);
    var sf = clamp((t - REVEAL) / sc.stepMs, 0, S.length - 1);
    var i = Math.min(S.length - 2, Math.floor(sf)), fr = ease(sf - i);
    var st = reveal < 1 ? S[0] : mix(S[i], S[i + 1], fr);
    var done = t >= doneAt(sc);
    var vis_ = reveal >= 1 ? 1 : 0;

    ctx.save();
    ctx.beginPath(); ctx.rect(m.l - 2, m.t - 8, plotW + 4, plotH + 16); ctx.clip();

    /* underlay */
    if (vis_) {
      if (sc.type === 'interval') {
        var ax = X(st.a), bx = X(st.b);
        var g = ctx.createLinearGradient(0, m.t, 0, H - m.b);
        g.addColorStop(0, 'rgba(255,77,141,0.22)'); g.addColorStop(1, 'rgba(255,77,141,0.03)');
        ctx.fillStyle = g; ctx.fillRect(ax, m.t - 8, bx - ax, plotH + 16);
        ctx.setLineDash([5, 5]); ctx.strokeStyle = 'rgba(255,122,176,0.75)'; ctx.lineWidth = 1.2;
        ctx.beginPath(); ctx.moveTo(ax, m.t - 8); ctx.lineTo(ax, H - m.b + 8); ctx.moveTo(bx, m.t - 8); ctx.lineTo(bx, H - m.b + 8); ctx.stroke();
        ctx.setLineDash([]);
      }
      if (sc.type === 'newton') {
        var d = Pr.d(st.x), dd = Pr.dd(st.x), fx = Pr.f(st.x), sp = (x1 - x0) * 0.3;
        ctx.setLineDash([6, 5]); ctx.strokeStyle = LILAC; ctx.lineWidth = 1.5; ctx.beginPath();
        for (var k = 0; k <= 60; k++) { var tt = st.x - sp + 2 * sp * k / 60, yy = fx + d * (tt - st.x) + 0.5 * dd * (tt - st.x) * (tt - st.x); if (k) ctx.lineTo(X(tt), Y(yy)); else ctx.moveTo(X(tt), Y(yy)); }
        ctx.stroke(); ctx.setLineDash([]);
        var xv = st.x - d / dd, yv = fx + d * (xv - st.x) + 0.5 * dd * (xv - st.x) * (xv - st.x);
        ctx.strokeStyle = 'rgba(183,156,255,0.5)'; ctx.setLineDash([2, 4]); ctx.beginPath(); ctx.moveTo(X(st.x), Y(fx)); ctx.lineTo(X(xv), Y(yv)); ctx.stroke(); ctx.setLineDash([]);
        ring(X(xv), Y(yv), 5, LILAC, 1.6);
      }
      if (sc.type === 'quad') {
        var lo = Math.min(st.p1, st.p2, st.p3), hi = Math.max(st.p1, st.p2, st.p3), ex = (hi - lo) * 0.14;
        ctx.setLineDash([6, 5]); ctx.strokeStyle = LILAC; ctx.lineWidth = 1.5; ctx.beginPath();
        for (var k2 = 0; k2 <= 80; k2++) { var t2 = lo - ex + (hi - lo + 2 * ex) * k2 / 80, y2 = lag(Pr.f, st, t2); if (k2) ctx.lineTo(X(t2), Y(y2)); else ctx.moveTo(X(t2), Y(y2)); }
        ctx.stroke(); ctx.setLineDash([]);
      }
    }

    /* the curve, drawn left to right while revealing */
    var N = 240, upto = Math.floor(N * reveal);
    var cg = ctx.createLinearGradient(m.l, 0, W - m.r, 0); cg.addColorStop(0, LILAC); cg.addColorStop(1, ROSE2);
    ctx.save(); ctx.shadowColor = 'rgba(255,77,141,0.45)'; ctx.shadowBlur = 14;
    ctx.strokeStyle = cg; ctx.lineWidth = 2.6; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.beginPath();
    for (var c = 0; c <= upto; c++) { var cx = x0 + (x1 - x0) * c / N, cy = Pr.f(cx); if (c) ctx.lineTo(X(cx), Y(cy)); else ctx.moveTo(X(cx), Y(cy)); }
    ctx.stroke(); ctx.restore();

    /* moving parts */
    if (vis_) {
      if (sc.type === 'interval') {
        var pr = st.x1 === st.x2 ? [st.x1] : [st.x1, st.x2];
        pr.forEach(function (p) {
          ctx.strokeStyle = 'rgba(255,255,255,0.18)'; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(X(p), Y(Pr.f(p))); ctx.lineTo(X(p), H - m.b); ctx.stroke();
          dot(X(p), Y(Pr.f(p)), 5.5, '#14091A'); ring(X(p), Y(Pr.f(p)), 5.5, '#fff', 1.8);
        });
      }
      if (sc.type === 'newton') { dot(X(st.x), Y(Pr.f(st.x)), 6.5, ROSE, ROSE); }
      if (sc.type === 'gd') {
        for (var j = 0; j <= i; j++) dot(X(S[j].x), Y(Pr.f(S[j].x)), 2.6, 'rgba(255,122,176,0.5)');
        var gs = Pr.d(st.x), gl = (x1 - x0) * 0.07, nm = Math.sqrt(1 + gs * gs);
        ctx.strokeStyle = LILAC; ctx.lineWidth = 1.6; ctx.beginPath();
        ctx.moveTo(X(st.x - gl / nm), Y(Pr.f(st.x) - gs * gl / nm)); ctx.lineTo(X(st.x + gl / nm), Y(Pr.f(st.x) + gs * gl / nm)); ctx.stroke();
        dot(X(st.x), Y(Pr.f(st.x)), 7, ROSE, ROSE);
      }
      if (sc.type === 'quad') {
        [st.p1, st.p2, st.p3].forEach(function (p) { dot(X(p), Y(Pr.f(p)), 5.5, '#14091A'); ring(X(p), Y(Pr.f(p)), 5.5, '#fff', 1.8); });
        var vx = vertex(Pr.f, st); ring(X(vx), Y(lag(Pr.f, st, vx)), 5, ROSE2, 1.8);
      }
    }
    ctx.restore();

    /* the answer */
    if (vis_ && done) {
      var fxm = finalX(sc, st), pulse = (now % 1600) / 1600;
      ctx.save(); ctx.fillStyle = '#fff'; ctx.shadowColor = ROSE; ctx.shadowBlur = 18; star(X(fxm), Y(Pr.f(fxm)), 11); ctx.restore();
      ctx.save(); ctx.globalAlpha = 1 - pulse; ring(X(fxm), Y(Pr.f(fxm)), 12 + pulse * 20, ROSE, 1.6); ctx.restore();
      if (o.hud) {
        ctx.save(); ctx.font = '500 13px ' + SANS; ctx.fillStyle = '#fff'; ctx.textAlign = X(fxm) > W * 0.7 ? 'right' : 'left';
        ctx.fillText('x* \u2248 ' + fxm.toFixed(4), X(fxm) + (X(fxm) > W * 0.7 ? -16 : 16), Y(Pr.f(fxm)) - 14); ctx.restore();
      }
    }

    /* readouts */
    if (o.hud) {
      ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
      ctx.font = '500 12.5px ' + SANS; ctx.fillStyle = ROSE2; ctx.fillText(sc.tag, m.l + 4, 26);
      ctx.font = 'italic 400 32px ' + SERIF; ctx.fillStyle = '#fff'; ctx.fillText(sc.name, m.l + 4, 62);
      ctx.textAlign = 'right'; ctx.font = 'italic 400 20px ' + SERIF; ctx.fillStyle = MUTED; ctx.fillText(Pr.tex, W - m.r - 4, 58);
      var rd;
      if (sc.type === 'interval') rd = [['bracket width', (st.b - st.a).toFixed(5)], ['estimate x*', ((st.a + st.b) / 2).toFixed(5)]];
      else if (sc.type === 'quad') rd = [['parabola vertex', vertex(Pr.f, st).toFixed(5)], ['bracket width', (Math.max(st.p1, st.p2, st.p3) - Math.min(st.p1, st.p2, st.p3)).toFixed(5)]];
      else rd = [['f\u2032(x)', Pr.d(st.x).toFixed(5)], ['x', st.x.toFixed(5)]];
      ctx.textAlign = 'left';
      for (var r = 0; r < rd.length; r++) {
        var bx0 = m.l + 4 + r * 170;
        ctx.font = '400 11.5px ' + SANS; ctx.fillStyle = MUTED; ctx.fillText(rd[r][0], bx0, H - 34);
        ctx.font = '500 17px ' + SANS; ctx.fillStyle = '#fff'; ctx.fillText(rd[r][1], bx0, H - 13);
      }
      var kk = reveal < 1 ? 0 : Math.round(sf);
      ctx.textAlign = 'right'; ctx.font = '400 11.5px ' + SANS; ctx.fillStyle = MUTED; ctx.fillText('step', W - m.r - 4, H - 34);
      ctx.font = '500 17px ' + SANS; ctx.fillStyle = '#fff'; ctx.fillText(kk + ' / ' + (S.length - 1), W - m.r - 4, H - 13);
    }
  }

  function loop(ts) {
    requestAnimationFrame(loop);
    if (!vis || document.hidden) { last = null; return; }
    if (last === null) last = ts;
    var dt = Math.min(64, ts - last); last = ts;
    var sc = SC[keys[idx]];
    if (!reduce) {
      t += dt;
      if (t > total(sc)) { if (keys.length > 1 && o.autoplay) set((idx + 1) % keys.length); else t = 0; }
    }
    draw();
  }

  if (o.chips) {
    keys.forEach(function (k, i) {
      var b = document.createElement('button'); b.type = 'button'; b.textContent = SC[k].name;
      b.onclick = function () { set(i); }; o.chips.appendChild(b); chips.push(b);
    });
  }
  size();
  if (window.ResizeObserver) new ResizeObserver(function () { size(); draw(); }).observe(canvas.parentNode);
  else window.addEventListener('resize', function () { size(); draw(); });
  if (window.IntersectionObserver) new IntersectionObserver(function (e) { vis = e[0].isIntersecting; }, { threshold: 0.05 }).observe(canvas);
  set(0);
  requestAnimationFrame(loop);
}

window.SAY = { Stage: Stage, scenes: SC };
})();
"""

IFRAME_BASE = """
<!doctype html><html><head><meta charset="utf-8">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Geist:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box} html,body{margin:0;background:transparent;font-family:'Geist',system-ui,sans-serif;color:#F6EDF4}
%%CSS%%
</style></head><body>%%BODY%%<script>%%ENGINE%%</script><script>%%INIT%%</script></body></html>
"""

HERO_CSS = """
.wrap{border:1px solid rgba(255,255,255,.12);border-radius:22px;overflow:hidden;
  background:linear-gradient(180deg,rgba(255,255,255,.06),rgba(255,255,255,.015));box-shadow:0 30px 90px rgba(0,0,0,.45)}
canvas{display:block;width:100%}
.chips{display:flex;gap:8px;padding:6px 16px 16px;overflow-x:auto;white-space:nowrap;scrollbar-width:none}
.chips::-webkit-scrollbar{display:none}
.chips button{font:500 12.5px 'Geist',sans-serif;color:#B7A5B6;background:transparent;border:1px solid rgba(255,255,255,.16);
  border-radius:999px;padding:7px 14px;cursor:pointer;transition:all .18s ease}
.chips button:hover{color:#fff;border-color:rgba(255,255,255,.4)}
.chips button.on{color:#fff;border-color:#FF4D8D;background:rgba(255,77,141,.18)}
.chips button:focus-visible{outline:2px solid #FF7AB0;outline-offset:2px}
"""
HERO_BODY = '<div class="wrap"><canvas id="c"></canvas><div class="chips" id="chips"></div></div>'
HERO_INIT = """
new SAY.Stage(document.getElementById('c'), ['golden','newton','gd','quad'],
  {h: 400, hud: true, formulas: true, autoplay: true, chips: document.getElementById('chips')});
"""

GALLERY_CSS = """
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.panel{border:1px solid rgba(255,255,255,.11);border-radius:20px;padding:20px 18px 16px;
  background:linear-gradient(180deg,rgba(255,255,255,.05),rgba(255,255,255,.015))}
.panel h3{font:400 1.7rem 'Instrument Serif',Georgia,serif;margin:0 0 6px;color:#fff}
.panel p{font-size:13.5px;line-height:1.55;color:#B7A5B6;margin:0 0 10px;min-height:62px}
.cv{margin:0 -4px}
canvas{display:block;width:100%}
.panel small{display:block;margin-top:8px;font-size:12px;color:#FF7AB0;line-height:1.5}
@media(max-width:760px){.grid{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;gap:12px;scrollbar-width:none}
  .panel{flex:0 0 84%;scroll-snap-align:start}}
@media(max-width:1000px) and (min-width:761px){.panel p{min-height:84px}}
"""
GALLERY_BODY = """
<div class="grid">
 <div class="panel"><h3>Interval methods</h3>
  <p>Shrink a bracket around the minimum. Each step throws away the part that cannot contain it.</p>
  <div class="cv"><canvas id="g1"></canvas></div>
  <small>Bisection, trisection, dichotomous, Fibonacci, golden section</small></div>
 <div class="panel"><h3>Derivative methods</h3>
  <p>Follow the slope. The curvature tells Newton how far to jump, and gradient descent takes a fixed step downhill.</p>
  <div class="cv"><canvas id="g2"></canvas></div>
  <small>Newton–Raphson, secant, gradient descent</small></div>
 <div class="panel"><h3>Interpolation methods</h3>
  <p>Fit a simple curve through a few points, then jump straight to its lowest point.</p>
  <div class="cv"><canvas id="g3"></canvas></div>
  <small>Quadratic and cubic interpolation</small></div>
</div>
"""
GALLERY_INIT = """
new SAY.Stage(document.getElementById('g1'), ['bis'],     {h: 230, hud: false});
new SAY.Stage(document.getElementById('g2'), ['newton2'], {h: 230, hud: false});
new SAY.Stage(document.getElementById('g3'), ['quad2'],   {h: 230, hud: false});
"""


def html_frame(markup: str, height: int) -> None:
    """Show a self-contained HTML page. st.components.v1.html is being removed, so use st.iframe when present."""
    if hasattr(st, "iframe"):
        st.iframe(markup, height=height)
    else:  # older Streamlit
        components.html(markup, height=height)


def iframe_html(css: str, body: str, init: str) -> str:
    return (IFRAME_BASE.replace("%%CSS%%", css).replace("%%BODY%%", body)
            .replace("%%ENGINE%%", ENGINE_JS).replace("%%INIT%%", init))


# ─────────────────────────────────────────────
# A real iteration table for the preview (package if available, plain Python otherwise)
# ─────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def sample_rows(n: int = 8):
    import math
    f = lambda x: x * math.sin(x)
    try:
        import SAYrekha as say
        solver = say.Golden_Search_Method()
        with contextlib.redirect_stdout(io.StringIO()):
            solver.solve("x*sin(x)", I=[3.5, 6.0], iter_max=60, tol=1e-6)
        df = solver.df.head(n)
        return [(k + 1, r.a, r.x1, r.x2, r.b) for k, r in enumerate(df.itertuples())]
    except Exception:
        rho = (3 - math.sqrt(5)) / 2
        a, b, rows = 3.5, 6.0, []
        for k in range(n):
            x1, x2 = a + rho * (b - a), a + (1 - rho) * (b - a)
            rows.append((k + 1, a, x1, x2, b))
            if f(x1) < f(x2):
                b = x2
            else:
                a = x1
        return rows


def table_html() -> str:
    body = ""
    for i, (k, a, x1, x2, b) in enumerate(sample_rows()):
        body += (f'<tr class="r" style="--i:{i}"><td>{k}</td><td>{a:.5f}</td><td>{x1:.5f}</td>'
                 f'<td>{x2:.5f}</td><td>{b:.5f}</td><td class="w">{b - a:.5f}</td></tr>')
    return flat(f"""
        <div class="sheet">
          <div class="sheet-cap">Golden section search on f(x) = x·sin(x), starting from [3.5, 6]</div>
          <table class="tbl">
            <thead><tr><th>Step</th><th>a</th><th>x₁</th><th>x₂</th><th>b</th><th>b − a</th></tr></thead>
            <tbody>{body}</tbody>
          </table>
        </div>""")


# ─────────────────────────────────────────────
# Layout helpers
# ─────────────────────────────────────────────
def columns(spec, **kwargs):
    try:
        return st.columns(spec, **kwargs)
    except TypeError:  # older Streamlit without vertical_alignment
        kwargs.pop("vertical_alignment", None)
        return st.columns(spec, **kwargs)


def launch(label: str, key: str):
    if st.button(label, type="primary", key=key):
        try:
            st.switch_page(OPTIMIZER_PAGE)
        except Exception as error:
            st.error(
                f"Navigation error: {type(error).__name__}: {error}"
            )


def section(title: str, lead: str = "", sec_id: str = "", top: bool = True) -> None:
    ident = f' id="{sec_id}"' if sec_id else ""
    cls = "sec" if top else "sec0"
    lead_html = f'<p class="sec-lead">{lead}</p>' if lead else ""
    st.markdown(f'<div class="{cls}"{ident}><h2 class="sec-title">{title}</h2>{lead_html}</div>',
                unsafe_allow_html=True)


ICON_GMAIL = "M24 5.457v13.909c0 .904-.732 1.636-1.636 1.636h-3.819V11.73L12 16.64l-6.545-4.91v9.273H1.636A1.636 1.636 0 0 1 0 19.366V5.457c0-2.023 2.309-3.178 3.927-1.964L5.455 4.64 12 9.548l6.545-4.91 1.528-1.145C21.69 2.28 24 3.434 24 5.457z"
ICON_LINKEDIN = "M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"
ICON_GITHUB = "M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12"


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def clean_url(url: str):
    """Only ever link to http(s) addresses, whatever was typed into CREATORS."""
    url = (url or "").strip()
    if not url:
        return None
    return url if re.match(r"^https?://", url, re.I) else "https://" + url.lstrip("/:")


def pill(href: str, label: str, icon: str, external: bool = True) -> str:
    target = ' target="_blank" rel="noopener noreferrer"' if external else ""
    return (f'<a href="{html.escape(href, quote=True)}"{target}>'
            f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{icon}"/></svg>{html.escape(label)}</a>')


def contact_links(person: dict) -> str:
    """Gmail, LinkedIn and GitHub pills for one creator. A missing or empty field simply hides that link."""
    out = []
    email = (person.get("gmail") or "").strip()
    if EMAIL_RE.match(email):
        out.append(pill("mailto:" + email, "Gmail", ICON_GMAIL, external=False))
    for key, label, icon in (("linkedin", "LinkedIn", ICON_LINKEDIN), ("github", "GitHub", ICON_GITHUB)):
        url = clean_url(person.get(key))
        if url:
            out.append(pill(url, label, icon))
    return f'<div class="links">{"".join(out)}</div>' if out else ""


# ─────────────────────────────────────────────
# Suggestion box: saved to a file, and optionally emailed
# ─────────────────────────────────────────────
# SAYREKHA_SUGGESTION_FILE moves the file (for example onto a persistent disk when the app is deployed).
try:
    _APP_DIR = Path(__file__).resolve().parent
except NameError:  # pragma: no cover
    _APP_DIR = Path.cwd()
SUGGESTION_FILE = Path(os.environ.get("SAYREKHA_SUGGESTION_FILE", _APP_DIR / "suggestions.jsonl"))
TOPICS = ["A new feature or method", "Something is wrong or confusing", "An example or explanation to add",
          "Design or wording", "Something else"]
MAX_PER_SESSION = 3


@st.cache_resource
def _suggestion_lock():
    return threading.Lock()


@contextmanager
def _file_lock(path: Path):
    """Also lock the file between separate server processes on the same machine."""
    handle = None
    if fcntl is not None:
        try:
            handle = open(path.with_suffix(".lock"), "w")
            fcntl.flock(handle, fcntl.LOCK_EX)
        except OSError:
            handle = None
    try:
        yield
    finally:
        if handle is not None:
            fcntl.flock(handle, fcntl.LOCK_UN)
            handle.close()


def save_suggestion(record: dict) -> bool:
    """Append one suggestion as a line of JSON. Returns False if the file cannot be written."""
    line = json.dumps(record, ensure_ascii=False)          # newlines in the text are escaped, so one line per entry
    try:
        with _suggestion_lock(), _file_lock(SUGGESTION_FILE):
            with open(SUGGESTION_FILE, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        return True
    except OSError:
        return False


def send_by_email(record: dict):
    """Email a suggestion to the creators. Returns None when email is not set up, else True or False.

    To turn it on, create .streamlit/secrets.toml (and never commit it):

        [email]
        host = "smtp.gmail.com"
        port = 465
        user = "sender@gmail.com"
        password = "a Gmail app password"
        to = "creator1@gmail.com, creator2@gmail.com"
    """
    try:
        cfg = st.secrets["email"]
        host, user, password, to = cfg["host"], cfg["user"], cfg["password"], cfg["to"]
        port = int(cfg.get("port", 465))
    except Exception:
        return None
    try:
        msg = EmailMessage()
        msg["Subject"] = f"SAYrekha suggestion: {record['topic']}"
        msg["From"] = user
        msg["To"] = ", ".join(to) if isinstance(to, (list, tuple)) else str(to)
        if record["email"]:
            msg["Reply-To"] = record["email"]
        msg.set_content(f"Topic: {record['topic']}\nFrom: {record['name'] or 'anonymous'}"
                        f" <{record['email'] or 'no email given'}>\nTime: {record['time']}\n\n{record['message']}\n")
        client = smtplib.SMTP_SSL(host, port, timeout=15) if port == 465 else smtplib.SMTP(host, port, timeout=15)
        with client as smtp:
            if port != 465:
                smtp.starttls()
            smtp.login(user, password)
            smtp.send_message(msg)
        return True
    except Exception:
        return False

FORMSPREE_URL = "https://formspree.io/f/mqpbaygd"


def send_to_formspree(record: dict):
    """Post one suggestion to Formspree. Returns True or False, or None if no URL is set."""
    if not FORMSPREE_URL:
        return None
    payload = {
        "topic": record["topic"],
        "message": record["message"],
        "name": record["name"] or "Anonymous",
        "_subject": f"SAYrekha suggestion: {record['topic']}",
    }
    if record["email"]:                      # Formspree uses this as the reply-to address
        payload["email"] = record["email"]
    try:
        reply = requests.post(FORMSPREE_URL, json=payload,
                              headers={"Accept": "application/json"}, timeout=15)
        return reply.ok
    except requests.RequestException:
        return False

def handle_suggestion(topic: str, message: str, name: str, email: str):
    """Check, store and send one suggestion. Returns (level, text) to show the visitor."""
    message, name, email = message.strip(), name.strip(), email.strip()
    if len(message) < 10:
        return "error", "Please write a little more (at least 10 characters) so the creators can act on it."
    if email and not EMAIL_RE.match(email):
        return "error", "That email address does not look right. Leave it empty if you do not want a reply."
    if st.session_state.get("_suggestions_sent", 0) >= MAX_PER_SESSION:
        return "info", "Thank you, your earlier suggestions have been received. Please come back later to send more."
    if message == st.session_state.get("_last_suggestion"):
        return "info", "That one has already been received, thank you."
    record = dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), topic=topic, message=message[:1000],
                  name=name[:80], email=email[:120])
    saved = save_suggestion(record)
    emailed = send_by_email(record)
    forwarded = send_to_formspree(record)
    if saved or emailed or forwarded:
        st.session_state["_suggestions_sent"] = st.session_state.get("_suggestions_sent", 0) + 1
        st.session_state["_last_suggestion"] = message
        return "success", "Suggestion sent! Thank you, the creators will read it."
    return "error", "Sorry, your suggestion could not be saved. Please email the creators directly with the links above."


def suggestion_section():
    section("Help us improve", "Found something confusing, or have an idea? Tell the creators. "
            "Every suggestion is read.")
    left, right = columns([1, 1.35], gap="large")
    with left:
        st.markdown(flat("""
            <ul class="tips">
              <li>Say what you were trying to do and what happened.</li>
              <li>Mention the method and the function you used if it is about a result.</li>
              <li>Ideas for new methods, examples or explanations are very welcome.</li>
            </ul>"""), unsafe_allow_html=True)
        emails = [c["gmail"].strip() for c in CREATORS if EMAIL_RE.match((c.get("gmail") or "").strip())]
        if emails:
            href = "mailto:" + ",".join(emails) + "?subject=" + quote("SAYrekha suggestion")
            st.markdown(f'<div class="mail-direct">Prefer email? '
                        f'<a href="{html.escape(href, quote=True)}">Write to all creators</a>.</div>',
                        unsafe_allow_html=True)
    with right:
        with st.form("suggestions", clear_on_submit=True):
            topic = st.selectbox("What is it about?", TOPICS)
            message = st.text_area("Your suggestion", max_chars=1000, height=150,
                                   placeholder="What would make SAYrekha better for you?")
            c1, c2 = columns(2)
            with c1:
                name = st.text_input("Your name (optional)", max_chars=80)
            with c2:
                email = st.text_input("Email, only if you want a reply (optional)", max_chars=120)
            sent = st.form_submit_button("Send suggestion", type="primary")
        st.caption("Your name and email are used only to reply, and are stored with the suggestion.")
        if sent:
            level, text = handle_suggestion(topic, message, name, email)
            icon = {"success": "✓", "error": "!", "info": "i"}[level]
            st.markdown(
                f'<div class="notice {level}"><span class="ico">{icon}</span>'
                f'<span>{html.escape(text)}</span></div>',
                unsafe_allow_html=True,
            )


# ─────────────────────────────────────────────
# PAGE
# ─────────────────────────────────────────────
st.markdown(CSS, unsafe_allow_html=True)

# ---------- hero ----------
left, right = columns([1, 1.25], gap="large", vertical_alignment="center")
with left:
    st.markdown(flat("""
        <div class="brand">
          <svg viewBox="0 0 34 24" fill="none" aria-hidden="true">
            <path d="M2 3 Q17 38 32 3" stroke="#FF7AB0" stroke-width="2.4" stroke-linecap="round"/>
            <circle cx="17" cy="14.6" r="3" fill="#FF4D8D"/>
          </svg>SAYrekha
        </div>
        <h1 class="h-title">Watch an algorithm <em>find the lowest point.</em></h1>
        <p class="h-sub">SAYrekha runs ten classic one-variable optimization methods and shows you every step:
        the bracket closing in, the full iteration table, and an interactive plot.</p>
    """), unsafe_allow_html=True)
    b1, b2 = columns([1.15, 1], gap="small", vertical_alignment="center")
    with b1:
        launch("Launch the optimizer", key="cta1")
    with b2:
        st.markdown('<a class="ghost" href="#how" target="_self">See how it works</a>', unsafe_allow_html=True)
    st.markdown(flat("""
        <div class="h-stats">
          <div><b>10</b><span>solvers</span></div>
          <div><b>3</b><span>method families</span></div>
          <div><b>2</b><span>outputs per run: table and plot</span></div>
        </div>"""), unsafe_allow_html=True)
with right:
    html_frame(iframe_html(HERO_CSS, HERO_BODY, HERO_INIT), height=470)

# ---------- ticker ----------
items = "".join(f"<span>{html.escape(n)}</span>" for n in METHOD_NAMES)
st.markdown(f'<div class="ticker" aria-label="Methods included"><div class="ticker-track">{items}{items}</div></div>',
            unsafe_allow_html=True)

# ---------- three families ----------
section("Three families, one idea",
        "Every method narrows down where the minimum can be. They differ in what they look at: "
        "the bracket, the slope, or a fitted curve.")
html_frame(iframe_html(GALLERY_CSS, GALLERY_BODY, GALLERY_INIT), height=470)

# ---------- the table ----------
st.markdown('<div class="sec"></div>', unsafe_allow_html=True)
t_left, t_right = columns([1, 1.15], gap="large", vertical_alignment="center")
with t_left:
    section("Nothing is hidden", "Every run gives you the numbers behind the picture, so you can check an algorithm by hand.", top=False)
    st.markdown(flat("""
        <div class="facts">
          <div class="fact"><b>Iteration table</b><span>Every bracket, probe point and function value, one row per step.</span></div>
          <div class="fact"><b>Interactive plot</b><span>Zoom the curve and see each bracket or iterate drawn on it.</span></div>
          <div class="fact"><b>Full control</b><span>Your function, interval or starting points, tolerance, iteration limit and learning rate.</span></div>
        </div>"""), unsafe_allow_html=True)
with t_right:
    st.markdown(table_html(), unsafe_allow_html=True)

# ---------- how it works ----------
section("How it works", sec_id="how")
st.markdown(flat("""
    <div class="steps">
      <div class="step"><div class="n">1</div><h4>Pick a method</h4>
        <p>Choose a family and a method in the sidebar. A short note says what each one needs from your problem.</p></div>
      <div class="step"><div class="n">2</div><h4>Describe the problem</h4>
        <p>Type f(x) with x as the variable, or start from an example. Set the interval or starting points.</p></div>
      <div class="step"><div class="n">3</div><h4>Press Find minimum</h4>
        <p>Get the minimizer, the iteration table and the plot, and download the table as CSV.</p></div>
    </div>"""), unsafe_allow_html=True)

# ---------- about ----------
section("About the project",
        "SAYrekha is an educational and research toolkit that makes classical numerical optimization "
        "visible. Whether you are meeting these algorithms for the first time or comparing how fast "
        "they converge, it gives you a clean place to experiment.")
people = "".join(
    f'<div class="person"><div class="avatar">{html.escape(c["name"][:1].upper())}</div>'
    f'<div><b>{html.escape(c["name"])}</b><span class="role">{html.escape(c["role"])}</span>{contact_links(c)}</div></div>'
    for c in CREATORS
)
st.markdown(f'<div class="people">{people}</div>', unsafe_allow_html=True)

# ---------- suggestion box ----------
suggestion_section()

# ---------- final call to action ----------
st.markdown('<div class="cta"><h2 class="sec-title" style="margin:0 0 .5rem 0">Ready to see it converge?</h2>'
            '<p class="sec-lead" style="margin:0 auto 0 auto">Pick a function, pick a method, and watch it close in.</p></div>',
            unsafe_allow_html=True)
_, mid, _ = columns([1, 1, 1])
with mid:
    launch("Start exploring", key="cta2")
st.markdown(
    '<div class="foot">'
    'Built with Streamlit and powered by the SAYrekha package.<br>'
    '© 2026 Team SAYrekha. All rights reserved.'
    '</div>',
    unsafe_allow_html=True,
)