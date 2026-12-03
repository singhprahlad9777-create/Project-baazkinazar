"""
Hazard Zone Configuration page for the Streamlit dashboard.
Enables creating, customizing, previewing, and managing restricted polygon danger zones.
"""

import json
import cv2
import numpy as np
import streamlit as st

ZONE_PRESETS = {
    "Camera Center Danger Zone (Desk / Webcam Test)": [
        [0.2, 0.2], [0.8, 0.2], [0.8, 0.8], [0.2, 0.8]
    ],
    "Heavy Machinery Perimeter (Bottom-Left)": [
        [0.0, 0.6], [0.35, 0.6], [0.35, 1.0], [0.0, 1.0]
    ],
    "Forklift & Loading Corridor (Bottom-Right)": [
        [0.65, 0.6], [1.0, 0.6], [1.0, 1.0], [0.65, 1.0]
    ],
    "High Voltage / Electrical Panel (Top-Right)": [
        [0.7, 0.0], [1.0, 0.0], [1.0, 0.4], [0.7, 0.4]
    ],
    "Chemical Storage Vault (Top-Left)": [
        [0.0, 0.0], [0.35, 0.0], [0.35, 0.4], [0.0, 0.4]
    ],
    "Conveyor Belt Center Track": [
        [0.25, 0.35], [0.75, 0.35], [0.75, 0.65], [0.25, 0.65]
    ],
}


def render_zones_page(monitoring_service):
    """Render the interactive Hazard Zone management view."""
    st.subheader("⚠️ Custom Hazard & Restricted Zones")
    st.caption("Define geometric exclusion zones and danger perimeters to monitor unauthorized personnel access in real time.")

    zone_manager = monitoring_service.zone_manager
    zones = zone_manager.get_zones()

    tab_overview, tab_create, tab_export = st.tabs([
        f"Active Zones ({len(zones)})",
        "➕ Add / Draw Zone",
        "📁 Backup & JSON Config"
    ])

    with tab_overview:
        c_left, c_right = st.columns([3, 2])
        
        with c_left:
            st.markdown("#### Live Zone Map Preview")
            # Generate preview frame (640x480) with zone polygons
            preview_img = _generate_zone_preview(zones, monitoring_service)
            st.image(preview_img, channels="RGB", use_container_width=True, caption="Calibrated Camera Field of View (640x480)")

        with c_right:
            st.markdown("#### Configured Perimeters")
            if not zones:
                st.info("No restricted zones configured. Create a zone to monitor intrusions.")
            else:
                for idx, z in enumerate(zones):
                    border_color = "#ef4444" if z.get("severity") == "critical" else "#f59e0b"
                    with st.container():
                        st.markdown(
                            f"""
                            <div style="border-left: 4px solid {border_color}; padding: 8px 12px; margin-bottom: 8px; background: #1a2332; border-radius: 4px;">
                                <strong style="color: #f3f4f6;">{z.get('name', 'Unnamed Zone')}</strong>
                                <span style="float: right; font-size: 0.8rem; color: {border_color}; font-weight: bold;">{z.get('severity', 'warning').upper()}</span>
                                <div style="font-size: 0.82rem; color: #9ca3af; margin-top: 4px;">{z.get('description', '')}</div>
                                <div style="font-size: 0.75rem; color: #6b7280; margin-top: 2px;">Vertices: {len(z.get('points', []))} points</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                        if st.button(f"🗑️ Delete Zone '{z.get('name')}'", key=f"del_zone_{idx}", use_container_width=True):
                            zone_manager.remove_zone(z.get("name"))
                            monitoring_service.sync_zones()
                            st.success(f"Removed zone: {z.get('name')}")
                            st.rerun()

                st.divider()
                if st.button("Reset to Factory Defaults", use_container_width=True):
                    from safety.zone_manager import DEFAULT_ZONES
                    zone_manager.zones = [dict(z) for z in DEFAULT_ZONES]
                    monitoring_service.sync_zones()
                    st.success("Zones reset to factory defaults.")
                    st.rerun()

    with tab_create:
        st.markdown("#### Add New Hazard Zone")
        col_form1, col_form2 = st.columns(2)
        
        with col_form1:
            zone_name = st.text_input("Zone Name", placeholder="e.g. Robot Cell Alpha Perimeter")
            severity = st.selectbox("Severity Level", ["critical", "warning"], index=0)
            description = st.text_area("Description / Safety Directive", placeholder="e.g. Mandatory hardhat and protective barrier zone.")

        with col_form2:
            preset_choice = st.selectbox(
                "Select Geometry Template / Preset",
                ["Custom Normalized Points"] + list(ZONE_PRESETS.keys())
            )

            if preset_choice == "Custom Normalized Points":
                default_pts = "[[0.1, 0.1], [0.4, 0.1], [0.4, 0.4], [0.1, 0.4]]"
                points_raw = st.text_area(
                    "Polygon Points JSON (normalized coordinates [0.0 - 1.0])",
                    value=default_pts,
                    help="Array of [x, y] coordinates from top-left (0,0) to bottom-right (1,1)"
                )
            else:
                points_raw = json.dumps(ZONE_PRESETS[preset_choice])
                st.code(points_raw, language="json")

        if st.button("💾 Save & Activate Hazard Zone", type="primary", use_container_width=True):
            if not zone_name.strip():
                st.error("Please provide a valid zone name.")
            else:
                try:
                    points = json.loads(points_raw)
                    if not isinstance(points, list) or len(points) < 3:
                        st.error("A zone polygon must contain at least 3 [x, y] coordinate pairs.")
                    else:
                        new_zone = {
                            "name": zone_name.strip(),
                            "points": points,
                            "severity": severity,
                            "description": description.strip(),
                            "frame_width": 640,
                            "frame_height": 480,
                        }
                        zone_manager.add_zone(new_zone)
                        monitoring_service.sync_zones()
                        st.success(f"Hazard Zone '{zone_name}' successfully configured and activated!")
                        st.rerun()
                except Exception as e:
                    st.error(f"Invalid JSON coordinates: {e}")

    with tab_export:
        st.markdown("#### Configuration Import / Export")
        st.json(zones)
        st.download_button(
            "⬇️ Download zones.json",
            data=json.dumps(zones, indent=2),
            file_name="zones.json",
            mime="application/json",
            use_container_width=True,
        )


def _generate_zone_preview(zones: list, monitoring_service) -> np.ndarray:
    """Generate visual preview frame with translucent zone polygons."""
    frame = None
    if monitoring_service.is_running:
        frame = monitoring_service.processor.get_latest_raw_frame()
    
    if frame is None:
        # Create dark blueprint canvas (480x640)
        frame = np.full((480, 640, 3), 24, dtype=np.uint8)
        # Add blueprint grid
        for x in range(0, 640, 40):
            cv2.line(frame, (x, 0), (x, 480), (35, 45, 60), 1)
        for y in range(0, 480, 40):
            cv2.line(frame, (0, y), (640, y), (35, 45, 60), 1)
        cv2.putText(frame, "CALIBRATION GRID (640x480)", (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (90, 110, 140), 1)
    else:
        frame = cv2.resize(frame, (640, 480))

    h, w = frame.shape[:2]
    overlay = frame.copy()

    for zone in zones:
        points = zone.get("points", [])
        if not points:
            continue
        
        pts = np.array([[int(p[0] * w), int(p[1] * h)] for p in points], dtype=np.int32)
        color = (0, 0, 220) if zone.get("severity") == "critical" else (0, 165, 255)
        
        # Fill polygon
        cv2.fillPoly(overlay, [pts], color)
        # Outline polygon
        cv2.polylines(frame, [pts], True, color, 2)
        
        # Label zone
        if len(points) > 0:
            lx, ly = int(points[0][0] * w) + 5, int(points[0][1] * h) + 20
            cv2.putText(frame, zone.get("name", ""), (lx, ly), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)

    # Blend overlay with 0.35 opacity
    cv2.addWeighted(overlay, 0.35, frame, 0.65, 0, frame)
    return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
