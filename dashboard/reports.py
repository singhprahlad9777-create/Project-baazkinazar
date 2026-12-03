"""
Safety Compliance & Audit Reporting module for the Streamlit dashboard.
Generates interactive, industrial-grade Plotly visualizations, compliance KPIs, and audit exports.
"""

from datetime import datetime, timedelta
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go


HUMAN_EVENT_NAMES = {
    "ppe_missing": "PPE Violation",
    "restricted_zone": "Restricted Zone Entry",
    "inactivity": "Worker Inactivity",
    "crowding": "Area Crowding",
    "fall_detected": "Fall Detection",
    "fire_smoke": "Fire / Smoke",
}

SEVERITY_COLORS = {
    "CRITICAL": "#ef4444",
    "WARNING": "#f59e0b",
    "SAFE": "#10b981",
    "RESOLVED": "#3b82f6",
}


def render_reports_page(event_service):
    """Render the safety audit and compliance reports page."""
    st.subheader("📊 Plant Safety Compliance & Audit Intelligence")
    st.caption("Comprehensive safety audit analytics, breach distribution, chronological incident trends, and executive exports.")

    # Timeframe selection
    col_f1, col_f2 = st.columns([2, 2])
    with col_f1:
        time_range = st.selectbox(
            "Audit Timeframe",
            ["Last 24 Hours", "Last 7 Days", "Last 30 Days", "All Historical Data"],
            index=1,
        )

    # Fetch events
    events, _ = event_service.list_events(limit=2000)

    # Filter events based on timeframe
    now = datetime.now()
    if time_range == "Last 24 Hours":
        cutoff = now - timedelta(days=1)
    elif time_range == "Last 7 Days":
        cutoff = now - timedelta(days=7)
    elif time_range == "Last 30 Days":
        cutoff = now - timedelta(days=30)
    else:
        cutoff = None

    filtered_events = []
    for e in events:
        try:
            event_dt = datetime.fromisoformat(e.created_at)
            if cutoff is None or event_dt >= cutoff:
                filtered_events.append(e)
        except Exception:
            filtered_events.append(e)

    total_count = len(filtered_events)
    critical_count = sum(1 for e in filtered_events if e.severity == "critical")
    warning_count = sum(1 for e in filtered_events if e.severity == "warning")
    resolved_count = sum(1 for e in filtered_events if e.status == "resolved")
    reviewed_count = sum(1 for e in filtered_events if e.review_status != "pending")

    # Compliance Score calculation
    base_score = 100.0
    penalty = (critical_count * 2.5) + (warning_count * 0.8)
    compliance_score = max(0.0, min(100.0, base_score - penalty))

    # Top KPI Metrics Cards
    k1, k2, k3, k4 = st.columns(4)
    k1.metric(
        "Compliance Health Index",
        f"{compliance_score:.1f}%",
        delta="Optimal" if compliance_score >= 85 else ("Action Req." if compliance_score >= 70 else "High Risk"),
    )
    k2.metric("Total Incident Count", total_count)
    k3.metric("Critical Safety Breaches", critical_count, delta=f"-{critical_count}" if critical_count > 0 else "0", delta_color="inverse")
    k4.metric("Supervisor Review Rate", f"{(reviewed_count / total_count * 100) if total_count > 0 else 100:.0f}%")

    st.divider()

    if total_count == 0:
        st.success("🎉 Zero safety violations recorded in the selected audit timeframe!")
        return

    # Data transformation for visualization
    records = []
    for e in filtered_events:
        try:
            dt = datetime.fromisoformat(e.created_at)
            formatted_date = dt.strftime("%Y-%m-%d")
            formatted_hour = dt.strftime("%Y-%m-%d %H:00")
        except Exception:
            formatted_date = e.created_at[:10]
            formatted_hour = e.created_at[:13] + ":00"

        records.append({
            "Event ID": e.id,
            "Timestamp": e.created_at[:19],
            "Date": formatted_date,
            "Hour": formatted_hour,
            "Raw Type": e.event_type,
            "Hazard Category": HUMAN_EVENT_NAMES.get(e.event_type, e.event_type.replace("_", " ").title()),
            "Severity": e.severity.upper(),
            "Confidence Val": float(e.confidence),
            "Confidence": f"{e.confidence:.0%}",
            "Description": e.description,
            "Camera": e.camera_id,
            "Status": e.status.title(),
            "Review Status": e.review_status.replace("_", " ").title(),
        })
    df = pd.DataFrame(records)

    # Row 1: Charts (Severity Donut & Hazard Category Breakdown)
    c1, c2 = st.columns(2)

    with c1:
        st.markdown("##### 🚨 Breach Severity Breakdown")
        sev_df = df["Severity"].value_counts().reset_index()
        sev_df.columns = ["Severity", "Count"]
        
        colors = [SEVERITY_COLORS.get(s, "#94a3b8") for s in sev_df["Severity"]]
        
        fig_donut = go.Figure(data=[go.Pie(
            labels=sev_df["Severity"],
            values=sev_df["Count"],
            hole=0.55,
            marker=dict(colors=colors, line=dict(color='#0f1419', width=2)),
            textinfo='label+percent',
            hoverinfo='label+value+percent',
        )])
        fig_donut.update_layout(
            template="plotly_dark",
            paper_bgcolor="#1a2332",
            plot_bgcolor="#1a2332",
            margin=dict(l=20, r=20, t=30, b=20),
            height=320,
            showlegend=True,
            legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5),
        )
        st.plotly_chart(fig_donut, use_container_width=True)

    with c2:
        st.markdown("##### 🛡️ Violations by Hazard Category")
        type_df = df["Hazard Category"].value_counts().reset_index()
        type_df.columns = ["Category", "Count"]

        fig_bar = px.bar(
            type_df,
            x="Count",
            y="Category",
            orientation="h",
            text="Count",
            color="Category",
            color_discrete_sequence=["#f59e0b", "#ef4444", "#3b82f6", "#8b5cf6", "#ec4899", "#10b981"],
        )
        fig_bar.update_layout(
            template="plotly_dark",
            paper_bgcolor="#1a2332",
            plot_bgcolor="#1a2332",
            margin=dict(l=20, r=20, t=30, b=20),
            height=320,
            showlegend=False,
            xaxis=dict(showgrid=True, gridcolor="#273549", title="Incident Frequency"),
            yaxis=dict(title="", autorange="reversed"),
        )
        fig_bar.update_traces(textposition="outside")
        st.plotly_chart(fig_bar, use_container_width=True)

    # Row 2: Chronological Timeline Trend
    st.markdown("##### 📈 Incident Timeline Trend")
    
    # Choose grouping based on timeframe
    if time_range == "Last 24 Hours":
        trend_df = df.groupby(["Hour", "Severity"]).size().reset_index(name="Incidents")
        x_col = "Hour"
        x_title = "Hour of Day"
    else:
        trend_df = df.groupby(["Date", "Severity"]).size().reset_index(name="Incidents")
        x_col = "Date"
        x_title = "Date"

    color_map = {"CRITICAL": "#ef4444", "WARNING": "#f59e0b"}

    fig_timeline = px.line(
        trend_df,
        x=x_col,
        y="Incidents",
        color="Severity",
        color_discrete_map=color_map,
        markers=True,
        line_shape="spline",
    )
    fig_timeline.update_layout(
        template="plotly_dark",
        paper_bgcolor="#1a2332",
        plot_bgcolor="#1a2332",
        margin=dict(l=20, r=20, t=20, b=20),
        height=280,
        xaxis=dict(showgrid=True, gridcolor="#273549", title=x_title),
        yaxis=dict(showgrid=True, gridcolor="#273549", title="Number of Breaches", rangemode="tozero"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig_timeline.update_traces(line=dict(width=3), marker=dict(size=8))
    st.plotly_chart(fig_timeline, use_container_width=True)

    st.divider()

    # Row 3: Export & Download Section
    st.markdown("#### 📥 Export Audit Documentation")
    
    col_exp1, col_exp2 = st.columns(2)
    with col_exp1:
        export_columns = [
            "Event ID", "Timestamp", "Hazard Category", "Severity",
            "Confidence", "Description", "Camera", "Status", "Review Status"
        ]
        csv_data = df[export_columns].to_csv(index=False).encode("utf-8")
        st.download_button(
            "📄 Export CSV Violation Spreadsheet",
            data=csv_data,
            file_name=f"safety_compliance_audit_{now.strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
            use_container_width=True,
        )

    with col_exp2:
        cat_summary_str = "\n".join([f"  - {row['Category']}: {row['Count']} events" for _, row in type_df.iterrows()])
        report_text = f"""================================================================================
                    BAAZ KI NAZAR — FACTORY SAFETY COMPLIANCE AUDIT
================================================================================
Generated On: {now.strftime('%Y-%m-%d %H:%M:%S')}
Audit Period: {time_range}
Facility: 3Titans Smart Factory Plant 1

EXECUTIVE SUMMARY
-----------------
* Plant Compliance Index   : {compliance_score:.1f}%
* Total Recorded Incidents : {total_count}
* Critical Safety Breaches : {critical_count}
* Warning Incidents        : {warning_count}
* Supervisor Action Rate   : {(reviewed_count / total_count * 100) if total_count > 0 else 100:.1f}%

INCIDENT DISTRIBUTION BY HAZARD CATEGORY:
{cat_summary_str}

RECOMMENDED SAFETY ACTIONS:
1. Conduct targeted safety review on highest recurring breach categories.
2. Verify PPE compliance checkpoint sensors and mandatory gear adherence.
3. Review perimeter floor markings for heavy machinery and forklift danger zones.
================================================================================
"""
        st.download_button(
            "📋 Export Executive Audit Summary (.txt)",
            data=report_text,
            file_name=f"executive_safety_report_{now.strftime('%Y%m%d')}.txt",
            mime="text/plain",
            use_container_width=True,
        )

    # Detailed Incident Table
    st.markdown("#### Detailed Safety Audit Trail")
    st.dataframe(
        df[[
            "Timestamp", "Hazard Category", "Severity", "Confidence",
            "Description", "Status", "Review Status", "Camera"
        ]],
        use_container_width=True,
    )
