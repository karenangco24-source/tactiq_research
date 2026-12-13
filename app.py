
import streamlit as st

from backend import service
from backend.errors import HTTPException
from results_view import render_results

st.set_page_config(
    page_title="TACTIQ | Braille Translator",
    page_icon="⠿",
    layout="wide"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Lora:wght@500;600;700&display=swap');

:root {
    --navy: #203C50;
    --teal: #27766B;
    --teal-dark: #1D5D54;
    --cream: #F3F0E8;
    --ink: #26343A;
    --secondary: #46575E;
    --border: #C9CEC6;
    --white: #FFFFFF;
}

.stApp {
    background: var(--cream) !important;
    color: var(--ink) !important;
    font-family: 'DM Sans', sans-serif !important;
}

.block-container {
    max-width: 1180px;
    padding: 2rem 2rem 4rem;
}

#MainMenu,
footer {
    visibility: hidden;
}

header[data-testid="stHeader"] {
    background: transparent !important;
}

/* GENERAL TYPOGRAPHY */

h1, h2, h3, h4, h5, h6 {
    color: var(--navy) !important;
    font-family: 'Lora', serif !important;
}

.stApp p,
.stApp li,
.stApp label,
.stMarkdown p {
    color: var(--ink);
    font-family: 'DM Sans', sans-serif;
}

/* BRAND */

.brand {
    font-family: 'DM Sans', sans-serif;
    font-weight: 800;
    font-size: 21px;
    letter-spacing: 3px;
    color: var(--navy) !important;
}

.brand-mark {
    color: var(--teal) !important;
    font-size: 26px;
    margin-right: 9px;
}

/* HERO */

.hero {
    background: var(--navy) !important;
    padding: 48px;
    border-radius: 20px;
    margin: 25px 0 35px;
    position: relative;
    overflow: hidden;
}

.hero h1 {
    color: #FFFFFF !important;
    font-family: 'Lora', serif !important;
    font-size: clamp(32px, 4vw, 48px);
    line-height: 1.2;
    margin: 10px 0;
}

.hero p {
    color: #F4F5F3 !important;
    font-size: 16px;
    max-width: 670px;
    line-height: 1.8;
}

.hero-tag {
    color: #F2D4A8 !important;
    text-transform: uppercase;
    letter-spacing: 2px;
    font-size: 11px;
    font-weight: 800;
}

.hero-decoration {
    position: absolute;
    right: 35px;
    top: 15px;
    font-size: 145px;
    color: rgba(255,255,255,0.10) !important;
}

/* SECTION HEADINGS */

.section-title {
    font-family: 'Lora', serif;
    font-size: 26px;
    font-weight: 700;
    color: var(--navy) !important;
    margin-bottom: 5px;
}

.section-subtitle {
    color: var(--secondary) !important;
    font-size: 14px;
    margin-bottom: 22px;
}

/* FEATURE CARDS */

.feature-card {
    background: #FFFFFF !important;
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 24px;
    min-height: 170px;
}

.feature-icon {
    font-size: 29px;
    margin-bottom: 12px;
}

.feature-title {
    color: var(--navy) !important;
    font-weight: 800;
    font-size: 17px;
    margin-bottom: 8px;
}

.feature-text {
    color: var(--secondary) !important;
    font-size: 13px;
    line-height: 1.7;
}

/* CONTAINERS */

[data-testid="stVerticalBlockBorderWrapper"] {
    border-color: var(--border) !important;
    background: #FFFFFF !important;
}

/* FILE UPLOADER */

div[data-testid="stFileUploader"] {
    background: #FFFFFF !important;
    border: 1px dashed #638C80 !important;
    border-radius: 13px;
    padding: 17px;
}

div[data-testid="stFileUploader"] section {
    background: #FFFFFF !important;
    border: none !important;
}

div[data-testid="stFileUploader"] section > div {
    background: #FFFFFF !important;
}

div[data-testid="stFileUploader"] label,
div[data-testid="stFileUploader"] p,
div[data-testid="stFileUploader"] span,
div[data-testid="stFileUploader"] small,
div[data-testid="stFileUploader"] [data-testid="stMarkdownContainer"] {
    color: var(--ink) !important;
}

div[data-testid="stFileUploader"] button {
    background: var(--navy) !important;
    color: #FFFFFF !important;
    border: none !important;
}

div[data-testid="stFileUploader"] button * {
    color: #FFFFFF !important;
}

/* PRIMARY BUTTONS */

.stButton > button {
    background: var(--teal) !important;
    color: #FFFFFF !important;
    border: 1px solid var(--teal) !important;
    border-radius: 10px;
    min-height: 46px;
    font-weight: 700;
}

.stButton > button:hover {
    background: var(--navy) !important;
    border-color: var(--navy) !important;
    color: #FFFFFF !important;
}

.stButton > button p,
.stButton > button span {
    color: #FFFFFF !important;
}

/* INPUTS */

.stTextInput input,
.stTextArea textarea,
.stNumberInput input {
    color: var(--ink) !important;
    background: #FFFFFF !important;
    border-color: var(--border) !important;
}

.stTextInput label,
.stTextArea label {
    color: var(--navy) !important;
}

/* CAPTIONS */

[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p {
    color: var(--secondary) !important;
}

/* METRICS */

[data-testid="stMetricLabel"],
[data-testid="stMetricLabel"] p {
    color: var(--secondary) !important;
}

[data-testid="stMetricValue"] {
    color: var(--navy) !important;
}

/* TABS */

.stTabs [data-baseweb="tab"] {
    color: var(--secondary) !important;
    font-weight: 700;
}

.stTabs [aria-selected="true"] {
    color: var(--navy) !important;
}

.stTabs [data-baseweb="tab-highlight"] {
    background: var(--teal) !important;
}

/* EXPANDERS */

[data-testid="stExpander"] {
    background: #FFFFFF !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px;
}

[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p,
[data-testid="stExpander"] summary span {
    color: var(--navy) !important;
}

/* ALERTS */

[data-testid="stAlert"] {
    border-radius: 12px;
}

[data-testid="stAlert"] p,
[data-testid="stAlert"] span {
    color: var(--ink) !important;
}

/* SELECT BOXES */

div[data-baseweb="select"] > div {
    background: #FFFFFF !important;
    border-color: var(--border) !important;
    color: var(--ink) !important;
}

div[data-baseweb="select"] span {
    color: var(--ink) !important;
}

/* CHECKBOXES */

[data-testid="stCheckbox"] label,
[data-testid="stCheckbox"] p,
[data-testid="stCheckbox"] span {
    color: var(--ink) !important;
}

/* DIVIDERS */

hr {
    border-color: var(--border) !important;
}

/* FOOTER */

.footer {
    text-align: center;
    color: var(--secondary) !important;
    font-size: 12px;
    padding-top: 40px;
}
</style>
""", unsafe_allow_html=True)


# BRAND AND HERO

st.markdown("""
<div class="brand">
    <span class="brand-mark">⠿</span> TACTIQ
</div>

<div class="hero">
    <div class="hero-decoration">⠿</div>
    <div class="hero-tag">BRAILLE ACCESSIBILITY COMPANION</div>
    <h1>Braille, made readable.</h1>
    <p>
        Translate Braille documents into readable English,
        listen to their contents, and inspect individual cells
        for possible errors.
    </p>
</div>
""", unsafe_allow_html=True)


# FEATURES

st.markdown(
    '<div class="section-title">'
    'One document. Two ways to understand.'
    '</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-subtitle">'
    'Discover what you can do with TACTIQ.'
    '</div>',
    unsafe_allow_html=True
)

c1, c2 = st.columns(2)

with c1:
    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">📖</div>
        <div class="feature-title">Translator & Reader</div>
        <div class="feature-text">
            Convert Braille into readable English text
            and listen through audio playback.
        </div>
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">🔎</div>
        <div class="feature-title">Document Inspector</div>
        <div class="feature-text">
            Examine recognized Braille cells, review
            annotations, and identify possible errors.
        </div>
    </div>
    """, unsafe_allow_html=True)


# UPLOAD SECTION

st.markdown("<br>", unsafe_allow_html=True)

st.markdown(
    '<div class="section-title">'
    'Start with your Braille document'
    '</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-subtitle">'
    'Upload a photograph, scanned page, or BRF document.'
    '</div>',
    unsafe_allow_html=True
)

with st.container(border=True):

    st.markdown("### 📤 Upload document")

    st.caption(
        "Supported formats: JPG, JPEG, PNG, WEBP, BMP and BRF."
    )

    uploaded = st.file_uploader(
        "Choose your document",
        type=["jpg", "jpeg", "png", "webp", "bmp", "brf"],
        key="document_upload"
    )

    if uploaded is not None:

        data = uploaded.getvalue()
        name = uploaded.name
        file_id = (name, len(data))

        if name.lower().endswith(".brf"):
            st.success(f"Selected document: {name}")

        else:
            st.image(
                data,
                caption=name,
                use_container_width=True
            )

        if st.button(
            "Translate and inspect document",
            type="primary",
            use_container_width=True
        ):

            try:

                with st.spinner(
                    "Processing your Braille document..."
                ):

                    result = service.process_document(
                        data,
                        name
                    )

                    st.session_state["result"] = (
                        file_id,
                        result
                    )

            except HTTPException as e:

                st.session_state.pop("result", None)
                st.error(e.detail)

            except Exception as e:

                st.session_state.pop("result", None)
                st.error(f"Processing failed: {e}")

        saved = st.session_state.get("result")

        if saved and saved[0] == file_id:

            st.success("Document processed successfully.")

            st.divider()

            render_results(
                saved[1],
                key="current"
            )

    else:

        st.info(
            "Upload a Braille document to begin."
        )


# FOOTER

st.markdown("""
<div class="footer">
    TACTIQ · Braille Translator and Document Inspector
</div>
""", unsafe_allow_html=True)
