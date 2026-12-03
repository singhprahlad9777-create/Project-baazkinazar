"""
Model Training monitor page for the Streamlit dashboard.
Displays live training status, epoch progress, losses, and metrics.
"""

from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go


def parse_training_progress(runs_dir: Path) -> dict:
    """Parse YOLO training progress from runs directory."""
    ppe_run = runs_dir / "ppe_yolov8n"
    if not ppe_run.exists():
        return {"status": "not_started"}

    results_csv = ppe_run / "results.csv"
    train_args = ppe_run / "args.yaml"

    info = {
        "status": "training",
        "run_dir": str(ppe_run),
        "results": None,
        "current_epoch": 0,
        "total_epochs": 15,
        "best_weights_exist": (ppe_run / "weights" / "best.pt").exists(),
        "last_weights_exist": (ppe_run / "weights" / "last.pt").exists(),
    }

    if results_csv.exists():
        try:
            df = pd.read_csv(results_csv)
            # Strip whitespace from column names
            df.columns = [c.strip() for c in df.columns]
            info["results"] = df
            if len(df) > 0:
                info["current_epoch"] = int(df["epoch"].iloc[-1])
        except Exception:
            pass

    return info


def render_training_page(project_root: Path):
    """Render the model training monitor in Streamlit."""
    st.subheader("Model Training Monitor")

    runs_dir = project_root / "runs" / "detect"
    progress = parse_training_progress(runs_dir)

    status = progress["status"]

    if status == "not_started":
        st.info("No training runs detected in `runs/detect/` yet.")
        return

    # Check if training is complete
    current_ep = progress["current_epoch"]
    total_ep = progress["total_epochs"]
    is_complete = current_ep >= total_ep
    best_weights_exist = progress["best_weights_exist"]
    
    # Status row
    c1, c2, c3, c4, c5 = st.columns(5)
    
    if is_complete:
        c1.metric("Training Status", "COMPLETED", delta="✓")
    else:
        c1.metric("Current Epoch", f"{current_ep} / {total_ep}")
    
    c2.metric("Target Model", "PPE YOLOv8n")
    c3.metric("Device", "Apple M5 (MPS)")
    c4.metric("Final Weights", "READY" if best_weights_exist else "PENDING")
    
    # Results curves if results.csv exists
    df = progress.get("results")
    
    # Show final metrics if training complete
    if is_complete and df is not None and len(df) > 0:
        last_row = df.iloc[-1]
        mAP50 = last_row.get('metrics/mAP50(B)', 0)
        c5.metric("mAP50", f"{mAP50:.2%}")

    # Progress bar
    if total_ep > 0:
        pct = min(1.0, max(0.0, current_ep / total_ep))
        st.progress(pct, text=f"Training Progress: {pct:.0%}")

    if df is not None and len(df) > 0:
        st.markdown("### Training & Validation Performance Curves")

        tab1, tab2 = st.tabs(["📉 Loss Convergence", "🎯 Precision & mAP Metrics"])

        with tab1:
            fig_loss = go.Figure()
            if "train/box_loss" in df.columns:
                fig_loss.add_trace(go.Scatter(x=df["epoch"], y=df["train/box_loss"], name="Train Box Loss", mode='lines+markers', line=dict(color='#3b82f6', width=2)))
            if "val/box_loss" in df.columns:
                fig_loss.add_trace(go.Scatter(x=df["epoch"], y=df["val/box_loss"], name="Val Box Loss", mode='lines+markers', line=dict(color='#ef4444', width=2)))
            if "train/cls_loss" in df.columns:
                fig_loss.add_trace(go.Scatter(x=df["epoch"], y=df["train/cls_loss"], name="Train Cls Loss", mode='lines+markers', line=dict(color='#10b981', width=2, dash='dot')))
            if "val/cls_loss" in df.columns:
                fig_loss.add_trace(go.Scatter(x=df["epoch"], y=df["val/cls_loss"], name="Val Cls Loss", mode='lines+markers', line=dict(color='#f59e0b', width=2, dash='dot')))
            
            fig_loss.update_layout(
                template="plotly_dark",
                paper_bgcolor="#1a2332",
                plot_bgcolor="#1a2332",
                margin=dict(l=20, r=20, t=30, b=20),
                height=340,
                xaxis=dict(showgrid=True, gridcolor="#273549", title="Epoch"),
                yaxis=dict(showgrid=True, gridcolor="#273549", title="Loss"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            st.plotly_chart(fig_loss, use_container_width=True)

        with tab2:
            fig_map = go.Figure()
            if "metrics/mAP50(B)" in df.columns:
                fig_map.add_trace(go.Scatter(x=df["epoch"], y=df["metrics/mAP50(B)"], name="mAP@50", mode='lines+markers', line=dict(color='#10b981', width=3)))
            if "metrics/mAP50-95(B)" in df.columns:
                fig_map.add_trace(go.Scatter(x=df["epoch"], y=df["metrics/mAP50-95(B)"], name="mAP@50-95", mode='lines+markers', line=dict(color='#6366f1', width=2)))
            if "metrics/precision(B)" in df.columns:
                fig_map.add_trace(go.Scatter(x=df["epoch"], y=df["metrics/precision(B)"], name="Precision", mode='lines+markers', line=dict(color='#38bdf8', width=2, dash='dot')))
            if "metrics/recall(B)" in df.columns:
                fig_map.add_trace(go.Scatter(x=df["epoch"], y=df["metrics/recall(B)"], name="Recall", mode='lines+markers', line=dict(color='#fbbf24', width=2, dash='dot')))
            
            fig_map.update_layout(
                template="plotly_dark",
                paper_bgcolor="#1a2332",
                plot_bgcolor="#1a2332",
                margin=dict(l=20, r=20, t=30, b=20),
                height=340,
                xaxis=dict(showgrid=True, gridcolor="#273549", title="Epoch"),
                yaxis=dict(showgrid=True, gridcolor="#273549", title="Score (0.0 - 1.0)", range=[0, 1]),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            st.plotly_chart(fig_map, use_container_width=True)

        st.markdown("### Epoch-by-Epoch Log")
        st.dataframe(df.tail(10), use_container_width=True)

    # Show training artifacts if available
    ppe_run = runs_dir / "ppe_yolov8n"
    labels_jpg = ppe_run / "labels.jpg"
    results_png = ppe_run / "results.png"

    if labels_jpg.exists() or results_png.exists():
        st.markdown("### Training Artifacts")
        col_a, col_b = st.columns(2)
        with col_a:
            if labels_jpg.exists():
                st.image(str(labels_jpg), caption="Dataset Class Distribution", use_container_width=True)
        with col_b:
            if results_png.exists():
                st.image(str(results_png), caption="Training Results", use_container_width=True)

    # Show final summary if training is complete
    if is_complete and df is not None and len(df) > 0:
        st.divider()
        st.subheader("Training Complete - Final Metrics")
        
        last_row = df.iloc[-1]
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Final mAP50", f"{last_row.get('metrics/mAP50(B)', 0):.2%}")
        with col2:
            st.metric("Final mAP50-95", f"{last_row.get('metrics/mAP50-95(B)', 0):.2%}")
        with col3:
            st.metric("Validation Loss", f"{last_row.get('val/box_loss', 0):.3f}")
        with col4:
            st.metric("Training Time", f"{last_row.get('time', 0)/60:.1f} min")
        
        st.info("✅ PPE detection model is ready and the PPE safety rule is now enabled in the safety engine.")
        st.code("Weights saved to: models/ppe_best.pt")
    
    st.caption("Refresh browser to see latest epoch updates.")
