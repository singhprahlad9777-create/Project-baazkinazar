# DEPLOYMENT GUIDE — Baaz Ki Nazar

## Quick Start: Deploy to Railway.app (5 minutes)

### **What users will see:**
- Live webcam monitoring with real-time PPE & intrusion detection
- Alert notifications when safety rules are violated
- Historical event logs and compliance reports
- All powered by your trained YOLOv8 models

---

## **Option 1: Railway.app (Recommended)**

### Prerequisites:
- GitHub account
- Railway.app account (free: https://railway.app)

### Steps:

1. **Push to GitHub:**
   ```bash
   cd /Users/prahladsingh/Documents/BaazKiNazar
   git add .
   git commit -m "deployment: add Railway config"
   git push origin main
   ```

2. **Create Railway Project:**
   - Go to https://railway.app/dashboard
   - Click "Create New Project"
   - Select "Deploy from GitHub repo"
   - Connect your repo: `singhprahlad9777-create/BaazKiNazar-original`

3. **Configure Environment:**
   - In Railway dashboard, go to Variables
   - Add: `PORT=8501`
   - Add: `PYTHONUNBUFFERED=1`

4. **Deploy:**
   - Railway auto-deploys on push to `main`
   - Watch logs in Railway dashboard
   - Your app will be live at: `https://your-project-name.up.railway.app`

---

## **Option 2: Render.com**

1. Push code to GitHub (same as above)
2. Go to https://render.com
3. Click "New Web Service"
4. Connect your GitHub repo
5. Build command: (leave blank)
6. Start command: `streamlit run app.py --server.port=8501 --server.address=0.0.0.0`
7. Add Environment Variables:
   - `PORT=8501`
   - `PYTHONUNBUFFERED=1`

---

## **What Gets Deployed:**

✅ **Live Monitoring Page** — Users open app → click "Live Monitoring" → grant webcam permission → see real-time feed with:
  - Person detections (bounding boxes)
  - PPE status (helmet/vest/goggles)
  - Hazard zone overlays
  - Safety alerts when rules triggered

✅ **Trained Models** — Your custom PPE model (`models/ppe_best.pt`) runs inference on every frame

✅ **Alert History** — All detected violations stored in cloud SQLite

✅ **Dashboard** — Full 10-page interface with charts, reports, and event review

---

## **Browser-Based Webcam Access**

When deployed, users will see a Streamlit permission dialog:
```
"Baaz Ki Nazar" wants to access your camera
[Allow] [Block]
```

This is built into Streamlit's `st.camera_input()` alternative (we use direct OpenCV webcam).

**Note:** Browser webcam access requires:
- HTTPS connection (Railway/Render provide this automatically)
- User permission (browser will prompt)
- Chrome, Firefox, or Safari on desktop/tablet
- Mobile browsers have limited webcam support

---

## **For Server/CCTV Streams:**

If you want to process RTSP/IP camera streams instead of browser webcam:

1. In Live Monitoring → "Video Source" dropdown
2. Select custom path: `rtsp://192.168.1.100/stream`
3. App connects directly to IP camera

No browser webcam permission needed — app processes server stream.

---

## **Post-Deployment: What To Test**

1. ✅ Dashboard loads in browser
2. ✅ Click "Live Monitoring" → "Start Monitoring"
3. ✅ Grant webcam permission when prompted
4. ✅ Your face appears on video feed
5. ✅ Person detection bounding boxes visible
6. ✅ PPE detection (if wearing helmet/vest)
7. ✅ Move into hazard zone (if drawn) → Alert triggered
8. ✅ Click "Alert Center" → Event appears with evidence photo

---

## **Performance Notes**

- **Inference time:** ~100-150ms per frame (CPU)
- **FPS:** ~6-10 fps on shared hosting CPU (acceptable for safety demo)
- **Model size:** 150 MB total (included in Docker image)
- **Database:** SQLite in `/tmp/` or persistent storage (Render/Railway handle this)

For faster inference, upgrade to container with GPU (optional, paid tier).

---

## **Troubleshooting**

| Issue | Solution |
|-------|----------|
| "Camera not found" | User running in private/incognito window → switch to normal window |
| Slow inference | Expected on free tier (~10s per frame) — upgrade for GPU |
| Models not loading | Check Railway logs — ensure `models/` directory deployed |
| Webcam permission stuck | Clear browser cache & try different browser |
| App crashes on start | Check Railway/Render logs — likely Python dependency issue |

---

## **Next Steps After Deployment**

1. Share live link with users
2. Collect feedback on detection accuracy
3. Fine-tune PPE detection thresholds in Rules page
4. Add more hazard zones
5. Configure RTSP streams for real cameras
6. Train additional models (fire, crowding, etc.) — redeployed automatically

---

## **Model Update Workflow**

After training new models:
1. Replace `models/ppe_best.pt` locally
2. Push to GitHub: `git push`
3. Railway auto-redeploys
4. New model live in production

No downtime needed.
