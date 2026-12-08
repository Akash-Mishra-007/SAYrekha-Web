"""
SAYrekha | Optimizer page

Pick a method family and an algorithm, describe the problem, and read the minimizer,
the iteration table and interactive plots. A comparison button runs every method of
the family on the same problem and names the best one.

Styled to match Home.py (dark plum, pink accents, Instrument Serif + Geist).
"""

import requests
import copy
import contextlib
import html
import inspect
import io
import json
import math
import os
import re
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import streamlit as st
import sympy as sp

import SAYrekha as say

try:
    import fcntl          # file locks (macOS and Linux); without it the in-process lock is used
except ImportError:  # pragma: no cover
    fcntl = None

try:  # used for the live preview and the exact reference minimizer; solvers validate on their own
    from SAYrekha._utils import _parse_function
except Exception:  # pragma: no cover
    _parse_function = None

HOME_PAGE = "home_page.py"

# ─────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="SAYrekha | Optimizer",
    page_icon="📐",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─────────────────────────────────────────────
# Styling (same tokens as Home.py)
# ─────────────────────────────────────────────
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Geist:wght@300;400;500;600&display=swap');

:root {
    --bg: #0D0710;
    --line: rgba(255, 255, 255, 0.10);
    --text: #F6EDF4;
    --muted: #B7A5B6;
    --rose: #FF4D8D;
    --rose-2: #FF7AB0;
    --ok: #5EE0A0;
    --warn: #FFC46B;
    --bad: #FF8A8A;
    --serif: 'Instrument Serif', Georgia, 'Times New Roman', serif;
    --sans: 'Geist', system-ui, -apple-system, 'Segoe UI', sans-serif;
}

.stApp {
    background:
        radial-gradient(900px 520px at 90% -8%, rgba(255, 77, 141, 0.20), transparent 62%),
        radial-gradient(700px 480px at -8% 38%, rgba(183, 156, 255, 0.12), transparent 62%),
        linear-gradient(rgba(255, 255, 255, 0.03) 1px, transparent 1px) 0 0 / 44px 44px,
        linear-gradient(90deg, rgba(255, 255, 255, 0.03) 1px, transparent 1px) 0 0 / 44px 44px,
        var(--bg);
    color: var(--text);
    font-family: var(--sans);
}
.block-container { max-width: 1120px; padding-top: 1.6rem; padding-bottom: 3rem; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"], #MainMenu, footer { display: none !important; visibility: hidden; }
/* the page has its own navigation, so the sidebar and its toggle stay out of the way */
[data-testid="stSidebar"], [data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapsedControl"] { display: none !important; }

h1, h2, h3, h4 { font-family: var(--serif) !important; font-weight: 400 !important; color: #fff !important; letter-spacing: -0.01em; }
h3 { font-size: 2rem !important; }
p, li, label, [data-testid="stWidgetLabel"] p, [data-testid="stCaptionContainer"] { color: var(--muted); }
hr { border: 0; border-top: 1px solid var(--line); margin: 1.6rem 0; }
.katex { color: var(--text); }

/* ---------- header ---------- */
.brand { display: flex; align-items: center; gap: 0.55rem; font-family: var(--serif); font-size: 1.5rem; color: #fff; }
.brand svg { width: 30px; height: 21px; }
.page-title { font-family: var(--serif); font-weight: 400; color: #fff; font-size: clamp(2.8rem, 5vw, 4.2rem); line-height: 1; letter-spacing: -0.02em; margin: 0 0 0.6rem 0; }
.page-title em { color: var(--rose-2); }
.page-sub { color: var(--muted); font-size: 1.08rem; line-height: 1.6; max-width: 34rem; margin: 0 0 1.8rem 0; }
.fam-label { color: var(--muted); font-size: 0.86rem; margin: 0 0 0.35rem 0; }
.sec-label { font-family: var(--serif); font-size: 1.55rem; color: #fff; margin: 1.6rem 0 0.3rem 0; }

/* ---------- inputs ---------- */
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="input"] > div,
[data-baseweb="select"] > div, [data-baseweb="textarea"] {
    background: rgba(255, 255, 255, 0.05) !important; border-radius: 10px !important;
    border-color: rgba(255, 255, 255, 0.16) !important;
}
.stTextInput input, .stNumberInput input, [data-baseweb="select"] div {
    color: var(--text) !important; -webkit-text-fill-color: var(--text) !important; caret-color: var(--rose-2);
    background-color: transparent !important;
}
.stTextInput input::placeholder, .stNumberInput input::placeholder { color: rgba(246, 237, 244, 0.4) !important; -webkit-text-fill-color: rgba(246, 237, 244, 0.4) !important; }
.stNumberInput button { color: var(--text) !important; background: transparent !important; }
.stNumberInput:has(input:disabled) { opacity: 0.42; }
[data-baseweb="input"]:focus-within, [data-baseweb="base-input"]:focus-within, [data-baseweb="select"] > div:focus-within {
    border-color: var(--rose) !important; box-shadow: 0 0 0 3px rgba(255, 77, 141, 0.25) !important;
}
[data-baseweb="popover"] ul { background: #1B0F21 !important; }
[data-baseweb="popover"] li { color: var(--text) !important; }
[data-baseweb="popover"] li:hover, [data-baseweb="popover"] li[aria-selected="true"] { background: rgba(255, 77, 141, 0.18) !important; }
[data-testid="stSlider"] [role="slider"] { background: var(--rose) !important; }

[data-testid="stButtonGroup"] button {
    background: rgba(255, 255, 255, 0.05) !important; color: var(--muted) !important;
    border: 1px solid rgba(255, 255, 255, 0.16) !important; font-weight: 500; padding: 0.5rem 1.2rem;
}
[data-testid="stButtonGroup"] button:hover { color: #fff !important; border-color: var(--rose-2) !important; }
[data-testid="stButtonGroup"] button[kind$="Active"], [data-testid="stButtonGroup"] button[aria-checked="true"], [data-testid="stButtonGroup"] button[aria-pressed="true"] {
    background: rgba(255, 77, 141, 0.2) !important; color: #fff !important; border-color: var(--rose) !important;
}

/* ---------- buttons ---------- */
.stButton > button, .stDownloadButton > button {
    font-family: var(--sans); font-weight: 600; border-radius: 999px; padding: 0.65rem 1.7rem;
    transition: transform 0.12s ease, box-shadow 0.2s ease, border-color 0.2s ease, background 0.2s ease;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #FF4D8D, #E0267A); color: #fff; border: 0;
    box-shadow: 0 10px 32px rgba(255, 77, 141, 0.36);
}
.stButton > button[kind="primary"]:hover { box-shadow: 0 14px 42px rgba(255, 77, 141, 0.54); transform: translateY(-2px); color: #fff; }
.stButton > button[kind="secondary"], .stDownloadButton > button {
    background: transparent; color: var(--text); border: 1px solid rgba(255, 255, 255, 0.24);
}
.stButton > button[kind="secondary"]:hover, .stDownloadButton > button:hover { border-color: var(--rose-2); background: rgba(255, 77, 141, 0.1); color: #fff; }
.stButton > button:active { transform: translateY(1px); }
.stButton > button:focus-visible, .stDownloadButton > button:focus-visible { outline: 3px solid rgba(255, 122, 176, 0.6); outline-offset: 3px; }

/* ---------- method cards ---------- */
.info-box { border-left: 3px solid var(--rose); padding: 0.3rem 0 0.3rem 1.1rem; margin: 0 0 1.6rem 0; color: var(--muted); font-size: 1rem; line-height: 1.65; max-width: 46rem; }
.info-box b { color: #fff; font-weight: 600; }
.method-badge { display: inline-block; padding: 0.3rem 0.95rem; border-radius: 999px; margin: 0.3rem 0 0.5rem 0; font-size: 0.86rem; font-weight: 600; color: var(--rose-2); background: rgba(255, 77, 141, 0.14); border: 1px solid rgba(255, 77, 141, 0.4); }
.fx-error { color: var(--rose-2); font-size: 0.9rem; padding: 0.2rem 0 0.8rem 0; }

/* ---------- live preview hints ---------- */
.hints { margin: 0.2rem 0 0.8rem 0; }
.hint { font-size: 0.9rem; padding: 0.12rem 0 0.12rem 1.3rem; position: relative; color: var(--muted); line-height: 1.5; }
.hint::before { position: absolute; left: 0; font-weight: 700; }
.hint.ok::before { content: "✓"; color: var(--ok); }
.hint.warn::before { content: "!"; color: var(--warn); }

/* ---------- results ---------- */
.status { display: flex; align-items: center; gap: 0.55rem; font-weight: 500; margin: 0.2rem 0 1rem 0; color: var(--text); }
.status .led { width: 0.7rem; height: 0.7rem; border-radius: 50%; display: inline-block; }
.status.ok .led { background: var(--ok); box-shadow: 0 0 12px var(--ok); }
.status.warn .led { background: var(--warn); box-shadow: 0 0 12px var(--warn); }
.stats { display: grid; grid-template-columns: 1.6fr 1.3fr 0.8fr 1.1fr; border: 1px solid var(--line); border-radius: 16px; overflow: hidden; margin-bottom: 1.4rem; background: rgba(255, 255, 255, 0.035); }
.stat { padding: 1.05rem 1.3rem; border-right: 1px solid var(--line); min-width: 0; }
.stat:last-child { border-right: 0; }
.stat .k { font-size: 0.82rem; color: var(--muted); margin-bottom: 0.25rem; }
.stat .v { font-family: var(--serif); font-size: 1.7rem; color: #fff; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; line-height: 1.15; }
.stat.key .v { font-size: 2.3rem; }
.stat.key .v::after { content: ""; display: inline-block; width: 0.5rem; height: 0.5rem; margin-left: 0.55rem; border-radius: 50%; background: var(--rose); box-shadow: 0 0 12px var(--rose); vertical-align: middle; }

.tbl-wrap { max-height: 400px; overflow: auto; border: 1px solid var(--line); border-radius: 14px; background: rgba(255, 255, 255, 0.03); }
.tbl { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; font-size: 0.93rem; }
.tbl th { position: sticky; top: 0; background: #1B0F21; text-align: right; font-weight: 500; color: var(--muted); font-size: 0.82rem; padding: 0.6rem 0.9rem; border-bottom: 1px solid var(--line); }
.tbl td { text-align: right; padding: 0.45rem 0.9rem; color: var(--text); border-bottom: 1px solid rgba(255, 255, 255, 0.05); }
.tbl th:first-child, .tbl td:first-child { text-align: left; color: var(--muted); }
.tbl tr:hover td { background: rgba(255, 77, 141, 0.07); }

/* comparison */
.best { display: flex; flex-wrap: wrap; align-items: center; gap: 0.4rem 2rem; padding: 1.3rem 1.6rem; margin-bottom: 1.2rem; border-radius: 18px; border: 1px solid rgba(255, 77, 141, 0.5); background: linear-gradient(135deg, rgba(255, 77, 141, 0.2), rgba(255, 77, 141, 0.04)); }
.best .tag { font-size: 0.8rem; font-weight: 600; color: var(--rose-2); }
.best .name { font-family: var(--serif); font-size: 2.4rem; line-height: 1.05; color: #fff; }
.best .why { color: var(--muted); font-size: 0.95rem; line-height: 1.55; flex: 1 1 18rem; }
.best .why b { color: #fff; font-weight: 600; }
.tbl.cmp td, .tbl.cmp th { padding: 0.75rem 1rem; }
.tbl.cmp th:first-child, .tbl.cmp td:first-child, .tbl.cmp th:last-child, .tbl.cmp td:last-child { text-align: left; color: #fff; }
.tbl.cmp td:last-child { color: var(--muted); font-size: 0.88rem; }
.tbl.cmp tr.best-row td { background: rgba(255, 77, 141, 0.12); }
.tbl.cmp tr.dim td { color: var(--muted); }
.pill { display: inline-block; margin-left: 0.5rem; padding: 0.05rem 0.6rem; border-radius: 999px; font-size: 0.74rem; font-weight: 600; color: #fff; background: var(--rose); vertical-align: middle; }
.chip { display: inline-block; padding: 0.1rem 0.6rem; border-radius: 999px; font-size: 0.8rem; font-weight: 500; margin-right: 0.4rem; }
.chip.ok { color: var(--ok); background: rgba(94, 224, 160, 0.12); }
.chip.warn { color: var(--warn); background: rgba(255, 196, 107, 0.12); }
.chip.bad { color: var(--bad); background: rgba(255, 138, 138, 0.12); }
.bar { height: 4px; border-radius: 2px; margin-top: 5px; margin-left: auto; background: linear-gradient(90deg, #B8185F, #FF9BC6); min-width: 4px; }
.note { color: var(--muted); font-size: 0.86rem; line-height: 1.55; margin-top: 0.7rem; }

[data-baseweb="tab-list"] { gap: 0.4rem; border-bottom: 1px solid var(--line); }
[data-baseweb="tab"] { color: var(--muted) !important; font-weight: 500; }
[data-baseweb="tab"][aria-selected="true"] { color: #fff !important; }
[data-baseweb="tab-highlight"] { background: var(--rose) !important; }
[data-testid="stAlert"] { background: rgba(255, 77, 141, 0.09) !important; border: 1px solid rgba(255, 77, 141, 0.35); border-radius: 12px; }
[data-testid="stAlert"] p { color: var(--text); }

.footer { text-align: center; color: var(--muted); font-size: 0.88rem; margin-top: 4rem; padding-top: 1.4rem; border-top: 1px solid var(--line); }
.footer code { color: var(--rose-2); background: rgba(255, 77, 141, 0.1); }
.visits { display: inline-flex; align-items: baseline; gap: 0.7rem; margin-top: 1.1rem; padding: 0.4rem 1.2rem; border: 1px solid rgba(255, 122, 176, 0.35); border-radius: 999px; background: rgba(255, 77, 141, 0.08); }
.visits b { font-family: var(--serif); font-weight: 400; font-size: 1.45rem; color: #fff; font-variant-numeric: tabular-nums; }

@media (max-width: 800px) {
    .stats { grid-template-columns: 1fr 1fr; }
    .stat { border-bottom: 1px solid var(--line); }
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

</style>
"""

st.markdown(CSS, unsafe_allow_html=True)

BRAND_SVG = (
    '<svg viewBox="0 0 34 24" fill="none" aria-hidden="true">'
    '<path d="M2 3 Q17 38 32 3" stroke="#FF7AB0" stroke-width="2.4" stroke-linecap="round"/>'
    '<circle cx="17" cy="14.6" r="3" fill="#FF4D8D"/></svg>'
)


# ─────────────────────────────────────────────
# Small helpers
# ─────────────────────────────────────────────
def flat(markup: str) -> str:
    """Strip indentation: Markdown would turn indented HTML into a code block."""
    return " ".join(line.strip() for line in markup.splitlines() if line.strip())


def stretch(fn, *args, **kwargs):
    """Make an element fill its width on both old and new Streamlit versions."""
    if "width" in inspect.signature(fn).parameters:
        kwargs["width"] = "stretch"
    else:
        kwargs["use_container_width"] = True
    return fn(*args, **kwargs)


def columns(spec, **kwargs):
    try:
        return st.columns(spec, **kwargs)
    except TypeError:  # older Streamlit without vertical_alignment
        kwargs.pop("vertical_alignment", None)
        return st.columns(spec, **kwargs)


def num(value, digits=8):
    return f"{value:.{digits}g}"


def esc(text) -> str:
    return html.escape(str(text))


# ─────────────────────────────────────────────
# Methods: one place that says what every algorithm is and which inputs it uses
# ─────────────────────────────────────────────
@dataclass(frozen=True)
class Method:
    label: str
    cls: object
    call: str        # which solve() signature to use
    fields: tuple    # inputs this method reads
    desc: str


FAMILIES = ["Interval Based Methods", "Derivative Based Methods", "Interpolation Based Methods"]

FAMILY_INFO = {
    FAMILIES[0]: "<b>Interval-based methods</b> locate the minimum of a unimodal function by successively reducing a "
                 "closed interval that is guaranteed to contain the optimum. Most need only function evaluations; "
                 "bisection also uses the sign of f′.",
    FAMILIES[1]: "<b>Derivative-based methods</b> use first (and sometimes second) derivative information to move toward "
                 "a stationary point. They generally converge faster than derivative-free methods when the function is "
                 "smooth and a good starting point is available.",
    FAMILIES[2]: "<b>Interpolation-based methods</b> fit a low-degree polynomial (quadratic or cubic) through a few "
                 "evaluated points and use the analytic minimum of that polynomial as the next iterate. They can be "
                 "very efficient for smooth unimodal functions.",
}

METHODS = {
    FAMILIES[0]: [
        Method("Bisection Method", say.interval.Bisection_Method_Optimizer, "interval", ("a", "b"),
               "Halves the interval each step using the sign of f′ at the midpoint. Needs f′(a) ≤ 0 ≤ f′(b)."),
        Method("Dichotomous Search", say.interval.Dichotomous_Search_Method, "interval", ("a", "b"),
               "Places two close evaluation points around the midpoint and discards the worse half of the interval."),
        Method("Fibonacci Search", say.interval.Fibonacci_Method, "interval", ("a", "b"),
               "Uses Fibonacci numbers to place evaluation points, giving the smallest final interval for a given number of evaluations."),
        Method("Golden Section Search", say.interval.Golden_Search_Method, "interval", ("a", "b"),
               "Uses the golden ratio to shrink the interval with only one new function evaluation per iteration."),
        Method("Trisection Method", say.interval.Trisection_Method, "interval", ("a", "b"),
               "Divides the interval into three equal parts and discards the third that cannot contain the optimum."),
    ],
    FAMILIES[1]: [
        Method("Gradient Descent", say.derivative.Gradient_Descent_Method, "gradient", ("x0", "eta"),
               "Moves opposite to the derivative with a fixed learning rate η until the step becomes small."),
        Method("Newton-Raphson", say.derivative.Newton_Method, "newton", ("a", "b", "x0"),
               "Uses the first and second derivatives for quadratic convergence near the solution. The start point must lie inside the interval."),
        Method("Secant Method", say.derivative.Secant_Method, "secant", ("x0", "x1"),
               "Estimates the curvature from two successive points, so it needs two starting guesses but no second derivative."),
    ],
    FAMILIES[2]: [
        Method("Quadratic Interpolation", say.interpolation.Quadratic_Interpolation_Method, "quadratic", ("p1", "p2", "p3"),
               "Fits a parabola through three points and moves to its vertex. The middle point must have the lowest value."),
        Method("Cubic Interpolation", say.interpolation.Cubic_Interpolation_Method, "interval", ("a", "b"),
               "Uses f and f′ at both ends to build a cubic whose minimum becomes the next estimate. Needs f′(a) ≤ 0 ≤ f′(b)."),
    ],
}

# Every input of a family is shown once, so the comparison can run all of its methods.
FAMILY_FIELDS = {
    FAMILIES[0]: ("a", "b"),
    FAMILIES[1]: ("a", "b", "x0", "x1", "eta"),
    FAMILIES[2]: ("a", "b", "p1", "p2", "p3"),
}
FIELD_LABELS = {
    "a": "Left endpoint  a", "b": "Right endpoint  b",
    "x0": "Starting point  x₀", "x1": "Second guess  x₁ (secant)", "eta": "Learning rate  η",
    "p1": "Left point  x₁ (quadratic)", "p2": "Middle point  x₂", "p3": "Right point  x₃",
}
POINT_FIELDS = ("a", "b", "x0", "x1", "p1", "p2", "p3")
ALL_KEYS = ("fun", "a", "b", "x0", "x1", "eta", "p1", "p2", "p3", "iter_max", "tol")
TOLERANCES = [1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 1e-7, 1e-8, 1e-9, 1e-10]

# Ready-made problems. Every one of them works with every method.
PRESETS = {
    "Custom (keep my inputs)": None,
    "Cubic well: x³ − 4x + 7": dict(
        fun="x**3 - 4*x + 7", a=0.0, b=5.0, x0=2.0, x1=3.0, eta=0.05, p1=0.0, p2=1.0, p3=5.0),
    "Parabola: x² − 4x + 7": dict(
        fun="x**2 - 4*x + 7", a=0.0, b=5.0, x0=0.5, x1=1.5, eta=0.1, p1=0.0, p2=1.0, p3=5.0),
    "Exponential: eˣ − 2x": dict(
        fun="exp(x) - 2*x", a=-3.0, b=3.0, x0=0.0, x1=1.0, eta=0.2, p1=-3.0, p2=0.0, p3=3.0),
    "Oscillation: x·sin(x)": dict(
        fun="x*sin(x)", a=4.0, b=6.0, x0=4.5, x1=5.5, eta=0.1, p1=4.0, p2=5.0, p3=6.0),
    "Double well: x⁴ − 3x² + x": dict(
        fun="x**4 - 3*x**2 + x", a=0.5, b=2.0, x0=1.5, x1=1.8, eta=0.02, p1=0.5, p2=1.2, p3=2.0),
    "Domain limit: x − 3·ln(x)": dict(
        fun="x - 3*log(x)", a=1.0, b=6.0, x0=2.0, x1=4.0, eta=0.5, p1=1.0, p2=3.5, p3=6.0),
}
DEFAULT_PRESET = "Cubic well: x³ − 4x + 7"


def init_state():
    """Fill every input once, and keep it alive when its widget is not drawn.

    Streamlit forgets a widget's value in a run where the widget is not on screen (for example
    the learning rate while a different family is selected). Re-assigning the value at the
    top of each run prevents that, so inputs survive switching methods.
    """
    for key, value in PRESETS[DEFAULT_PRESET].items():
        st.session_state.setdefault(key, value)
    st.session_state.setdefault("iter_max", 100)
    st.session_state.setdefault("tol", 1e-6)
    st.session_state.setdefault("preset", DEFAULT_PRESET)
    for key in (*ALL_KEYS, "preset"):
        st.session_state[key] = st.session_state[key]


def apply_preset():
    values = PRESETS[st.session_state["preset"]]
    if values:
        st.session_state.update(values)
    st.session_state.pop("outcome", None)


def set_interval(lo, hi, star):
    """Button callback: apply the suggested interval to every input that uses it."""
    st.session_state.update(a=lo, b=hi, p1=lo, p2=star, p3=hi)
    st.session_state.pop("outcome", None)


# ─────────────────────────────────────────────
# Numerics shared by the preview, the step view and the convergence plots
# ─────────────────────────────────────────────
def safe_curve(f, xs):
    """Evaluate f on an array for plotting: constants are broadcast, bad points become NaN."""
    xs = np.asarray(xs, dtype=float)
    try:
        with np.errstate(all="ignore"):
            y = np.asarray(f(xs))
    except Exception:
        y = np.array([_scalar(f, v) for v in xs.ravel()]).reshape(xs.shape)
    if np.iscomplexobj(y):
        y = np.where(np.imag(y) == 0, np.real(y), np.nan)
    y = y.astype(float)
    if y.shape != xs.shape:
        y = np.full(xs.shape, float(np.ravel(y)[0]))
    y[~np.isfinite(y)] = np.nan
    return y


def _scalar(f, v):
    try:
        with np.errstate(all="ignore"):
            out = complex(f(np.float64(v)))
        return out.real if out.imag == 0 and np.isfinite(out.real) else np.nan
    except Exception:
        return np.nan


def pt(f, x):
    return _scalar(f, x)


def pad_range(values, frac=0.15):
    lo, hi = float(np.min(values)), float(np.max(values))
    pad = frac * (hi - lo) if hi > lo else max(1.0, 0.25 * abs(lo))
    return lo - pad, hi + pad


@st.cache_data(show_spinner=False)
def reference_minimizer(fun_text: str, guess: float):
    """High-precision stationary point near `guess`, used as the exact answer for error plots."""
    if _parse_function is None:
        return None
    try:
        x, exp, _ = _parse_function(fun_text)
        root = float(sp.nsolve(sp.diff(exp, x), x, guess, prec=30))
        return root if abs(root - guess) <= 1e-3 * (1 + abs(guess)) else None
    except Exception:
        return None


def kind_of(df):
    """Which algorithm produced this iteration table (the columns give it away)."""
    c = set(df.columns)
    if {"a", "b"} <= c and "x_new" not in c:
        return "interval"
    if {"a", "b", "x_new"} <= c:
        return "cubic"
    if "x_old" in c:
        return "newton"
    if "x3" in c:
        return "quad"
    if {"x0", "x1"} <= c:
        return "secant"
    if "x0" in c:
        return "gd"
    return None


def iterates(solver):
    """The sequence of estimates x_0, x_1, ... of one run."""
    df, kind = solver.df, kind_of(solver.df)
    if df.empty or kind is None:
        return [solver.least]
    if kind == "interval":
        return ((df["a"] + df["b"]) / 2).tolist() + [solver.least]
    if kind == "cubic":
        return [(df["a"].iloc[0] + df["b"].iloc[0]) / 2] + df["x_new"].tolist()
    if kind == "newton":
        return [df["x_old"].iloc[0]] + df["x_new"].tolist()
    if kind == "quad":
        return [df["x2"].iloc[0]] + df["x_new"].tolist()
    if kind == "secant":
        return [df["x0"].iloc[0], df["x1"].iloc[0]] + df["x_new"].tolist()
    return [df["x0"].iloc[0]] + df["x_new"].tolist()


def error_series(solver, ref):
    """(iteration numbers, errors) of one run.

    Interval methods: half the bracket width, a guaranteed bound on the error.
    Other methods: the distance from the estimate to the exact minimizer `ref`.
    """
    df, kind = solver.df, kind_of(solver.df)
    if df.empty or kind is None:
        return [], []
    if kind == "interval":
        errs = ((df["b"] - df["a"]) / 2).tolist()
        return list(range(1, len(errs) + 1)), errs
    seq = iterates(solver)
    errs = [abs(v - ref) for v in seq]
    return list(range(0, len(errs))), errs


def describe_rate(errs):
    """One sentence on how fast the error shrinks, from the last few iterations."""
    e = [v for v in errs if v > 1e-13]
    if len(e) < 3:
        return None
    ratios = [e[i + 1] / e[i] for i in range(len(e) - 1)]
    orders = []
    for i in range(max(1, len(e) - 5), len(e) - 1):
        d1, d0 = math.log(e[i + 1] / e[i]), math.log(e[i] / e[i - 1])
        if d0 != 0 and math.isfinite(d1 / d0):
            orders.append(d1 / d0)
    p = float(np.median(orders)) if orders else 1.0
    if p > 1.25:
        return f"Superlinear: the error behaves like order {p:.2f}, so each step gains more digits than the last."
    r = float(np.median(ratios[-6:]))
    return f"Linear: the error shrinks by a factor of about {r:.2f} each iteration."


# ─────────────────────────────────────────────
# Figures (all share one dark pink look)
# ─────────────────────────────────────────────
SERIF = "Instrument Serif, Georgia, serif"
SANS = "Geist, system-ui, sans-serif"
PINKS = ["#FF4D8D", "#FF9BC6", "#E0267A", "#FFC9DE", "#B8185F", "#FF7AB0"]
DASHES = ["solid", "dash", "dot", "dashdot", "longdash", "solid"]
SYMBOLS = ["circle", "diamond", "square", "triangle-up", "cross", "x"]
DEEP_PINK, LIGHT_PINK = (190, 24, 93), (255, 170, 205)
BLUE_RGBA = re.compile(r"rgba\(\s*0,\s*150,\s*255,\s*([0-9.]+)\s*\)")


def style_layout(fig, height=420, title=None):
    axis = dict(
        gridcolor="rgba(255,255,255,0.08)", zerolinecolor="rgba(255,255,255,0.22)",
        linecolor="rgba(255,255,255,0.25)", tickfont=dict(family=SANS, color="#B7A5B6"),
        title_font=dict(family=SERIF, size=20, color="#F6EDF4"),
    )
    layout = dict(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(255,255,255,0.03)",
        font=dict(family=SANS, color="#F6EDF4"),
        legend=dict(bgcolor="rgba(23,14,27,0.85)", bordercolor="rgba(255,122,176,0.35)", borderwidth=1,
                    font=dict(family=SANS, size=12, color="#F6EDF4")),
        hoverlabel=dict(bgcolor="#2A1230", bordercolor="#FF7AB0", font=dict(family=SANS, color="#FFFFFF")),
        modebar=dict(bgcolor="rgba(0,0,0,0)", color="#B7A5B6", activecolor="#FF7AB0"),
        height=height, margin=dict(l=10, r=10, t=70 if title else 20, b=10),
    )
    # Only touch the title when there is one. Passing title=None would erase the title a solver
    # already set, and a title with a font but no text is drawn by Plotly as "undefined".
    if title:
        layout["title"] = dict(text=title, font=dict(family=SERIF, size=26, color="#FFFFFF"))
    fig.update_layout(**layout)
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    return fig


def pink_shade(t: float):
    """Deep rose at t = 0, light pink at t = 1."""
    t = min(max(t, 0.0), 1.0)
    return tuple(round(d + (l - d) * t) for d, l in zip(DEEP_PINK, LIGHT_PINK))


def fx_label(exp) -> str:
    """Readable f(x) for a legend (the package puts raw LaTeX there)."""
    text = sp.pretty(exp, use_unicode=True, wrap_line=False)
    if "\n" in text:  # fractions, roots, ...: fall back to a one-line form
        text = str(exp).replace("**", "^")
        text = re.sub(r"(\d)\*(?=[A-Za-z(])", r"\1", text).replace("*", "·")
        sup = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")
        text = re.sub(r"\^(-?\d+)", lambda m: m.group(1).translate(sup), text)
    return "f(x) = " + text


def theme_figure(fig, exp=None):
    """Recolor the solver's own Plotly figure from blue and white to the dark pink theme."""
    style_layout(fig, height=520)
    if fig.layout.title.text:      # keep the title the solver wrote, just restyle it
        fig.update_layout(title_font=dict(family=SERIF, size=26, color="#FFFFFF"), margin=dict(l=10, r=10, t=70, b=10))
    else:                          # nothing to show: drop the title instead of letting Plotly print "undefined"
        fig.update_layout(title=None, margin=dict(l=10, r=10, t=20, b=10))
    for tr in fig.data:
        if tr.name == "Minimum":
            tr.marker.color = "#FFFFFF"
            tr.marker.line = dict(color="#FF4D8D", width=2)
        elif getattr(tr, "fill", None) == "tozeroy" and isinstance(tr.fillcolor, str):
            hit = BLUE_RGBA.fullmatch(tr.fillcolor.strip())
            t = (float(hit.group(1)) - 0.05) / 0.40 if hit else 1.0
            r, g, b = pink_shade(t)
            tr.fillcolor = f"rgba({r}, {g}, {b}, {0.16 + 0.44 * min(max(t, 0), 1):.3f})"
        elif getattr(tr, "mode", "") == "lines" and tr.line is not None:
            tr.line.color = "#FF9BC6"
            if exp is not None and str(tr.name).startswith("f(x)"):
                tr.name = fx_label(exp)
        elif getattr(tr, "marker", None) is not None and isinstance(tr.marker.color, str):
            hit = BLUE_RGBA.fullmatch(tr.marker.color.strip())
            t = (float(hit.group(1)) - 0.4) / 0.6 if hit else 1.0
            r, g, b = pink_shade(t)
            tr.marker.color = f"rgb({r}, {g}, {b})"
            tr.marker.line = dict(color="#FFFFFF", width=1.2)
    for shape in fig.layout.shapes:
        shape.line.color = "#FF7AB0"
    return fig


def add_curve(fig, f, lo, hi, name="f(x)"):
    xs = np.linspace(lo, hi, 500)
    fig.add_trace(go.Scatter(x=xs, y=safe_curve(f, xs), mode="lines", name=name,
                             line=dict(color="#FF9BC6", width=2.6),
                             hovertemplate="x: %{x:.4f}<br>f(x): %{y:.4f}<extra></extra>"))


def add_points(fig, f, xs, name, color, size=10, symbol="circle", fill=None, line_color="#FFFFFF"):
    xs = [x for x in xs if x is not None and np.isfinite(x)]
    if not xs:
        return
    fig.add_trace(go.Scatter(
        x=xs, y=[pt(f, x) for x in xs], mode="markers", name=name,
        marker=dict(color=fill or color, size=size, symbol=symbol, line=dict(color=line_color, width=1.6)),
        hovertemplate=f"<b>{name}</b><br>x: %{{x:.5f}}<br>f(x): %{{y:.5f}}<extra></extra>"))


def lagrange(f, xs, t):
    ys = [pt(f, v) for v in xs]
    out = np.zeros_like(t, dtype=float)
    for i in range(len(xs)):
        term = np.full_like(t, ys[i], dtype=float)
        for j in range(len(xs)):
            if j != i:
                term = term * (t - xs[j]) / (xs[i] - xs[j])
        out += term
    return out


def step_figure(solver, k):
    """The curve with the state of the algorithm at iteration k (1-based)."""
    df, kind, f = solver.df, kind_of(solver.df), solver.fun
    row = df.iloc[k - 1]
    seq = iterates(solver)
    span_vals = list(seq) + list(getattr(solver, "I", []) or [])
    lo, hi = pad_range(span_vals, 0.12)
    fig = go.Figure()
    add_curve(fig, f, lo, hi)

    if kind in ("interval", "cubic"):
        a, b = float(row["a"]), float(row["b"])
        fig.add_vrect(x0=a, x1=b, fillcolor="rgba(255,77,141,0.22)", line_width=0)
        for edge in (a, b):
            fig.add_vline(x=edge, line=dict(color="#FF7AB0", width=1.2, dash="dash"))
        if kind == "interval":
            probes = [float(row["Mid"])] if "Mid" in df.columns else [float(row["x1"]), float(row["x2"])]
            add_points(fig, f, probes, "Probe points", "#FFFFFF", 11, fill="#14091A")
        else:
            add_points(fig, f, [a, b], "Bracket ends", "#FFFFFF", 11, fill="#14091A")
            add_points(fig, f, [float(row["x_new"])], "Cubic minimizer", "#FF4D8D", 12, "diamond")
        note = f"Bracket [{a:.5f}, {b:.5f}], width {b - a:.3e}."
    elif kind == "newton":
        x0, x1 = float(row["x_old"]), float(row["x_new"])
        x_sym = next(iter(solver.exp.free_symbols), sp.Symbol("x"))
        d1 = sp.lambdify(x_sym, sp.diff(solver.exp, x_sym), "numpy")
        d2 = sp.lambdify(x_sym, sp.diff(solver.exp, x_sym, 2), "numpy")
        f0, g, h = pt(f, x0), float(d1(x0)), float(d2(x0))
        span = (hi - lo) * 0.28
        t = np.linspace(max(lo, x0 - span), min(hi, x0 + span), 120)
        fig.add_trace(go.Scatter(x=t, y=f0 + g * (t - x0) + 0.5 * h * (t - x0) ** 2, mode="lines",
                                 name="Local quadratic model", line=dict(color="#FFC9DE", width=1.6, dash="dash")))
        add_points(fig, f, seq[:k - 1] if k > 1 else [], "Earlier points", "#FF9BC6", 6)
        add_points(fig, f, [x0], "Current point", "#FF4D8D", 13)
        add_points(fig, f, [x1], "Next point", "#FFFFFF", 11, fill="#14091A")
        fig.add_annotation(x=x1, y=pt(f, x1), ax=x0, ay=f0, xref="x", yref="y", axref="x", ayref="y",
                           showarrow=True, arrowhead=3, arrowwidth=2, arrowcolor="#FF9BC6", text="")
        note = f"From x = {x0:.5f} the model's lowest point is x = {x1:.5f} (f′ = {g:.4g}, f″ = {h:.4g})."
    elif kind in ("secant", "gd"):
        if kind == "secant":
            xa, xb, xn = float(row["x0"]), float(row["x1"]), float(row["x_new"])
            add_points(fig, f, [xa, xb], "Two latest points", "#FFFFFF", 11, fill="#14091A")
            cur = xb
            note = f"The secant through x = {xa:.5f} and x = {xb:.5f} points to x = {xn:.5f}."
        else:
            cur, xn = float(row["x0"]), float(row["x_new"])
            slope = float(row["f'(x0)"])
            note = f"Gradient step: x moves from {cur:.5f} to {xn:.5f} (f′ = {slope:.4g})."
        add_points(fig, f, seq[:k] if kind == "gd" else seq[:k + 1], "Earlier points", "#FF9BC6", 6)
        add_points(fig, f, [cur], "Current point", "#FF4D8D", 13)
        add_points(fig, f, [xn], "Next point", "#FFFFFF", 11, fill="#14091A")
        fig.add_annotation(x=xn, y=pt(f, xn), ax=cur, ay=pt(f, cur), xref="x", yref="y", axref="x", ayref="y",
                           showarrow=True, arrowhead=3, arrowwidth=2, arrowcolor="#FF9BC6", text="")
    else:  # quadratic interpolation
        p = [float(row["x1"]), float(row["x2"]), float(row["x3"])]
        xn = float(row["x_new"])
        t = np.linspace(min(p) - 0.1 * (max(p) - min(p)), max(p) + 0.1 * (max(p) - min(p)), 200)
        fig.add_trace(go.Scatter(x=t, y=lagrange(f, p, t), mode="lines", name="Parabola through the 3 points",
                                 line=dict(color="#FFC9DE", width=1.6, dash="dash")))
        add_points(fig, f, p, "The three points", "#FFFFFF", 11, fill="#14091A")
        fig.add_trace(go.Scatter(x=[xn], y=[float(lagrange(f, p, np.array([xn]))[0])], mode="markers",
                                 name="Parabola vertex", marker=dict(color="#FF4D8D", size=12, symbol="diamond",
                                                                     line=dict(color="#FFFFFF", width=1.6))))
        note = f"Points {p[0]:.5f}, {p[1]:.5f}, {p[2]:.5f}; the parabola's lowest point is x = {xn:.5f}."

    # zoom the y-axis to where the algorithm works: the lower part of the curve, plus every visited point
    y = safe_curve(f, np.linspace(lo, hi, 300))
    visited = [pt(f, v) for v in seq]
    visited = [v for v in visited if np.isfinite(v)]
    if np.isfinite(y).any():
        ylo = min(np.nanmin(y), min(visited)) if visited else np.nanmin(y)
        yhi = max(np.nanpercentile(y, 70), max(visited)) if visited else np.nanpercentile(y, 70)
        pad = 0.10 * (yhi - ylo if yhi > ylo else 1.0)
        fig.update_yaxes(range=[ylo - pad, yhi + pad])
    fig.update_xaxes(title_text="x", range=[lo, hi])
    fig.update_yaxes(title_text="f(x)")
    style_layout(fig, height=440, title=f"Iteration {k} of {len(df)}")
    return fig, note

def animated_figure(solver, frame_ms=900, max_frames=60):
    """Every iteration as an animation frame, with Play / Pause / Reset buttons and a scrubber.

    Plotly replays the frames in the browser, so nothing reruns while it plays.
    Very long runs are thinned to `max_frames` evenly spaced iterations (the last one is kept).
    """
    n = len(solver.df)
    ks = list(range(1, n + 1))
    if n > max_frames:
        ks = sorted({int(round(v)) for v in np.linspace(1, n, max_frames)})
    built = [(k, *step_figure(solver, k)) for k in ks]          # (k, figure, note)

    # every frame must hold the same traces in the same order, so missing ones become empty traces
    templates = {}
    for _, fig, _ in built:
        for tr in fig.data:
            templates.setdefault(tr.name, tr)
    order = list(templates)

    def traces_for(fig):
        have = {tr.name: tr for tr in fig.data}
        out = []
        for name in order:
            if name in have:
                out.append(have[name])
            else:
                blank = copy.deepcopy(templates[name])
                blank.x, blank.y = [], []
                out.append(blank)
        return out

    def layout_for(k, fig, note):
        label = dict(xref="paper", yref="paper", x=0, y=1.02, xanchor="left", yanchor="bottom",
                     showarrow=False, align="left", text=f"<b>Iteration {k} of {n}</b>  ·  {note}",
                     font=dict(family=SANS, size=14, color="#F6EDF4"))
        return dict(shapes=list(fig.layout.shapes), annotations=list(fig.layout.annotations) + [label])

    names = [str(k) for k, _, _ in built]
    frames = [go.Frame(name=str(k), data=traces_for(fig), layout=layout_for(k, fig, note))
              for k, fig, note in built]
    k0, fig0, note0 = built[0]
    base = go.Figure(data=traces_for(fig0), layout=fig0.layout, frames=frames)
    base.update_layout(title=None, height=620, margin=dict(l=10, r=10, t=140, b=130),
                       **layout_for(k0, fig0, note0))

    def button(label, args, x, filled):
        return dict(type="buttons", direction="left", x=x, y=1.22, xanchor="left", yanchor="bottom",
                    showactive=False, borderwidth=1,
                    bgcolor="#FF4D8D" if filled else "rgba(0,0,0,0)",
                    bordercolor="#FF4D8D" if filled else "rgba(255,255,255,0.35)",
                    font=dict(family=SANS, size=14, color="#FFFFFF"),
                    pad=dict(l=16, r=16, t=7, b=7),
                    buttons=[dict(label=label, method="animate", args=args)])

    stop = dict(frame=dict(duration=0, redraw=True), transition=dict(duration=0), mode="immediate")
    play_args = [names, dict(frame=dict(duration=frame_ms, redraw=True), transition=dict(duration=0),
                             fromcurrent=False, mode="immediate")]
    pause_args = [[None], dict(frame=dict(duration=0, redraw=False), transition=dict(duration=0), mode="immediate")]

    slider = dict(
        active=0, x=0, y=0, xanchor="left", yanchor="top", len=1.0, pad=dict(t=64, b=0),
        bgcolor="rgba(255,255,255,0.12)", activebgcolor="#FF4D8D",
        bordercolor="rgba(255,255,255,0.18)", borderwidth=1,
        tickcolor="rgba(0,0,0,0)", ticklen=0, font=dict(color="rgba(0,0,0,0)", size=1),
        currentvalue=dict(visible=False),
        steps=[dict(method="animate", label=nm, args=[[nm], stop]) for nm in names])

    base.update_layout(
        updatemenus=[button("▶  Play", play_args, 0.0, True),
                     button("⏸  Pause", pause_args, 0.105, False),
                     button("↺  Reset", [[names[0]], stop], 0.215, False)],
        sliders=[slider])
    return base

def rate_figure(series, best_label=None, title="How fast the error shrinks"):
    """series: {label: (iterations, errors)} on a log scale."""
    fig = go.Figure()
    for i, (label, (xs, errs)) in enumerate(series.items()):
        errs = np.array(errs, dtype=float)
        errs[~(errs > 0)] = np.nan
        is_best = label == best_label
        fig.add_trace(go.Scatter(
            x=xs, y=errs, mode="lines+markers", name=label + ("  (best)" if is_best else ""),
            line=dict(color=PINKS[i % len(PINKS)], width=3.4 if is_best else 2, dash=DASHES[i % len(DASHES)]),
            marker=dict(size=7, symbol=SYMBOLS[i % len(SYMBOLS)], color=PINKS[i % len(PINKS)]),
            hovertemplate="iteration %{x}<br>error %{y:.3e}<extra>" + label + "</extra>"))
    fig.update_yaxes(type="log", title_text="Error (log scale)", exponentformat="e")
    fig.update_xaxes(title_text="Iteration", dtick=None)
    return style_layout(fig, height=440, title=title)


# ─────────────────────────────────────────────
# Live preview of the problem
# ─────────────────────────────────────────────
def count_minima(y):
    """Number of interior local minima in a sampled curve."""
    y = y[np.isfinite(y)]
    if len(y) < 5:
        return 0
    d = np.sign(np.diff(y))
    d = d[d != 0]
    return int(np.sum((d[:-1] < 0) & (d[1:] > 0)))


def analyze(m, v, f, d1, d2):
    """Plain-language checks of the inputs for the selected method: [(level, text)]."""
    out = []
    fields = m.fields
    if "a" in fields and "b" in fields and v["a"] < v["b"]:
        a, b = v["a"], v["b"]
        xs = np.linspace(a, b, 600)
        y = safe_curve(f, xs)
        if np.isnan(y).any():
            out.append(("warn", "f is undefined at some points of [a, b] (for example log or sqrt of a negative number)."))
        needs_bracket = m.label in ("Bisection Method", "Cubic Interpolation")
        if needs_bracket:
            da, db = pt(d1, a), pt(d1, b)
            if np.isfinite(da) and np.isfinite(db):
                if da <= 0 <= db:
                    out.append(("ok", f"f′(a) = {da:.4g} ≤ 0 ≤ f′(b) = {db:.4g}: a minimum is bracketed."))
                else:
                    out.append(("warn", f"f′(a) = {da:.4g}, f′(b) = {db:.4g}: this interval does not bracket a minimum "
                                        "(it needs f′(a) ≤ 0 ≤ f′(b))."))
        elif m.call == "interval":
            n = count_minima(y)
            if n == 1:
                out.append(("ok", "f has a single minimum inside [a, b], so the method can find it."))
            elif n == 0:
                out.append(("warn", "f has no interior minimum on [a, b]: the lowest value is at an end of the interval."))
            else:
                out.append(("warn", f"f has {n} local minima on [a, b]. The method will find one of them, "
                                    "not necessarily the lowest."))
    if m.call == "newton":
        x0 = v["x0"]
        if not (v["a"] <= x0 <= v["b"]):
            out.append(("warn", "The starting point x₀ lies outside [a, b]."))
        else:
            h = pt(d2, x0)
            if np.isfinite(h) and h == 0:
                out.append(("warn", "f″(x₀) = 0, so the first Newton step is undefined. Choose another start."))
            elif np.isfinite(h) and h < 0:
                out.append(("warn", f"f″(x₀) = {h:.4g} < 0: from here Newton moves toward a maximum."))
            elif np.isfinite(h):
                out.append(("ok", f"f″(x₀) = {h:.4g} > 0: the first step heads toward a minimum."))
    if m.call == "secant" and v["x0"] == v["x1"]:
        out.append(("warn", "The two starting points must be different."))
    if m.call == "gradient" and v["eta"] <= 0:
        out.append(("warn", "The learning rate must be positive."))
    if m.call == "quadratic":
        p1, p2, p3 = v["p1"], v["p2"], v["p3"]
        if not (p1 < p2 < p3):
            out.append(("warn", "The points must satisfy x₁ < x₂ < x₃."))
        else:
            f1, f2, f3 = pt(f, p1), pt(f, p2), pt(f, p3)
            if f2 < f1 and f2 < f3:
                out.append(("ok", "The middle point has the lowest value, so the parabola opens upward."))
            elif np.isfinite(f1 + f2 + f3):
                out.append(("warn", "The middle point must have the lowest value of the three."))
    return out


def suggest_interval(f, d1, a, b):
    """Look around [a, b] for a minimum and return a bracketing interval (lo, hi, x*) or None."""
    span = max(b - a, 1.0)
    c = (a + b) / 2
    xs = np.linspace(c - 2.5 * span, c + 2.5 * span, 2001)
    y = safe_curve(f, xs)
    dy = np.diff(y)
    idx = [i for i in range(len(dy) - 1) if dy[i] < 0 < dy[i + 1]]
    if not idx:
        return None
    i = min(idx, key=lambda j: abs(xs[j + 1] - c))
    star = float(xs[i + 1])
    w = 0.25 * span
    for _ in range(14):
        lo, hi = star - w, star + w
        da, db = pt(d1, lo), pt(d1, hi)
        if np.isfinite(da) and np.isfinite(db) and da < 0 < db:
            r_lo, r_hi, r_star = round(lo, 4), round(hi, 4), round(star, 4)
            da2, db2 = pt(d1, r_lo), pt(d1, r_hi)
            if np.isfinite(da2) and np.isfinite(db2) and da2 < 0 < db2:
                return r_lo, r_hi, r_star
            return lo, hi, star
        w /= 2
    return None


def render_preview(slot, m, v):
    """Fill the preview container: typeset f(x), checks of the inputs, and the curve with the inputs on it."""
    with slot:
        text = v["fun"]
        if _parse_function is None or not text.strip():
            return
        try:
            x_sym, exp, f = _parse_function(text)
        except ValueError as err:
            st.markdown(f'<div class="fx-error">{esc(err)}</div>', unsafe_allow_html=True)
            return
        st.latex(r"f(x) = " + sp.latex(exp))
        d1 = sp.lambdify(x_sym, sp.diff(exp, x_sym), "numpy")
        d2 = sp.lambdify(x_sym, sp.diff(exp, x_sym, 2), "numpy")

        hints = analyze(m, v, f, d1, d2)
        if hints:
            st.markdown('<div class="hints">' + "".join(f'<div class="hint {lvl}">{esc(t)}</div>' for lvl, t in hints)
                        + "</div>", unsafe_allow_html=True)
        if any(lvl == "warn" for lvl, _ in hints) and "a" in m.fields and "b" in m.fields and v["a"] < v["b"]:
            sug = suggest_interval(f, d1, v["a"], v["b"])
            if sug:
                lo, hi, star = sug
                st.button(f"Use suggested interval [{lo:g}, {hi:g}]", key="suggest", on_click=set_interval,
                          args=(lo, hi, star), help=f"A minimum of f sits near x = {star:g}.")

        used = [v[k] for k in m.fields if k in POINT_FIELDS]
        lo, hi = pad_range(used, 0.25) if len(set(used)) > 1 else ((used[0] - 3, used[0] + 3) if used else (-5, 5))
        fig = go.Figure()
        add_curve(fig, f, lo, hi)
        if "a" in m.fields and "b" in m.fields and v["a"] < v["b"]:
            fig.add_vrect(x0=v["a"], x1=v["b"], fillcolor="rgba(255,77,141,0.18)", line_width=0)
            for edge in (v["a"], v["b"]):
                fig.add_vline(x=edge, line=dict(color="#FF7AB0", width=1.2, dash="dash"))
        marks = [(k, v[k]) for k in m.fields if k in ("x0", "x1", "p1", "p2", "p3")]
        if marks:
            names = {"x0": "x₀", "x1": "x₁", "p1": "x₁", "p2": "x₂", "p3": "x₃"}
            fig.add_trace(go.Scatter(
                x=[val for _, val in marks], y=[pt(f, val) for _, val in marks], mode="markers+text",
                text=[names[k] for k, _ in marks], textposition="top center", textfont=dict(color="#FFFFFF", family=SERIF, size=16),
                marker=dict(color="#FF4D8D", size=12, line=dict(color="#FFFFFF", width=1.6)),
                name="Starting points", hovertemplate="x: %{x:.4f}<br>f(x): %{y:.4f}<extra></extra>"))
        fig.update_xaxes(title_text="x", range=[lo, hi])
        fig.update_yaxes(title_text="f(x)")
        style_layout(fig, height=300)
        fig.update_layout(showlegend=False)
        stretch(st.plotly_chart, fig, key="preview_chart")


# ─────────────────────────────────────────────
# Running solvers
# ─────────────────────────────────────────────
def call_solver(m, solver, v):
    kw = dict(iter_max=int(v["iter_max"]), tol=float(v["tol"]))
    fun = v["fun"]
    if m.call == "interval":
        solver.solve(fun, I=[v["a"], v["b"]], **kw)
    elif m.call == "newton":
        solver.solve(fun, I=[v["a"], v["b"]], x0=v["x0"], **kw)
    elif m.call == "secant":
        solver.solve(fun, x0=v["x0"], x1=v["x1"], **kw)
    elif m.call == "gradient":
        solver.solve(fun, x0=v["x0"], eta=v["eta"], **kw)
    else:  # quadratic
        solver.solve(fun, I=[v["p1"], v["p2"], v["p3"]], **kw)


def run_one(m, v):
    solver = m.cls()
    with contextlib.redirect_stdout(io.StringIO()):
        call_solver(m, solver, v)
    return solver


def run_single(m, v):
    with st.spinner(f"Running {m.label}…"):
        try:
            solver = run_one(m, v)
            with contextlib.redirect_stdout(io.StringIO()):
                fig = theme_figure(solver.get_plot(), solver.exp)
            outcome = dict(kind="single", method=m.label, ok=True, solver=solver, fig=fig, fun=v["fun"])
        except Exception as err:  # the solvers raise ValueError / ZeroDivisionError with readable messages
            outcome = dict(kind="single", method=m.label, ok=False, error=err)
    st.session_state["outcome"] = outcome
    st.session_state["run_id"] = st.session_state.get("run_id", 0) + 1


def run_compare(family, v):
    rows = []
    with st.spinner("Running every method…"):
        for m in METHODS[family]:
            try:
                s = run_one(m, v)
                rows.append(dict(label=m.label, ok=True, solver=s, x=float(s.least), fmin=float(s.min_val),
                                 iters=int(s.n_iter), cvg=bool(s.cvg)))
            except Exception as err:
                rows.append(dict(label=m.label, ok=False, error=str(err)))
    st.session_state["outcome"] = dict(kind="compare", family=family, rows=rows, fun=v["fun"], tol=float(v["tol"]),
                                       iter_max=int(v["iter_max"]))
    st.session_state["run_id"] = st.session_state.get("run_id", 0) + 1


def pick_best(rows, tol):
    """Lowest minimum value among converged runs (ties within rounding), then fewest iterations."""
    good = [r for r in rows if r["ok"] and r["cvg"]]
    if not good:
        return None
    fbest = min(r["fmin"] for r in good)
    ftol = max(1e-6, (10 * tol) ** 2) * (1 + abs(fbest))
    near = [r for r in good if r["fmin"] <= fbest + ftol]
    return min(near, key=lambda r: r["iters"])


# ─────────────────────────────────────────────
# Showing results
# ─────────────────────────────────────────────
def table_html(df) -> str:
    """Render the iteration table in the page's own style (capped for very long runs)."""
    cap = 500
    shown = df.head(cap)
    head = "".join(f"<th>{esc(c)}</th>" for c in shown.columns)
    rows = ""
    for i, row in enumerate(shown.itertuples(index=False), start=1):
        rows += f"<tr><td>{i}</td>" + "".join(f"<td>{val:.8g}</td>" for val in row) + "</tr>"
    note = (f'<p class="note">Showing the first {cap} of {len(df)} rows. The CSV has them all.</p>' if len(df) > cap else "")
    return f'<div class="tbl-wrap"><table class="tbl"><thead><tr><th>Step</th>{head}</tr></thead><tbody>{rows}</tbody></table></div>{note}'


def show_single(res):
    st.subheader("Results")
    if not res["ok"]:
        err = res["error"]
        st.error(f"**{type(err).__name__.replace('Error', ' error')}.** {err}")
        return

    solver, run_id = res["solver"], st.session_state.get("run_id", 0)
    if solver.cvg:
        st.markdown('<div class="status ok"><span class="led"></span>Converged within the tolerance</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="status warn"><span class="led"></span>Stopped before reaching the tolerance</div>', unsafe_allow_html=True)
        st.warning("The iteration limit was reached first, so this is the best estimate so far. "
                   "Raise the maximum iterations, loosen the tolerance, or change the starting values.")

    st.markdown(flat(f"""
        <div class="stats">
          <div class="stat key"><div class="k">Approx. optimum x*</div><div class="v">{num(solver.least)}</div></div>
          <div class="stat"><div class="k">Minimum value f(x*)</div><div class="v">{num(solver.min_val)}</div></div>
          <div class="stat"><div class="k">Iterations</div><div class="v">{solver.n_iter}</div></div>
          <div class="stat"><div class="k">Method</div><div class="v" style="font-size:1.25rem">{esc(res['method'])}</div></div>
        </div>"""), unsafe_allow_html=True)

    tab_plot, tab_step, tab_rate, tab_table, tab_fx = st.tabs(
        ["Convergence plot", "Step through", "Convergence rate", "Iteration history", "Function"])

    with tab_plot:
        stretch(st.plotly_chart, res["fig"], key=f"plot_{run_id}")

    with tab_step:
        n = len(solver.df)
        if n == 0 or kind_of(solver.df) is None:
            st.info("No iterations were needed: the starting interval is already within the tolerance.")
        else:
            speed = st.select_slider("Speed", options=["Slow", "Normal", "Fast"], value="Normal",
                                        key=f"speed_{run_id}")
            frame_ms = {"Slow": 1500, "Normal": 900, "Fast": 450}[speed]
            stretch(st.plotly_chart, animated_figure(solver, frame_ms), key=f"anim_{run_id}_{speed}")
            st.caption("Press ▶ Play to watch the algorithm work, ⏸ to pause, ↺ to start over, "
                        "or drag the pink handle to scrub through the iterations.")
            if n > 1:
                with st.expander("Inspect one iteration"):
                    k = st.slider("Iteration", 1, n, n, key=f"step_{run_id}")
                    fig, note = step_figure(solver, k)
                    stretch(st.plotly_chart, fig, key=f"stepplot_{run_id}")
                    st.caption(note)

    with tab_rate:
        ref = reference_minimizer(res["fun"], float(solver.least))
        xs, errs = error_series(solver, ref if ref is not None else float(solver.least))
        if len(errs) < 2:
            st.info("Too few iterations to show a convergence rate.")
        else:
            stretch(st.plotly_chart, rate_figure({res["method"]: (xs, errs)}), key=f"rate_{run_id}")
            summary = describe_rate(errs)
            if summary:
                st.markdown(f'<div class="note" style="font-size:1rem;color:#F6EDF4">{esc(summary)}</div>', unsafe_allow_html=True)
            kind = kind_of(solver.df)
            st.caption("The error is half the bracket width, a guaranteed bound on the distance to the minimizer."
                       if kind == "interval" else
                       "The error is the distance from each estimate to the exact minimizer"
                       + (" (computed to 30 digits)." if ref is not None else ", taken as the final estimate here."))

    with tab_table:
        df = solver.df
        if df.empty:
            st.info("No iterations were needed: the starting interval is already within the tolerance.")
        else:
            st.markdown(table_html(df), unsafe_allow_html=True)
            out = df.copy()
            out.index = range(1, len(out) + 1)
            out.index.name = "Step"
            try:
                st.download_button("Download table as CSV", out.to_csv().encode("utf-8"),
                                   file_name="iterations.csv", mime="text/csv", on_click="ignore")
            except TypeError:  # older Streamlit: no on_click="ignore"
                st.download_button("Download table as CSV", out.to_csv().encode("utf-8"),
                                   file_name="iterations.csv", mime="text/csv")

    with tab_fx:
        x = next(iter(solver.exp.free_symbols), sp.Symbol("x"))
        st.latex(r"f(x) = " + sp.latex(solver.exp))
        st.latex(r"f'(x) = " + sp.latex(sp.diff(solver.exp, x)))
        st.latex(r"f''(x) = " + sp.latex(sp.diff(solver.exp, x, 2)))
        st.caption("Derivatives are computed symbolically. Not every method uses them.")


def compare_table_html(rows, best, max_iters):
    body = ""
    for r in rows:
        is_best = best is not None and r["label"] == best["label"]
        cls = ' class="best-row"' if is_best else ("" if r["ok"] and r["cvg"] else ' class="dim"')
        name = esc(r["label"]) + ('<span class="pill">Best</span>' if is_best else "")
        if r["ok"]:
            width = max(4, round(100 * r["iters"] / max_iters))
            status = ('<span class="chip ok">Converged</span>' if r["cvg"]
                      else '<span class="chip warn">Hit the iteration limit</span>')
            body += (f"<tr{cls}><td>{name}</td><td>{num(r['x'])}</td><td>{num(r['fmin'])}</td>"
                     f'<td>{r["iters"]}<div class="bar" style="width:{width}%"></div></td><td>{status}</td></tr>')
        else:
            reason = esc(r["error"][:90] + ("…" if len(r["error"]) > 90 else ""))
            body += (f'<tr{cls}><td>{name}</td><td>–</td><td>–</td><td>–</td>'
                     f'<td><span class="chip bad">Failed</span>{reason}</td></tr>')
    return ('<div class="tbl-wrap" style="max-height:none"><table class="tbl cmp"><thead><tr><th>Method</th>'
            '<th>Minimizer x*</th><th>Minimum f(x*)</th><th>Iterations</th><th>Status</th></tr></thead>'
            f"<tbody>{body}</tbody></table></div>")


def show_compare(res):
    rows, tol = res["rows"], res["tol"]
    st.subheader("Method comparison")
    best = pick_best(rows, tol)
    ordered = sorted(rows, key=lambda r: (0 if r["ok"] and r["cvg"] else 1 if r["ok"] else 2,
                                          r["iters"] if r["ok"] else 0))
    if best:
        others = [r for r in rows if r["ok"] and r["cvg"] and r is not best]
        why = ("Lowest minimum value, then fewest iterations among the methods that converged. "
               f"It needed <b>{best['iters']}</b> iterations" + (f", against {min(o['iters'] for o in others)} to "
               f"{max(o['iters'] for o in others)} for the others." if others else "."))
        st.markdown(flat(f"""
            <div class="best"><div><div class="tag">Best method for this problem</div>
            <div class="name">{esc(best['label'])}</div></div><div class="why">{why}<br>
            x* = <b>{num(best['x'])}</b> with f(x*) = <b>{num(best['fmin'])}</b>.</div></div>"""), unsafe_allow_html=True)
    else:
        st.warning("No method converged on this problem. Check the starting values, or look at the Status column "
                   "for what went wrong with each method.")

    max_iters = max([r["iters"] for r in rows if r["ok"]] + [1])
    st.markdown(compare_table_html(ordered, best, max_iters), unsafe_allow_html=True)
    st.markdown('<div class="note">Iterations are not all equal in cost: golden section and Fibonacci reuse one '
                "function value per step, trisection and dichotomous search compute two, and Newton, secant and "
                "bisection also evaluate derivatives. Use the table as a guide, and the plot below for how fast "
                "each method closes in.</div>", unsafe_allow_html=True)

    series = {}
    ref_x = best["x"] if best else next((r["x"] for r in rows if r["ok"]), None)
    ref = reference_minimizer(res["fun"], float(ref_x)) if ref_x is not None else None
    for r in rows:
        if r["ok"]:
            xs, errs = error_series(r["solver"], ref if ref is not None else float(ref_x))
            if len(errs) >= 2:
                series[r["label"]] = (xs, errs)
    if series:
        st.markdown('<div class="sec-label">How fast each method closes in</div>', unsafe_allow_html=True)
        stretch(st.plotly_chart, rate_figure(series, best["label"] if best else None, title=None),
                key=f"cmp_rate_{st.session_state.get('run_id', 0)}")
        st.caption("Straight lines mean linear convergence (the error shrinks by a fixed factor each step); "
                   "curves that bend downward steeply are superlinear. Interval methods show half the bracket width, "
                   "the others the distance to the exact minimizer.")



# ─────────────────────────────────────────────
# Visitor counter
# ─────────────────────────────────────────────
# One number in a small JSON file next to Home.py. It counts every browser session once, however many
# times the page reruns. Set SAYREKHA_VISIT_FILE to keep the file somewhere else, for example on a
# persistent disk when the app is deployed (hosts that reset the disk on restart also reset the count).
try:
    _APP_DIR = Path(__file__).resolve().parent.parent
except NameError:  # pragma: no cover
    _APP_DIR = Path.cwd()
VISIT_FILE = Path(os.environ.get("SAYREKHA_VISIT_FILE", _APP_DIR / "visit_counter.json"))


@st.cache_resource
def _visit_state():
    """One lock and one in-memory fallback shared by every session of this server process."""
    return threading.Lock(), {"count": 0}


def _read_visits(fallback: int) -> int:
    try:
        return max(int(json.loads(VISIT_FILE.read_text())["visits"]), 0)
    except Exception:
        return fallback


@contextmanager
def _file_lock():
    """Also lock the counter between separate server processes on the same machine."""
    handle = None
    if fcntl is not None:
        try:
            handle = open(VISIT_FILE.with_suffix(".lock"), "w")
            fcntl.flock(handle, fcntl.LOCK_EX)
        except OSError:
            handle = None
    try:
        yield
    finally:
        if handle is not None:
            fcntl.flock(handle, fcntl.LOCK_UN)
            handle.close()



def register_visit() -> int:
    """Increment the persistent Supabase visitor counter once per browser session."""

    # Avoid counting Streamlit reruns as additional visits
    if st.session_state.get("_visit_counted"):
        return st.session_state.get("_visit_total", 0)

    try:
        supabase_url = st.secrets["supabase"]["url"].rstrip("/")
        supabase_key = st.secrets["supabase"]["anon_key"]

        response = requests.post(
            f"{supabase_url}/rest/v1/rpc/increment_site_visits",
            headers={
                "apikey": supabase_key,
                "Content-Type": "application/json",
            },
            json={},
            timeout=10,
        )

        response.raise_for_status()

        total = int(response.json())

        # Remember the count for this browser session
        st.session_state["_visit_counted"] = True
        st.session_state["_visit_total"] = total

        return total

    except Exception as error:
        st.warning(f"Visitor counter temporarily unavailable: {error}")
        return 0


# ═════════════════════════════════════════════
# PAGE
# ═════════════════════════════════════════════
init_state()
total_visits = register_visit()

top_left, top_right = columns([3, 1], vertical_alignment="center")
with top_left:
    st.markdown(f'<div class="brand">{BRAND_SVG}SAYrekha</div>', unsafe_allow_html=True)
with top_right:
    if stretch(st.button, "← Back to Home", key="home"):
        try:
            st.switch_page(HOME_PAGE)
        except Exception:
            st.error(f"Could not open `{HOME_PAGE}`. Check that it sits next to the pages folder.")

st.markdown(flat("""
    <h1 class="page-title" style="margin-top:1.6rem">Find the minimum, <em>step by step.</em></h1>
    <p class="page-sub">Choose a method, set the parameters, and explore the results.</p>"""), unsafe_allow_html=True)

st.markdown('<div class="fam-label">Method family</div>', unsafe_allow_html=True)
if hasattr(st, "segmented_control"):
    picked = st.segmented_control("Method family", FAMILIES, default=FAMILIES[0], key="category", label_visibility="collapsed")
else:  # older Streamlit
    picked = st.radio("Method family", FAMILIES, horizontal=True, key="category", label_visibility="collapsed")
# clicking the selected option again clears a segmented control; keep the last choice instead
family = picked or st.session_state.get("_family", FAMILIES[0])
st.session_state["_family"] = family
st.markdown('<div style="height:1rem"></div>', unsafe_allow_html=True)

st.markdown(f'<div class="info-box">{FAMILY_INFO[family]}</div>', unsafe_allow_html=True)

methods = METHODS[family]
by_label = {m.label: m for m in methods}
label = st.selectbox("Select algorithm", list(by_label), key=f"method_{family}")
method = by_label[label]
st.markdown(f'<span class="method-badge">{esc(label)}</span>', unsafe_allow_html=True)
st.caption(method.desc)

# ---------- the problem ----------
st.markdown('<div class="sec-label">The problem</div>', unsafe_allow_html=True)
st.selectbox("Start from an example", list(PRESETS), key="preset", on_change=apply_preset,
             help="Fills in a function and sensible starting values for every method.")
st.text_input("Objective function  f(x)", key="fun", placeholder="e.g. x**2 - 4*x + 7",
              help="Use x as the variable. Examples: x**2 - 4*x + 7, x*sin(x), exp(x) - 2*x, log(x) + 1/x")
preview_slot = st.container()   # filled below, once every input has been read

fields = FAMILY_FIELDS[family]
for start in range(0, len(fields), 3):
    chunk = fields[start:start + 3]
    for col, key in zip(columns(len(chunk)), chunk):
        with col:
            used = key in method.fields
            st.number_input(FIELD_LABELS[key], key=key, format="%g", step=0.01 if key == "eta" else 0.1,
                            disabled=not used,
                            help=None if used else f"Not used by {label}. The comparison uses it for other methods.")
if len(set(fields) - set(method.fields)) > 0:
    st.caption("Dimmed boxes are not used by the selected method. They are used when you compare all methods.")

c1, c2 = columns([1, 2])
with c1:
    st.number_input("Max iterations", min_value=1, max_value=100000, step=10, key="iter_max")
with c2:
    st.select_slider("Tolerance", options=TOLERANCES, format_func=lambda t: f"{t:.0e}", key="tol",
                     help="The search stops when the interval or the step is smaller than this.")

values = {k: st.session_state[k] for k in ALL_KEYS}
render_preview(preview_slot, method, values)

b1, b2 = columns([1, 2], vertical_alignment="center")
with b1:
    go_single = st.button("Find minimum", type="primary", key="solve")
with b2:
    go_compare = st.button(f"Compare all {len(methods)} methods", key="compare",
                           help="Runs every method of this family on the same problem and names the best one.")
if go_single:
    run_single(method, values)
if go_compare:
    run_compare(family, values)

# ---------- results ----------
outcome = st.session_state.get("outcome")
if outcome:
    if outcome["kind"] == "single" and outcome["method"] == label:
        st.markdown("---")
        show_single(outcome)
    elif outcome["kind"] == "compare" and outcome["family"] == family:
        st.markdown("---")
        show_compare(outcome)

st.markdown(
    '<div class="footer">Built with Streamlit and powered by the <b>SAYrekha</b> package.<br>'
    "Write functions in Python syntax, for example <code>x**2 - 4*x + 7</code>.<br>"
    f'<span class="visits"><span>Visitors so far</span><b>{total_visits:,}</b></span></div>',
    unsafe_allow_html=True,
)