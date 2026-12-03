"""Event review page for supervisor decisions."""

from pathlib import Path

import streamlit as st


def render_review(event_service):
    """Render human review workflow."""
    st.subheader("Event Review")

    pending, _ = event_service.list_events(
        limit=50,
        review_status="pending",
        status="active",
    )

    if not pending:
        st.success("No events pending review")
        return

    options = {
        f"[{e.severity.upper()}] {e.event_type} — {e.id} ({e.created_at[:16]})": e.id
        for e in pending
    }
    selected_label = st.selectbox("Select event to review", list(options.keys()))
    event_id = options[selected_label]
    event = event_service.get_event(event_id)

    if event is None:
        st.error("Event not found")
        return

    st.markdown(f"**Type:** {event.event_type}")
    st.markdown(f"**Severity:** {event.severity}")
    st.markdown(f"**Confidence:** {event.confidence:.0%}")
    st.markdown(f"**Rule:** {event.rule_id}")
    st.markdown(f"**Description:** {event.description}")

    if event.evidence_path and Path(event.evidence_path).exists():
        st.image(event.evidence_path, caption="Evidence Frame", use_container_width=True)
    else:
        st.caption("No evidence frame available")

    decision = st.radio(
        "Review Decision",
        ["confirmed", "false_positive", "needs_investigation"],
        horizontal=True,
    )
    notes = st.text_area("Notes", placeholder="Optional supervisor notes...")

    if st.button("Submit Review", type="primary"):
        review = event_service.review_event(
            event_id=event_id,
            decision=decision,
            notes=notes,
        )
        if review:
            st.success(f"Review recorded: {decision}")
            st.rerun()
        else:
            st.error("Failed to save review")
