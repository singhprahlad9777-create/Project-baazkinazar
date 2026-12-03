"""Live monitoring page for the Streamlit dashboard."""

import time
import cv2
import streamlit as st


def render_monitoring(monitoring_service, api_base: str = ""):
    """Render live monitoring controls and video feed."""
    st.subheader("Live Monitoring")

    col_ctrl, col_src = st.columns([1, 2])

    with col_ctrl:
        is_running = monitoring_service.is_running

        if not is_running:
            if st.button("Start Monitoring", type="primary", use_container_width=True):
                source = st.session_state.get("camera_source", "0")
                ok = monitoring_service.start(camera_source=source)
                if ok:
                    st.success("Monitoring started")
                    st.rerun()
                else:
                    st.error("Failed to start — check camera/source")
        else:
            if st.button("Stop Monitoring", type="secondary", use_container_width=True):
                monitoring_service.stop()
                st.info("Monitoring stopped")
                st.rerun()

    with col_src:
        source_options = {
            "Webcam (0)": "0",
            "Sample test image (test_image.jpg)": "test_image.jpg",
        }
        selected = st.selectbox(
            "Video Source",
            options=list(source_options.keys()),
            disabled=is_running,
        )
        st.session_state["camera_source"] = source_options[selected]

        custom = st.text_input(
            "Or custom video / image path / RTSP URL",
            value="",
            disabled=is_running,
            placeholder="/path/to/video.mp4 or rtsp://... or photo.jpg",
        )
        if custom.strip() and not is_running:
            st.session_state["camera_source"] = custom.strip()

    st.divider()

    # Use a fixed-height placeholder for the video feed to reduce layout shifting
    frame_placeholder = st.empty()
    status_placeholder = st.empty()

    if is_running:
        status = monitoring_service.get_status()
        status_placeholder.info(
            f"Status: {status.get('safety_status', 'safe').upper()} | "
            f"FPS: {status.get('fps', 0):.1f} | "
            f"Detections: {status.get('detection_count', 0)} | "
            f"Inference: {status.get('inference_time_ms', 0):.0f}ms"
        )

        frame = monitoring_service.get_latest_frame()
        if frame is not None:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            # Reduce image size slightly and enforce aspect ratio to stop layout jumping
            frame_placeholder.image(rgb, channels="RGB", use_container_width=True)
        else:
            frame_placeholder.warning("Waiting for frames...")

        # Increased sleep to reduce reruns and scroll-reset frequency
        time.sleep(0.2)
        st.rerun()
    else:
        frame_placeholder.info("Monitoring is stopped. Press Start to begin.")
