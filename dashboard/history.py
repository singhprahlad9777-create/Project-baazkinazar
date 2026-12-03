"""Event history page for the Streamlit dashboard."""

import streamlit as st


def render_history(event_service):
    """Render filterable event history from SQLite."""
    st.subheader("Event History")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        severity = st.selectbox(
            "Severity",
            ["All", "critical", "warning"],
        )
    with c2:
        status = st.selectbox(
            "Status",
            ["All", "active", "resolved", "expired"],
        )
    with c3:
        review = st.selectbox(
            "Review",
            ["All", "pending", "confirmed", "false_positive", "needs_investigation"],
        )
    with c4:
        event_type = st.selectbox(
            "Type",
            [
                "All",
                "restricted_zone",
                "inactivity",
                "crowding",
                "ppe_missing",
                "fall_detected",
                "fire_smoke",
            ],
        )

    events, total = event_service.list_events(
        limit=100,
        severity=None if severity == "All" else severity,
        status=None if status == "All" else status,
        review_status=None if review == "All" else review,
        event_type=None if event_type == "All" else event_type,
    )

    st.caption(f"Showing {len(events)} of {total} events")

    if not events:
        st.info("No events match the selected filters")
        return

    rows = []
    for e in events:
        rows.append({
            "ID": e.id,
            "Type": e.event_type,
            "Severity": e.severity,
            "Status": e.status,
            "Confidence": f"{e.confidence:.0%}",
            "Review": e.review_status,
            "Created": e.created_at[:19],
            "Description": e.description[:80],
        })

    st.dataframe(rows, use_container_width=True, hide_index=True)
