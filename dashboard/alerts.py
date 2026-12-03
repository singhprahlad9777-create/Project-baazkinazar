"""Alert center page for the Streamlit dashboard."""

from pathlib import Path

import streamlit as st


def render_alerts(events: list):
    """Render the alert center with critical and warning events."""
    st.subheader("Alert Center")

    critical = [e for e in events if e.severity == "critical" and e.status == "active"]
    warnings = [e for e in events if e.severity == "warning" and e.status == "active"]

    tab_c, tab_w = st.tabs([
        f"Critical ({len(critical)})",
        f"Warnings ({len(warnings)})",
    ])

    with tab_c:
        if not critical:
            st.success("No active critical alerts")
        else:
            for event in critical:
                _render_event_card(event, "critical")

    with tab_w:
        if not warnings:
            st.info("No active warnings")
        else:
            for event in warnings:
                _render_event_card(event, "warning")


def _render_event_card(event, severity: str):
    border = "#ef4444" if severity == "critical" else "#f59e0b"
    with st.container():
        st.markdown(
            f"""
            <div style="border-left:4px solid {border};padding:8px 12px;
                        margin:8px 0;background:#1a1a1a22;border-radius:4px;">
                <strong>[{event.severity.upper()}]</strong> {event.event_type}
                &nbsp;|&nbsp; <code>{event.id}</code>
                &nbsp;|&nbsp; {event.created_at[:19]}
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write(event.description)

        cols = st.columns([2, 1])
        with cols[0]:
            st.caption(
                f"Camera: {event.camera_id} | "
                f"Confidence: {event.confidence:.0%} | "
                f"Rule: {event.rule_id} | "
                f"Review: {event.review_status}"
            )
        with cols[1]:
            if event.evidence_path and Path(event.evidence_path).exists():
                st.image(event.evidence_path, caption="Evidence", width=200)
