"""TrustLens Streamlit frontend.

Implements the Information Architecture in Sec. 7 and the Visual
Design System in Sec. 9. Business logic stays in the other app/*
modules; this file only renders state.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from app.pipeline import STAGES, investigate_url
from app.web_utils import InvalidURLError

# --- Colors (Sec. 9.1) ---------------------------------------------------
COLORS = {
    "background": "#F7F9FC",
    "primary_dark": "#0B1220",
    "secondary_navy": "#172033",
    "teal": "#16A085",
    "amber": "#F59E0B",
    "red": "#E05A5A",
    "gray": "#64748B",
    "card_white": "#FFFFFF",
    "border": "#D9E1EA",
}

STATUS_COLOR = {
    "supported": COLORS["teal"],
    "conflict": COLORS["red"],
    "conflicting": COLORS["red"],
    "warning": COLORS["amber"],
    "insufficient": COLORS["gray"],
}

STATUS_LABEL = {
    "supported": "SUPPORTED",
    "conflict": "CONFLICT",
    "conflicting": "CONFLICTING",
    "warning": "WARNING",
    "insufficient": "INSUFFICIENT",
}

st.set_page_config(page_title="TrustLens", page_icon="🔎", layout="centered")

CSS = f"""
<style>
.stApp {{ background-color: {COLORS['background']}; }}
h1, h2, h3 {{ color: {COLORS['primary_dark']}; }}
.tl-badge {{
    display: inline-block; padding: 2px 10px; border-radius: 999px;
    font-size: 0.72rem; font-weight: 600; letter-spacing: 0.03em;
    color: white; margin-right: 8px;
}}
.tl-card {{
    background: {COLORS['card_white']}; border: 1px solid {COLORS['border']};
    border-radius: 10px; padding: 16px 18px; margin-bottom: 12px;
}}
.tl-headline {{
    font-size: 2.0rem; font-weight: 700; color: {COLORS['primary_dark']};
    letter-spacing: -0.01em;
}}
.tl-sub {{ color: {COLORS['gray']}; font-size: 1.0rem; margin-bottom: 1.2rem; }}
.tl-brand {{ color: {COLORS['gray']}; font-size: 0.85rem; font-style: italic; }}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

if "report" not in st.session_state:
    st.session_state.report = None
if "page" not in st.session_state:
    st.session_state.page = "home"


def badge(status: str) -> str:
    color = STATUS_COLOR.get(status, COLORS["gray"])
    label = STATUS_LABEL.get(status, status.upper())
    return f'<span class="tl-badge" style="background:{color}">{label}</span>'


def render_nav():
    cols = st.columns([2, 1, 1, 1])
    with cols[0]:
        st.markdown(f"<div style='font-weight:800;color:{COLORS['primary_dark']};font-size:1.2rem'>TRUSTLENS</div>", unsafe_allow_html=True)
    with cols[1]:
        st.caption("How it works")
    with cols[2]:
        if st.button("Methodology", key="nav_methodology", use_container_width=True):
            st.session_state.page = "methodology"
            st.rerun()
    with cols[3]:
        st.caption("[GitHub](https://github.com/Manas70177/trustlens)")


def render_home():
    render_nav()
    st.markdown("<div class='tl-headline'>DON'T JUST TRUST. CHECK THE EVIDENCE.</div>", unsafe_allow_html=True)
    st.markdown("<div class='tl-sub'>AI-powered evidence analysis for the information you encounter online.</div>", unsafe_allow_html=True)

    with st.form("investigate_form"):
        url = st.text_input("", placeholder="Paste a website URL to investigate", label_visibility="collapsed")
        submitted = st.form_submit_button("CHECK", use_container_width=True)

    st.caption("Evidence · Conflicts · Independent sources")

    if submitted:
        run_investigation(url)

    st.divider()
    st.markdown("**HOW TRUSTLENS WORKS**")
    step_cols = st.columns(4)
    for col, label in zip(step_cols, ["01 Identify", "02 Gather", "03 Compare", "04 Explain"]):
        col.markdown(f"<div class='tl-card' style='text-align:center'>{label}</div>", unsafe_allow_html=True)

    st.divider()
    st.markdown("**TRUST IS A PROCESS, NOT A LABEL**")
    st.caption("Evidence | Independence | Recency | Consistency | Risk")
    st.markdown(f"<div class='tl-brand'>Before you trust it, check the evidence.</div>", unsafe_allow_html=True)


def run_investigation(raw_url: str):
    if not raw_url or not raw_url.strip():
        st.error("Enter a valid public URL.")
        return

    status_box = st.status(f"Investigating: {raw_url}", expanded=True)
    progress_bar = st.progress(0)

    def on_progress(stage_index: int, note: str):
        status_box.update(label=f"{STAGES[stage_index]}...")
        status_box.write(f"{stage_index + 1}. {STAGES[stage_index]} — {note}" if note else f"{stage_index + 1}. {STAGES[stage_index]}")
        progress_bar.progress(int((stage_index + 1) / len(STAGES) * 100))

    try:
        report = investigate_url(raw_url, progress=on_progress)
        status_box.update(label="Investigation complete", state="complete")
        st.session_state.report = report
        st.session_state.page = "report"
        st.rerun()
    except InvalidURLError as exc:
        status_box.update(label="Invalid URL", state="error")
        st.error(str(exc))
    except Exception as exc:  # pragma: no cover - defensive UI guard
        status_box.update(label="Analysis failed", state="error")
        st.error("The investigation could not be completed. Try again.")
        st.caption(f"Details: {exc}")


def score_bar(label: str, value: float):
    color = COLORS["teal"] if value >= 70 else COLORS["amber"] if value >= 45 else COLORS["red"]
    st.markdown(
        f"""
        <div style="margin-bottom:10px">
          <div style="display:flex;justify-content:space-between;font-size:0.9rem;color:{COLORS['primary_dark']}">
            <span>{label}</span><span>{value:.0f}</span>
          </div>
          <div style="background:{COLORS['border']};border-radius:6px;height:8px;overflow:hidden">
            <div style="width:{value}%;background:{color};height:100%"></div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_report():
    render_nav()
    report = st.session_state.report
    if report is None:
        st.info("Run an investigation from Home first.")
        return

    st.markdown("### TRUST REPORT")
    st.write(f"**{report.domain}**")
    st.caption(f"Last checked: {report.checked_at}")

    if not report.reachable:
        st.warning(report.error or "TrustLens could not retrieve the site. No conclusion is made.")

    st.markdown("**Overall evidence confidence**")
    score_bar("Overall", report.overall_score)
    st.markdown(f"<div style='font-size:1.6rem;font-weight:700'>{report.overall_score:.0f}/100</div>", unsafe_allow_html=True)

    st.markdown("&nbsp;", unsafe_allow_html=True)
    for label, value in report.dimensions.items():
        score_bar(label, value)

    st.markdown("**KEY FINDINGS**")
    if not report.findings:
        st.caption("No findings were generated for this investigation.")
    for f in report.findings:
        st.markdown(f"{badge(f.status)} {f.text}", unsafe_allow_html=True)

    st.caption(
        f"{report.total_sources} sources | {report.independent_sources} independent | "
        f"{report.conflict_count} conflicts"
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("Explore Evidence", use_container_width=True):
            st.session_state.page = "explorer"
            st.rerun()
    with col2:
        if st.button("Run Again", use_container_width=True):
            st.session_state.page = "home"
            st.rerun()
    with col3:
        st.button("Copy Report", use_container_width=True, help="Copies findings as plain text (see console/log).")


def render_explorer():
    render_nav()
    report = st.session_state.report
    if report is None:
        st.info("Run an investigation from Home first.")
        return

    st.markdown("### EVIDENCE EXPLORER")

    if not report.claims:
        st.caption("No checkable claims were extracted from this site.")

    for claim in report.claims:
        with st.container():
            st.markdown(f"<div class='tl-card'>", unsafe_allow_html=True)
            st.markdown(f"**CLAIM**  \n\"{claim.claim_text}\"  \n_category: {claim.claim_category}_")

            if claim.supporting_sources or claim.conflicting_sources:
                st.markdown("**EVIDENCE**")
                for s in claim.supporting_sources:
                    st.markdown(f"{badge('supported')} {s}", unsafe_allow_html=True)
                for s in claim.conflicting_sources:
                    st.markdown(f"{badge('conflict')} {s}", unsafe_allow_html=True)
            else:
                st.markdown(f"{badge('insufficient')} No matching external evidence retrieved.", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

    if report.external_sources:
        st.markdown("**ALL SOURCES RETRIEVED**")
        for s in report.external_sources:
            st.markdown(f"- [{s.name}]({s.url}) · `{s.source_type}` · retrieved {s.retrieved_at[:10]}")

    if st.button("Back to Report"):
        st.session_state.page = "report"
        st.rerun()


def render_methodology():
    render_nav()
    st.markdown("### METHODOLOGY")
    st.write(
        "TrustLens computes an experimental evidence-confidence heuristic, "
        "not a probability of legitimacy. A score of 78 means the documented "
        "methodology below produced a 78/100 result -- it does not mean "
        "there is a 78% chance the site is legitimate."
    )
    st.markdown(
        """
        **Trust Confidence** = Identity × 0.25 + Evidence × 0.25 + Consistency × 0.20
        + Recency × 0.15 + Independence × 0.15
        """
    )
    st.markdown(
        "- **Identity** — strength of evidence that the site is what it claims to be.\n"
        "- **Evidence** — quality/relevance of evidence behind important claims.\n"
        "- **Consistency** — agreement or conflict across independent sources.\n"
        "- **Recency** — how current the relevant evidence appears to be.\n"
        "- **Independence** — whether evidence comes from genuinely separate sources."
    )
    st.info(
        "Risk signals indicate patterns that deserve attention. They are not "
        "proof of fraud, illegitimacy, or malicious intent. TrustLens never "
        "requests passwords, OTPs, or other secrets."
    )
    if st.button("Back to Home"):
        st.session_state.page = "home"
        st.rerun()


PAGES = {
    "home": render_home,
    "report": render_report,
    "explorer": render_explorer,
    "methodology": render_methodology,
}

PAGES.get(st.session_state.page, render_home)()
