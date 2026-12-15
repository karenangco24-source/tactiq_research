import hashlib
import streamlit as st

from backend import service
from backend.errors import HTTPException
from results_view import render_results

st.set_page_config(
    page_title="TACTIQ | Braille Document Analysis",
    page_icon="⠿",
    layout="wide"
)

# ---------------------------------------------------------------------------
# Braille helpers
# Dots are numbered down the left column (1,2,3) then down the right (4,5,6),
# so the grid is filled column by column.
# ---------------------------------------------------------------------------
def braille_cell(active_dots, css_class="cell", delay=0.0):
    dots = "".join(
        f'<i class="d{" on" if n in active_dots else ""}"></i>'
        for n in range(1, 7)
    )
    return f'<span class="{css_class}" style="--delay:{delay:.2f}s">{dots}</span>'


HERO_WORD = [
    [2, 3, 4, 5],        # t
    [1],                 # a
    [1, 4],              # c
    [2, 3, 4, 5],        # t
    [2, 4],              # i
    [1, 2, 3, 4, 5],     # q
]

hero_cells = "".join(
    braille_cell(dots, "cell", delay=0.15 + i * 0.18)
    for i, dots in enumerate(HERO_WORD)
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,600;12..96,700&family=Figtree:wght@400;500;600;700&display=swap');

:root {
    --bg: #14111C;
    --panel: #1C1828;
    --raised: #252036;
    --line: #373050;
    --text: #EEEAF8;
    --muted: #AEA6C6;
    --violet: #8B5CF6;
    --violet-strong: #6D3FE0;
    --violet-soft: #C4B0FF;
    --dot-off: #2D2744;
    --display: 'Bricolage Grotesque', 'Segoe UI', sans-serif;
    --body: 'Figtree', 'Segoe UI', sans-serif;
}

html, body, .stApp, [class*="css"] {
    font-family: var(--body) !important;
}

.stApp {
    background: var(--bg) !important;
    color: var(--text) !important;
}

.block-container {
    max-width: 1440px;
    padding: 1.5rem 2.25rem 3rem;
}

#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent !important; }

h1, h2, h3, h4, h5, h6 {
    font-family: var(--display) !important;
    color: var(--text) !important;
}

.stApp p, .stApp li, .stApp label {
    font-family: var(--body) !important;
    color: var(--text);
}

a { color: var(--violet-soft) !important; }

/* ---------- Header ---------- */
.top-header {
    display: flex;
    align-items: center;
    padding: 4px 0 22px;
    border-bottom: 1px solid var(--line);
    margin-bottom: 40px;
}

.brand { display: flex; align-items: center; gap: 14px; }

.brand-mark {
    display: grid;
    grid-auto-flow: column;
    grid-template-rows: repeat(3, 7px);
    grid-template-columns: repeat(2, 7px);
    gap: 5px;
    padding: 9px 10px;
    border: 1px solid var(--line);
    border-radius: 10px;
    background: var(--panel);
}
.brand-mark i { width: 7px; height: 7px; border-radius: 50%; background: var(--dot-off); }
.brand-mark i.on { background: var(--violet); box-shadow: 0 0 8px rgba(139,92,246,.7); }

.brand-name {
    font-family: var(--display);
    font-size: 24px;
    font-weight: 700;
    letter-spacing: 0.04em;
    color: var(--text);
    line-height: 1.1;
}
.brand-subtitle { font-size: 13px; color: var(--muted); margin-top: 2px; }

/* ---------- Hero ---------- */
.hero {
    display: grid;
    grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr);
    gap: 48px;
    align-items: center;
    margin-bottom: 40px;
}

.hero-title {
    font-family: var(--display);
    font-size: clamp(30px, 3.4vw, 46px);
    line-height: 1.12;
    font-weight: 600;
    letter-spacing: -0.01em;
    color: var(--text);
    margin-bottom: 14px;
}

.hero-description {
    max-width: 560px;
    color: var(--muted);
    font-size: 16px;
    line-height: 1.7;
}

.hero-points {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 22px;
    margin-top: 22px;
    padding: 0;
    list-style: none;
}
.hero-points li {
    position: relative;
    padding-left: 16px;
    font-size: 14px;
    font-weight: 500;
    color: var(--text);
}
.hero-points li::before {
    content: "";
    position: absolute;
    left: 0; top: 7px;
    width: 7px; height: 7px;
    border-radius: 50%;
    background: var(--violet);
}

.slate {
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: 18px;
    padding: 34px 28px 22px;
}
.slate-row {
    display: flex;
    justify-content: center;
    gap: 18px;
    flex-wrap: wrap;
}
.cell {
    display: grid;
    grid-auto-flow: column;
    grid-template-rows: repeat(3, 20px);
    grid-template-columns: repeat(2, 20px);
    gap: 12px;
    padding: 16px 14px;
    background: var(--raised);
    border-radius: 12px;
}
.cell .d {
    width: 20px; height: 20px;
    border-radius: 50%;
    background: var(--dot-off);
}
.cell .d.on {
    background: var(--violet);
    box-shadow: 0 0 14px rgba(139,92,246,.55);
    animation: raise .5s ease-out both;
    animation-delay: var(--delay);
}
@keyframes raise {
    from { opacity: 0; transform: scale(.4); }
    to   { opacity: 1; transform: scale(1); }
}
.slate-caption {
    text-align: center;
    margin-top: 20px;
    font-size: 13px;
    color: var(--muted);
}

/* ---------- Panels ---------- */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--panel) !important;
    border: 1px solid var(--line) !important;
    border-radius: 16px !important;
}

.panel-heading {
    font-family: var(--display);
    font-size: 22px;
    font-weight: 600;
    color: var(--text);
    margin-bottom: 4px;
}
.panel-description {
    color: var(--muted);
    font-size: 14px;
    line-height: 1.6;
    margin-bottom: 18px;
}

/* ---------- Tabs ---------- */
.stTabs [data-baseweb="tab-list"] {
    background: var(--bg) !important;
    border: 1px solid var(--line);
    border-radius: 10px;
    padding: 4px;
    gap: 4px;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 7px;
    background: transparent !important;
}
.stTabs [data-baseweb="tab"] p,
.stTabs [data-baseweb="tab"] span {
    color: var(--muted) !important;
    font-weight: 600 !important;
    font-size: 14px !important;
}
.stTabs [aria-selected="true"] { background: var(--raised) !important; }
.stTabs [aria-selected="true"] p,
.stTabs [aria-selected="true"] span { color: var(--text) !important; }
.stTabs [data-baseweb="tab-highlight"] { background: var(--violet) !important; }
.stTabs [data-baseweb="tab-border"] { display: none; }

/* ---------- File upload ---------- */
div[data-testid="stFileUploader"] section {
    background: var(--bg) !important;
    border: 1.5px dashed #5B4A8F !important;
    border-radius: 12px !important;
}
div[data-testid="stFileUploader"] label,
div[data-testid="stFileUploader"] p,
div[data-testid="stFileUploader"] span,
div[data-testid="stFileUploader"] small {
    color: var(--text) !important;
    font-size: 14px !important;
}
div[data-testid="stFileUploader"] small { color: var(--muted) !important; }
div[data-testid="stFileUploader"] svg { fill: var(--violet-soft) !important; }
div[data-testid="stFileUploader"] button {
    background: var(--raised) !important;
    border: 1px solid #5B4A8F !important;
    border-radius: 8px !important;
}
div[data-testid="stFileUploader"] button p,
div[data-testid="stFileUploader"] button span { color: var(--text) !important; }

/* ---------- Camera ---------- */
div[data-testid="stCameraInput"] {
    background: var(--bg) !important;
    border: 1px solid var(--line) !important;
    border-radius: 12px !important;
    overflow: hidden !important;
}
div[data-testid="stCameraInput"] * { font-family: var(--body) !important; }
div[data-testid="stCameraInput"] label p,
div[data-testid="stCameraInput"] small,
div[data-testid="stCameraInput"] span { color: var(--text) !important; }
div[data-testid="stCameraInput"] button {
    background: var(--raised) !important;
    border: 1px solid #5B4A8F !important;
    color: var(--text) !important;
}
div[data-testid="stCameraInput"] button p,
div[data-testid="stCameraInput"] button span { color: var(--text) !important; }
div[data-testid="stCameraInput"] video { background: #0B0911 !important; }

/* ---------- Buttons ---------- */
.stButton > button {
    background: var(--violet-strong) !important;
    border: 1px solid #8A63F0 !important;
    border-radius: 10px !important;
    min-height: 46px;
    font-family: var(--body) !important;
    font-size: 15px !important;
    transition: background .15s ease;
}
.stButton > button p,
.stButton > button span {
    color: #FFFFFF !important;
    font-weight: 600 !important;
}
.stButton > button:hover { background: #7F56F0 !important; }
.stButton > button:focus-visible,
div[data-testid="stFileUploader"] button:focus-visible,
div[data-testid="stCameraInput"] button:focus-visible {
    outline: 2px solid var(--violet-soft) !important;
    outline-offset: 2px;
}

/* ---------- Inputs ---------- */
.stTextInput input,
.stTextArea textarea,
.stNumberInput input {
    background: var(--bg) !important;
    color: var(--text) !important;
    border: 1px solid var(--line) !important;
    font-family: var(--body) !important;
}
.stTextInput input::placeholder,
.stTextArea textarea::placeholder { color: var(--muted) !important; opacity: 1 !important; }
.stTextInput label p,
.stTextArea label p,
.stNumberInput label p { color: var(--text) !important; font-weight: 600 !important; }

[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p { color: var(--muted) !important; font-size: 13px !important; }

/* ---------- Alerts ---------- */
[data-testid="stAlert"] {
    background: var(--raised) !important;
    border: 1px solid var(--line) !important;
    border-left: 3px solid var(--violet) !important;
    border-radius: 10px !important;
}
[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] div { color: var(--text) !important; }

/* ---------- Expanders, spinner, misc ---------- */
[data-testid="stExpander"] {
    background: var(--bg) !important;
    border: 1px solid var(--line) !important;
    border-radius: 10px !important;
}
[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p,
[data-testid="stExpander"] summary span { color: var(--text) !important; font-weight: 600 !important; }
[data-testid="stSpinner"] p,
[data-testid="stSpinner"] span { color: var(--text) !important; }
[data-testid="stMetricValue"] { color: var(--text) !important; }
[data-testid="stMetricLabel"] p { color: var(--muted) !important; }
hr { border-color: var(--line) !important; }

/* ---------- Empty state ---------- */
.empty-state {
    border: 1.5px dashed var(--line);
    border-radius: 12px;
    padding: 44px 24px;
    text-align: center;
    margin-top: 8px;
}
.empty-state .cell {
    display: inline-grid;
    grid-template-rows: repeat(3, 11px);
    grid-template-columns: repeat(2, 11px);
    gap: 8px;
    padding: 10px;
    margin-bottom: 16px;
}
.empty-state .cell .d { width: 11px; height: 11px; animation: none; box-shadow: none; }
.empty-title {
    font-family: var(--display);
    font-size: 18px;
    font-weight: 600;
    color: var(--text);
    margin-bottom: 6px;
}
.empty-description { color: var(--muted); font-size: 14px; line-height: 1.7; }

.hint-box {
    background: var(--bg);
    border: 1px solid var(--line);
    border-radius: 10px;
    padding: 14px 16px;
    color: var(--muted);
    font-size: 14px;
}

/* ---------- Alphabet ---------- */
.alphabet-section { margin-top: 48px; }
.alphabet-heading {
    font-family: var(--display);
    font-size: 26px;
    font-weight: 600;
    color: var(--text);
    margin-bottom: 6px;
}
.alphabet-description {
    font-size: 15px;
    color: var(--muted);
    margin-bottom: 20px;
    line-height: 1.6;
    max-width: 640px;
}
.braille-grid {
    display: grid;
    grid-template-columns: repeat(13, minmax(0, 1fr));
    gap: 1px;
    background: var(--line);
    border: 1px solid var(--line);
    border-radius: 14px;
    overflow: hidden;
}
.braille-tile {
    background: var(--panel);
    padding: 14px 4px 12px;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
}
.braille-letter {
    font-family: var(--display);
    font-size: 18px;
    font-weight: 600;
    color: var(--violet-soft);
}
.tile-cell {
    display: grid;
    grid-auto-flow: column;
    grid-template-rows: repeat(3, 9px);
    grid-template-columns: repeat(2, 9px);
    gap: 5px;
}
.tile-cell .d { width: 9px; height: 9px; border-radius: 50%; background: var(--dot-off); }
.tile-cell .d.on { background: var(--violet); box-shadow: 0 0 6px rgba(139,92,246,.6); }
.braille-number { color: var(--muted); font-size: 12px; }
.alphabet-note {
    color: var(--muted);
    font-size: 13px;
    line-height: 1.7;
    margin-top: 14px;
    max-width: 700px;
}

.footer {
    text-align: center;
    color: var(--muted);
    font-size: 13px;
    line-height: 1.7;
    padding-top: 44px;
}

/* ---------- Responsive ---------- */
@media (max-width: 1100px) {
    .hero { grid-template-columns: 1fr; gap: 28px; }
    .braille-grid { grid-template-columns: repeat(9, minmax(0, 1fr)); }
}
@media (max-width: 700px) {
    .block-container { padding: 1rem; }
    .braille-grid { grid-template-columns: repeat(5, minmax(0, 1fr)); }
    .cell { grid-template-rows: repeat(3, 14px); grid-template-columns: repeat(2, 14px); gap: 8px; padding: 12px 10px; }
    .cell .d { width: 14px; height: 14px; }
}

@media (prefers-reduced-motion: reduce) {
    .cell .d.on { animation: none; }
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="top-header">
    <div class="brand">
        <div class="brand-mark" aria-hidden="true">
            <i class="on"></i><i></i><i class="on"></i><i class="on"></i><i class="on"></i><i></i>
        </div>
        <div>
            <div class="brand-name">TACTIQ</div>
            <div class="brand-subtitle">Braille document analysis</div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class="hero">
<div>
<div class="hero-title">Read, translate and check Braille documents</div>
<div class="hero-description">
Take a photo or upload a Braille document. TACTIQ recognizes the dots, translates them to text,
reads the result aloud and flags dots that look wrong.
</div>
<ul class="hero-points">
<li>Braille recognition</li>
<li>Text translation</li>
<li>Read aloud</li>
<li>Error detection</li>
</ul>
</div>
<div class="slate" role="img" aria-label="The word tactiq written in Braille">
<div class="slate-row">{hero_cells}</div>
<div class="slate-caption">&ldquo;tactiq&rdquo; in uncontracted Braille</div>
</div>
</div>
""", unsafe_allow_html=True)

left, right = st.columns([1, 1.05], gap="large")

selected_file = None
data = None
name = None
file_id = None

with left:
    with st.container(border=True):
        st.markdown("""
<div class="panel-heading">Your document</div>
<div class="panel-description">
Use your camera or choose a file from your device.
</div>
""", unsafe_allow_html=True)

        camera_tab, upload_tab = st.tabs([
            "📷 Camera",
            "📁 Upload file"
        ])

        with camera_tab:
            camera_file = st.camera_input(
                "Hold the Braille page flat in front of the camera",
                key="camera_capture"
            )

        with upload_tab:
            uploaded_file = st.file_uploader(
                "Choose a Braille document",
                type=["jpg", "jpeg", "png", "webp", "bmp", "brf"],
                key="document_upload"
            )

        if uploaded_file is not None:
            selected_file = uploaded_file
        elif camera_file is not None:
            selected_file = camera_file

        if selected_file is not None:
            data = selected_file.getvalue()

            name = (
                selected_file.name
                if hasattr(selected_file, "name")
                else "camera_capture.jpg"
            )

            file_id = (
                name,
                hashlib.sha256(data).hexdigest()
            )

            st.markdown("---")
            st.markdown("**Selected document**")

            if name.lower().endswith(".brf"):
                st.success(f"Selected BRF document: {name}")
            else:
                st.image(
                    data,
                    caption=name,
                    use_container_width=True
                )

            if st.button(
                "Analyze document",
                type="primary",
                use_container_width=True
            ):
                try:
                    with st.spinner("Analyzing your Braille document..."):
                        result = service.process_document(data, name)
                        st.session_state["result"] = (file_id, result)

                except HTTPException as e:
                    st.session_state.pop("result", None)
                    st.error(e.detail)

                except Exception as e:
                    st.session_state.pop("result", None)
                    st.error(f"Processing failed: {e}")

        else:
            st.markdown("""
<div class="hint-box">
Take a photo or upload a file to get started.
</div>
""", unsafe_allow_html=True)

with right:
    with st.container(border=True):
        st.markdown("""
<div class="panel-heading">Results</div>
<div class="panel-description">
The recognized Braille, its translation and any quality issues found.
</div>
""", unsafe_allow_html=True)

        saved = st.session_state.get("result")

        if saved and file_id and saved[0] == file_id:
            st.success("Analysis complete.")
            st.divider()

            render_results(
                saved[1],
                key="current"
            )

        else:
            st.markdown(f"""
<div class="empty-state">
{braille_cell([1, 4, 5], "cell")}
<div class="empty-title">No results yet</div>
<div class="empty-description">
Analyze a document and its translation, audio and<br>quality check will show up here.
</div>
</div>
""", unsafe_allow_html=True)

braille_alphabet = [
    ("A", [1]), ("B", [1, 2]), ("C", [1, 4]),
    ("D", [1, 4, 5]), ("E", [1, 5]), ("F", [1, 2, 4]),
    ("G", [1, 2, 4, 5]), ("H", [1, 2, 5]), ("I", [2, 4]),
    ("J", [2, 4, 5]), ("K", [1, 3]), ("L", [1, 2, 3]),
    ("M", [1, 3, 4]), ("N", [1, 3, 4, 5]), ("O", [1, 3, 5]),
    ("P", [1, 2, 3, 4]), ("Q", [1, 2, 3, 4, 5]),
    ("R", [1, 2, 3, 5]), ("S", [2, 3, 4]), ("T", [2, 3, 4, 5]),
    ("U", [1, 3, 6]), ("V", [1, 2, 3, 6]), ("W", [2, 4, 5, 6]),
    ("X", [1, 3, 4, 6]), ("Y", [1, 3, 4, 5, 6]), ("Z", [1, 3, 5, 6])
]

tiles = ""
for letter, active_dots in braille_alphabet:
    dots_html = "".join(
        f'<i class="d{" on" if n in active_dots else ""}"></i>'
        for n in range(1, 7)
    )
    dots_text = "-".join(str(d) for d in active_dots)
    tiles += f"""
<div class="braille-tile">
<div class="braille-letter">{letter}</div>
<div class="tile-cell">{dots_html}</div>
<div class="braille-number">{dots_text}</div>
</div>
"""

st.markdown(f"""
<div class="alphabet-section">
<div class="alphabet-heading">The Braille alphabet</div>
<div class="alphabet-description">
Each letter is a pattern of raised dots in a cell of six positions. The numbers under each letter show which dots are raised.
</div>
<div class="braille-grid">{tiles}</div>
<div class="alphabet-note">
These are the basic uncontracted English letters. Numbers, punctuation, capital letters and contractions use additional symbols.
</div>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="footer">
TACTIQ: Braille document analysis and quality inspection<br>
Making Braille documents easier to read, understand and verify.
</div>
""", unsafe_allow_html=True)