
import streamlit as st

from backend import service
from backend.errors import HTTPException
from results_view import render_results

st.set_page_config(
    page_title="History",
    page_icon="🕘",
    layout="centered"
)

st.title("Document History")

items = service.history()

if not items:
    st.info("No processed documents yet.")
    st.stop()

for h in items:
    with st.container(border=True):
        left, right = st.columns([5, 2])

        left.markdown(
            f"**{h['filename']}**  \n{h['created_at']}"
        )

        left.caption(h["preview"] or "(no text)")

        left.caption(
            f"🔴 {h['red_cells']} suspicious cells · "
            f"{h['total_cells']} total cells"
        )

        if right.button("Open", key=f"open_{h['id']}"):
            st.session_state["history_open"] = h["id"]

        with right.popover("🗑 Delete"):
            st.write(
                f"Delete the saved result for “{h['filename']}”? "
                "This cannot be undone."
            )

            if st.button("Yes, delete", key=f"del_{h['id']}"):
                try:
                    service.delete_history(h["id"])

                    if st.session_state.get("history_open") == h["id"]:
                        st.session_state.pop("history_open", None)

                    st.rerun()

                except HTTPException as e:
                    st.error(e.detail)

open_id = st.session_state.get("history_open")

if open_id is not None:
    st.divider()
    st.subheader("Analysis Results")

    try:
        render_results(
            service.history_item(open_id),
            key=f"hist_{open_id}"
        )

    except HTTPException as e:
        st.error(e.detail)
