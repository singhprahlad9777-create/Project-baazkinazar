"""Overview / home page for the Streamlit dashboard."""

import streamlit as st


def render_overview(stats: dict, monitoring_status: dict):
    """Render the overview section."""
    st.subheader("System Overview")

    status = stats.get("safety_status", "safe").upper()
    color_map = {"SAFE": "#22c55e", "WARNING": "#f59e0b", "CRITICAL": "#ef4444"}
    status_color = color_map.get(status, "#6b7280")

    st.markdown(
        f"""
        <div style="background:{status_color}22;border:2px solid {status_color};
                    border-radius:8px;padding:16px;margin-bottom:16px;">
            <span style="font-size:1.4rem;font-weight:700;color:{status_color};">
                SAFETY STATUS: {status}
            </span>
            <span style="float:right;color:#9ca3af;">
                Monitoring: {'ACTIVE' if stats.get('monitoring_active') else 'STOPPED'}
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Events", stats.get("total_events", 0))
    c2.metric("Active", stats.get("active_events", 0))
    c3.metric("Warnings", stats.get("warnings", 0))
    c4.metric("Critical", stats.get("critical", 0))

    st.caption(
        "Absence of alerts does not prove the environment is safe. "
        "This system assists supervisors — it does not replace them."
    )

    if monitoring_status:
        with st.expander("Live Processing Stats", expanded=False):
            m1, m2, m3 = st.columns(3)
            m1.metric("FPS", monitoring_status.get("fps", 0))
            m2.metric("Inference (ms)", monitoring_status.get("inference_time_ms", 0))
            m3.metric("Persons Detected", monitoring_status.get("detection_count", 0))
