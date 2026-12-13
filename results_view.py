
import base64
import html

import streamlit as st

from tts import speech_player

GREEN = "#267044"
RED = "#A52222"
RED_BG = "#FCE5E3"
NAVY = "#203C50"
INK = "#26343A"
SECONDARY = "#52636A"
BORDER = "#C9CEC6"


def _v(x):
    return getattr(x, "value", x)


def _swatch(color, label):
    return (
        f'<span style="display:inline-flex;align-items:center;'
        f'gap:7px;margin-right:18px;color:{INK};font-size:14px;'
        f'font-weight:600">'
        f'<span style="width:13px;height:13px;background:{color};'
        f'border:1px solid rgba(0,0,0,.15);border-radius:3px;'
        f'display:inline-block"></span>'
        f'{html.escape(label)}</span>'
    )


def render_results(r, key: str = "r"):

    st.markdown("""
    <style>
    .result-heading {
        color: #203C50 !important;
        font-family: 'Lora', serif;
        font-size: 27px;
        font-weight: 700;
        margin-bottom: 5px;
    }

    .result-description {
        color: #52636A !important;
        font-size: 14px;
        margin-bottom: 20px;
    }

    .result-card {
        background: #FFFFFF;
        border: 1px solid #C9CEC6;
        border-radius: 14px;
        padding: 22px;
        margin-bottom: 14px;
    }

    .translated-text {
        color: #26343A !important;
        font-size: 19px;
        line-height: 1.9;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
    }

    .suspicious-word {
        background: #FCE5E3;
        color: #922020 !important;
        font-weight: 700;
        border-bottom: 2px solid #A52222;
        padding: 2px 4px;
        border-radius: 3px;
    }

    .result-note {
        color: #46575E !important;
        font-size: 13px;
        line-height: 1.7;
    }

    .result-label {
        color: #203C50 !important;
        font-size: 15px;
        font-weight: 700;
    }

    .result-value {
        color: #26343A !important;
    }

    [data-testid="stMetricLabel"],
    [data-testid="stMetricLabel"] p {
        color: #52636A !important;
    }

    [data-testid="stMetricValue"] {
        color: #203C50 !important;
    }

    .stTabs [data-baseweb="tab"] {
        color: #46575E !important;
        font-weight: 700;
    }

    .stTabs [aria-selected="true"] {
        color: #203C50 !important;
    }

    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p {
        color: #52636A !important;
    }

    [data-testid="stExpander"] {
        background: #FFFFFF;
        border: 1px solid #C9CEC6;
        border-radius: 10px;
    }

    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary p {
        color: #203C50 !important;
    }

    [data-testid="stAlert"] p {
        color: #26343A !important;
    }

    .stMarkdown, .stMarkdown p,
    .stMarkdown li {
        color: #26343A;
    }

    </style>
    """, unsafe_allow_html=True)

    st.markdown(
        '<div class="result-heading">Your document results</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="result-description">'
        'Review the translation, listen to the recognized text, '
        'and inspect your Braille document.'
        '</div>',
        unsafe_allow_html=True
    )

    t_translation, t_quality, t_summary = st.tabs([
        "📖 Translation",
        "🔎 Inspection",
        "📊 Summary"
    ])

    with t_translation:

        if r.red_cells:
            st.warning(
                f"{r.red_cells} cell(s) need additional review. "
                "Check the highlighted words against the original document."
            )
        else:
            st.success(
                "All detected cells passed the available inspection checks."
            )

        st.subheader("Translated text")

        if not r.translated_text.strip():
            st.info("No text could be translated from this document.")

        else:
            parts = []

            for segment in r.segments:
                txt = html.escape(segment.text)

                if segment.flag == "suspicious":
                    txt = (
                        '<span class="suspicious-word">'
                        f'{txt}</span>'
                    )

                parts.append(txt)

            st.markdown(
                '<div class="result-card">'
                '<div class="translated-text">'
                + "".join(parts) +
                '</div></div>',
                unsafe_allow_html=True
            )

            st.markdown(
                _swatch(RED_BG, "Translation needing review"),
                unsafe_allow_html=True
            )

        if r.suggestions:
            st.subheader("Possible word suggestions")

            st.caption(
                "These are alternative words suggested by the system. "
                "They are not confirmed corrections."
            )

            for suggestion in r.suggestions:
                cells = ", ".join(
                    f"#{i}" for i in suggestion.cell_ids
                )

                with st.container(border=True):
                    st.markdown(
                        f"**{suggestion.original}**"
                    )

                    st.write(
                        " · ".join(
                            f"**{word}**"
                            for word in suggestion.options
                        )
                    )

                    st.caption(
                        f"Line {suggestion.line_index + 1} · "
                        f"Word {suggestion.word_index + 1} · "
                        f"Cells {cells}"
                    )

        st.subheader("Listen to your document")

        if r.translated_text.strip():

            approved = True

            if r.red_cells:
                approved = st.checkbox(
                    "I understand that the recognized text may contain errors.",
                    key=f"ack_{key}"
                )

            if approved:
                with st.container(border=True):
                    speech_player(r.translated_text)

                    st.caption(
                        "Speech reads the recognized text exactly as translated."
                    )

    with t_quality:

        st.subheader("Braille document inspection")

        if r.input_kind == "brf":

            st.info(
                "Cell-clarity checking is only available for photographed "
                "or scanned documents. This is a digital BRF file."
            )

        else:

            c1, c2 = st.columns(2)

            c1.metric(
                "Passed checks",
                r.green_cells
            )

            c2.metric(
                "Suspicious cells",
                r.red_cells
            )

            st.subheader("Annotation legend")

            st.markdown(
                _swatch(GREEN, "Green: passed checks") +
                _swatch(RED, "Red: suspicious"),
                unsafe_allow_html=True
            )

            if r.annotated_image:
                st.image(
                    base64.b64decode(r.annotated_image),
                    caption="Annotated Braille document",
                    use_container_width=True
                )

            else:
                st.info("No annotated image is available.")

        st.info(
            "A suspicious cell does not necessarily mean the Braille "
            "is incorrect. It means the system identified something "
            "that may require additional verification."
        )

    with t_summary:

        st.subheader("Processing overview")

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Detected cells",
            r.total_cells
        )

        c2.metric(
            "Cells needing review",
            r.red_cells
        )

        c3.metric(
            "Processing time",
            f"{r.processing_time:.2f} s"
        )

        st.subheader("Document summary")

        with st.container(border=True):
            st.write(r.summary)

            st.caption(
                f"Translation engine: {r.translator}"
            )

        if r.warnings:

            st.subheader("Processing notices")

            for warning in r.warnings:
                st.warning(warning)

        red_cells = [
            cell for cell in r.cells
            if _v(cell.status) == "suspicious"
        ]

        if red_cells:

            st.subheader(
                f"Cells requiring review ({len(red_cells)})"
            )

            names = {
                "clarity": "Cell clarity",
                "word": "Word and rule validity"
            }

            for cell in red_cells[:40]:

                failed = ", ".join(
                    names.get(f, f)
                    for f in cell.failed_checks
                )

                with st.expander(
                    f"Cell #{cell.cell_id} · Line {cell.line_index + 1}"
                ):

                    st.markdown(
                        f"**Braille:** {cell.braille}"
                    )

                    st.markdown(
                        f"**Detected dots:** {cell.dots}"
                    )

                    st.markdown(
                        f"**Confidence:** {cell.confidence:.2f}"
                    )

                    st.markdown(
                        f"**Checks needing review:** "
                        f"{failed or 'Not specified'}"
                    )

                    st.write(cell.note)

        st.subheader(
            f"Translation trace ({len(r.trace)} words)"
        )

        for item in r.trace:

            marker = (
                "🔴" if item.flag == "suspicious"
                else "🟢"
            )

            with st.expander(
                f"{marker} {item.braille} → {item.text} "
                f"(Line {item.line + 1}, Word {item.word_index + 1})"
            ):

                st.caption(
                    f"Lowest cell confidence: {item.confidence:.2f}"
                )

                for step in item.steps:
                    st.write(step)
