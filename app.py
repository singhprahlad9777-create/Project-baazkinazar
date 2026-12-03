"""
Baaz Ki Nazar — Streamlit Dashboard

Run: streamlit run app.py
"""

import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.resolve()
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from config.settings import get_settings
from database.init_db import init_database
from database.connection import get_database
from backend.services.monitoring_service import get_monitoring_service
from backend.services.event_service import EventService
from dashboard.home import render_overview
from dashboard.monitoring import render_monitoring
from dashboard.alerts import render_alerts
from dashboard.history import render_history
from dashboard.review import render_review
from dashboard.training import render_training_page
from dashboard.zones import render_zones_page
from dashboard.reports import render_reports_page

st.set_page_config(
    page_title="Baaz Ki Nazar",
    page_icon="🦅",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp { background-color: #0f1419; }
    [data-testid="stSidebar"] { background-color: #1a2332; }
    h1, h2, h3 { color: #e8eaed !important; }
    .block-container { padding-top: 1.5rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


def main():
    settings = get_settings()
    init_database()

    monitoring = get_monitoring_service()
    event_service = EventService()

    with st.sidebar:
        st.markdown(
            """
            <div style="text-align:center;padding:12px 0;">
                <div style="font-size:1.8rem;font-weight:800;color:#f59e0b;">
                    BAAZ KI NAZAR
                </div>
                <div style="font-size:0.85rem;color:#9ca3af;">
                    3Titans Factory Safety
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.divider()

        page = st.radio(
            "Navigation",
            [
                "Overview",
                "Live Monitoring",
                "Hazard Zones",
                "Alert Center",
                "Event History",
                "Event Review",
                "Compliance Reports",
                "Model Training",
                "System Status",
                "Rules",
            ],
            label_visibility="collapsed",
        )

        st.divider()
        st.caption(f"v{settings.app_version}")
        st.caption("Human-in-the-loop safety assistance")

    stats = event_service.get_stats()
    mon_status = monitoring.get_status()

    if page == "Overview":
        st.title("Baaz Ki Nazar")
        st.caption("AI-Powered Factory Safety Monitoring")
        render_overview(stats, mon_status)

    elif page == "Live Monitoring":
        render_monitoring(monitoring)

    elif page == "Hazard Zones":
        render_zones_page(monitoring)

    elif page == "Alert Center":
        events, _ = event_service.list_events(limit=100, status="active")
        render_alerts(events)

    elif page == "Event History":
        render_history(event_service)

    elif page == "Event Review":
        render_review(event_service)

    elif page == "Compliance Reports":
        render_reports_page(event_service)

    elif page == "Model Training":
        render_training_page(settings.project_root)

    elif page == "System Status":
        st.subheader("System Status")

        db_conn = get_database()
        db_health = db_conn.check_integrity()

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Database", "HEALTHY" if db_health.get("is_healthy") else "DEGRADED")
        c2.metric("FK Violations", db_health.get("foreign_key_violations", 0))
        c3.metric("Monitoring", "ACTIVE" if monitoring.is_running else "STOPPED")
        detector = mon_status.get("detector") or {}
        c4.metric("Model", "Loaded" if detector.get("model_loaded") else "Not Loaded")

        st.subheader("Database Management & Integrity")
        col_act1, col_act2 = st.columns(2)
        with col_act1:
            if st.button("Run Online Database Backup", use_container_width=True):
                backup_file = settings.data_dir / "backups" / f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
                if db_conn.backup(backup_file):
                    st.success(f"Database backed up to: `{backup_file.name}`")
                else:
                    st.error("Backup failed. Check logs for details.")
        with col_act2:
            if st.button("Optimize & Vacuum Index", use_container_width=True):
                db_conn.optimize()
                st.success("Database query planner analyzed and indexes optimized.")

        st.json({
            "monitoring": mon_status,
            "database_health": db_health,
        })

    elif page == "Rules":
        st.subheader("Safety Rules")
        rules = monitoring.rule_engine.get_all_rules()
        for rule in rules:
            badge = "ENABLED" if rule["enabled"] else "DISABLED (needs model)"
            st.markdown(
                f"**{rule['name']}** — `{rule['event_type']}` "
                f"| Severity: {rule['severity']} | {badge}"
            )
            st.caption(rule.get("description", ""))

        st.subheader("Restricted Zones")
        zones = monitoring.zone_manager.get_zones()
        for z in zones:
            st.markdown(
                f"**{z['name']}** ({z['severity']}) — {z.get('description', '')}"
            )


if __name__ == "__main__":
    main()
