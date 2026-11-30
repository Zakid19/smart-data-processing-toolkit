"""Shared visual system for the Smart Data Processing Toolkit UI."""

import streamlit as st


SDPT_CSS = """
<style>
:root {
    --sdpt-bg: #07110e;
    --sdpt-panel: #0d1b16;
    --sdpt-panel-raised: #11231c;
    --sdpt-panel-soft: #102019;
    --sdpt-border: rgba(116, 165, 139, 0.18);
    --sdpt-border-strong: rgba(40, 217, 154, 0.34);
    --sdpt-green: #28d99a;
    --sdpt-green-strong: #18b981;
    --sdpt-green-soft: rgba(40, 217, 154, 0.11);
    --sdpt-text: #e8f4ee;
    --sdpt-muted: #91a99b;
    --sdpt-radius: 16px;
}

html, body, [data-testid="stAppViewContainer"] {
    background: var(--sdpt-bg);
    color: var(--sdpt-text);
}

[data-testid="stAppViewContainer"] {
    background-image:
        radial-gradient(
            ellipse at 12% 0%,
            rgba(28, 135, 91, 0.13),
            transparent 34%
        ),
        radial-gradient(
            ellipse at 94% 8%,
            rgba(31, 107, 83, 0.10),
            transparent 30%
        );
}

[data-testid="stHeader"] {
    background: rgba(7, 17, 14, 0.72);
}

[data-testid="stMainBlockContainer"] {
    max-width: 1440px;
    padding-top: 2.1rem;
    padding-bottom: 3rem;
}

h1, h2, h3, h4, h5, h6,
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li {
    color: var(--sdpt-text);
}

h1 {
    letter-spacing: -0.045em;
    font-weight: 750;
}

h2, h3 {
    letter-spacing: -0.025em;
    font-weight: 680;
}

p, li, label, [data-testid="stCaptionContainer"] {
    line-height: 1.65;
}

[data-testid="stCaptionContainer"] {
    color: var(--sdpt-muted);
}

/* Branding */

.sdpt-brand-strip {
    display: flex;
    align-items: center;
    gap: 12px;
    margin: 0 0 1.1rem 0;
}

.sdpt-brand-mark {
    display: grid;
    place-items: center;
    width: 42px;
    height: 42px;
    border: 1px solid rgba(40, 217, 154, 0.38);
    border-radius: 13px;
    color: #07110e;
    background: linear-gradient(145deg, #48e6ae, #18b981);
    box-shadow: 0 8px 28px rgba(24, 185, 129, 0.18);
    font-size: 15px;
    font-weight: 850;
    letter-spacing: -0.04em;
}

.sdpt-brand-copy {
    display: flex;
    flex-direction: column;
    gap: 2px;
}

.sdpt-brand-copy strong {
    color: var(--sdpt-text);
    font-size: 0.94rem;
    letter-spacing: -0.02em;
}

.sdpt-brand-copy span {
    color: var(--sdpt-muted);
    font-size: 0.72rem;
    letter-spacing: 0.11em;
    text-transform: uppercase;
}

/* Header and page descriptions */

.sdpt-kicker {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 0.65rem;
    color: var(--sdpt-green);
    font-size: 0.72rem;
    font-weight: 750;
    letter-spacing: 0.15em;
    text-transform: uppercase;
}

.sdpt-kicker::before {
    content: "";
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--sdpt-green);
    box-shadow: 0 0 12px rgba(40, 217, 154, 0.7);
}

.sdpt-header-note {
    max-width: 760px;
    margin-top: -0.45rem;
    color: var(--sdpt-muted);
    font-size: 0.96rem;
    line-height: 1.7;
}

.sdpt-section-note {
    max-width: 900px;
    margin: -0.2rem 0 1.1rem 0;
    color: var(--sdpt-muted);
    font-size: 0.92rem;
    line-height: 1.7;
}

/* Sidebar */

[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg,
        #0b1913 0%,
        #08120e 100%
    );
    border-right: 1px solid var(--sdpt-border);
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.25rem;
}

[data-testid="stSidebar"] [data-testid="stRadio"] > label {
    color: var(--sdpt-muted);
    font-size: 0.72rem;
    font-weight: 750;
    letter-spacing: 0.13em;
    text-transform: uppercase;
}

[data-testid="stSidebar"] [role="radiogroup"] {
    gap: 0.35rem;
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    padding: 0.58rem 0.72rem;
    border: 1px solid transparent;
    border-radius: 10px;
    transition:
        background 120ms ease,
        border-color 120ms ease;
}

[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background: rgba(40, 217, 154, 0.07);
    border-color: var(--sdpt-border);
}

[data-testid="stSidebar"]
[role="radiogroup"]
label:has(input:checked) {
    background: var(--sdpt-green-soft);
    border-color: var(--sdpt-border-strong);
}

[data-testid="stSidebar"]
[role="radiogroup"]
label:has(input:checked) p {
    color: var(--sdpt-green);
    font-weight: 700;
}

/* Metric cards */

[data-testid="stMetric"] {
    padding: 1rem 1.05rem;
    border: 1px solid var(--sdpt-border);
    border-radius: var(--sdpt-radius);
    background: linear-gradient(
        145deg,
        rgba(17, 35, 28, 0.96),
        rgba(11, 26, 19, 0.96)
    );
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.12);
}

[data-testid="stMetricLabel"] {
    color: var(--sdpt-muted);
    font-size: 0.78rem;
    font-weight: 650;
}

[data-testid="stMetricValue"] {
    color: var(--sdpt-text);
    font-weight: 760;
    letter-spacing: -0.035em;
}

[data-testid="stMetricDelta"] {
    font-size: 0.76rem;
}

/* Forms and expanders */

[data-testid="stForm"],
[data-testid="stExpander"] {
    border: 1px solid var(--sdpt-border) !important;
    border-radius: var(--sdpt-radius) !important;
    background: rgba(13, 27, 22, 0.72) !important;
}

[data-testid="stForm"] {
    padding: 1.15rem 1.2rem 0.7rem 1.2rem;
}

[data-testid="stExpander"] summary {
    color: var(--sdpt-text);
    font-weight: 650;
}

[data-testid="stExpander"] details {
    border-radius: var(--sdpt-radius);
}

/* Inputs */

.stTextInput input,
.stNumberInput input,
.stTextArea textarea,
[data-baseweb="select"] > div {
    color: var(--sdpt-text) !important;
    background: #0a1711 !important;
    border-color: var(--sdpt-border) !important;
    border-radius: 10px !important;
}

.stTextInput input:focus,
.stNumberInput input:focus,
.stTextArea textarea:focus,
[data-baseweb="select"] > div:focus-within {
    border-color: var(--sdpt-green) !important;
    box-shadow: 0 0 0 1px rgba(40, 217, 154, 0.25) !important;
}

[data-testid="stCheckbox"] label,
[data-testid="stRadio"] label,
[data-testid="stMultiSelect"] label,
[data-testid="stSelectbox"] label {
    color: var(--sdpt-text);
}

/* Buttons */

.stButton > button,
.stDownloadButton > button,
[data-testid="stFormSubmitButton"] > button {
    min-height: 2.65rem;
    border: 1px solid var(--sdpt-border-strong);
    border-radius: 10px;
    font-weight: 700;
    transition:
        transform 120ms ease,
        box-shadow 120ms ease,
        background 120ms ease;
}

.stButton > button[kind="primary"],
[data-testid="stFormSubmitButton"] > button[kind="primary"] {
    color: #04110b;
    background: linear-gradient(135deg, #45e6ad, #20c98d);
    border-color: transparent;
    box-shadow: 0 7px 22px rgba(32, 201, 141, 0.16);
}

.stButton > button:hover,
.stDownloadButton > button:hover,
[data-testid="stFormSubmitButton"] > button:hover {
    transform: translateY(-1px);
    border-color: var(--sdpt-green);
    box-shadow: 0 8px 22px rgba(40, 217, 154, 0.12);
}

/* Upload */

[data-testid="stFileUploader"] section {
    border: 1px dashed rgba(40, 217, 154, 0.42);
    border-radius: var(--sdpt-radius);
    background: rgba(16, 32, 25, 0.72);
}

[data-testid="stFileUploader"] section:hover {
    border-color: var(--sdpt-green);
    background: rgba(40, 217, 154, 0.06);
}

/* Data tables */

[data-testid="stDataFrame"],
[data-testid="stTable"] {
    border: 1px solid var(--sdpt-border);
    border-radius: 12px;
    overflow: hidden;
}

/* Tabs */

[data-testid="stTabs"] [data-baseweb="tab-list"] {
    gap: 0.35rem;
    border-bottom: 1px solid var(--sdpt-border);
}

[data-testid="stTabs"] [data-baseweb="tab"] {
    padding: 0.7rem 1rem;
    color: var(--sdpt-muted);
    border-radius: 9px 9px 0 0;
}

[data-testid="stTabs"] [aria-selected="true"] {
    color: var(--sdpt-green) !important;
    border-bottom-color: var(--sdpt-green) !important;
}

/* General components */

hr {
    border-color: var(--sdpt-border) !important;
}

[data-testid="stAlert"] {
    border-radius: 12px;
    border: 1px solid var(--sdpt-border);
}

code {
    color: #8ceac1 !important;
    background: rgba(40, 217, 154, 0.08) !important;
    border-radius: 5px;
}

/* Responsive layout */

@media (max-width: 900px) {
    [data-testid="stMainBlockContainer"] {
        padding: 1.25rem 1rem 2rem 1rem;
    }

    .sdpt-header-note {
        font-size: 0.9rem;
    }
}

/* Accessibility: respect reduced-motion preferences */

@media (prefers-reduced-motion: reduce) {
    *,
    *::before,
    *::after {
        scroll-behavior: auto !important;
        transition-duration: 0.01ms !important;
        animation-duration: 0.01ms !important;
    }
}
</style>
"""


def apply_theme() -> None:
    """Inject the lightweight shared SDPT visual system."""

    st.markdown(
        SDPT_CSS,
        unsafe_allow_html=True,
    )
