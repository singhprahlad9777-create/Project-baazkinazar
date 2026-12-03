# Baaz Ki Nazar

**3Titans — factory safety, watched in real time.**

Point a webcam or a video file at the floor. The app finds people, checks whether they are wearing PPE, and warns when someone steps into a danger zone. A supervisor can confirm or dismiss every alert.

You do **not** need to train anything. The models are already in this repository.

```
OBSERVE  →  DETECT  →  TRACK  →  EVALUATE  →  ALERT  →  REVIEW
```

---

## What this project does

Baaz Ki Nazar is a factory safety monitor built for the **3Titans** team.

| It watches for | How |
|---|---|
| People on camera | YOLOv8 (`yolov8n.pt`) |
| Same person across frames | ByteTrack (temporary IDs only) |
| Missing PPE | Custom model (`models/ppe_best.pt`) |
| Restricted areas | Polygons you draw in the dashboard |
| Repeated or noisy alerts | Cooldown so the same event is not spammed |

**PPE classes:** `helmet`, `vest`, `goggles`, `gloves`, `boots`, and the matching missing classes (`no-helmet`, `no-vest`, `no-goggles`, `no-gloves`, `no-boots`).

It does **not** do face recognition and it does **not** store a permanent worker identity. Track IDs exist only for the current session. A person still decides whether an alert is real.

---

## Run it (about 5 minutes)

You need **Python 3.11** and a webcam, or any `.mp4` video.

### 1. Clone

```bash
git clone https://github.com/singhprahlad9777-create/Project-baazkinazar.git
cd Project-baazkinazar
```

### 2. Create a virtual environment

macOS / Linux:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

Windows (PowerShell):

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure

```bash
cp .env.example .env
```

Windows:

```powershell
copy .env.example .env
```

Open `.env` and set the device:

| Machine | Set this |
|---|---|
| Mac with Apple silicon (M1/M2/M3/M4) | `YOLO_DEVICE=mps` |
| Any laptop CPU | `YOLO_DEVICE=cpu` |
| NVIDIA GPU | `YOLO_DEVICE=cuda` |

`mps` is the default. On Windows or a machine without an Apple GPU, change it to `cpu` or the app will fail to load the model.

If `pip install torch` fails, install PyTorch for your system from [pytorch.org](https://pytorch.org), then run `pip install -r requirements.txt` again.

### 5. Start the dashboard

```bash
streamlit run app.py
```

Open **http://localhost:8501**

1. Sidebar → **Live Monitoring**
2. Allow the camera if the browser asks
3. You should see boxes on people and PPE labels

The database is created automatically at `data/baaz_ki_nazar.db` the first time you start the app.

---

## Other ways to run it

**Desktop window** (no browser, press `q` to quit):

```bash
python scripts/run_live.py --source 0
```

Use a video file instead of a webcam:

```bash
python scripts/run_live.py --source /path/to/video.mp4
```

**API only** (interactive docs at http://127.0.0.1:8000/docs):

```bash
python backend/main.py
```

**Tests:**

```bash
pytest -v
```

**Docker:**

```bash
docker build -t baazkinazar .
docker run --rm -p 8501:8501 -e YOLO_DEVICE=cpu baazkinazar
```

---

## Dashboard pages

| Page | What you use it for |
|---|---|
| Overview | Counts and whether monitoring is running |
| Live Monitoring | Camera with boxes, PPE, and zones |
| Hazard Zones | Draw polygon danger zones on the frame |
| Alert Center | Open warnings and critical events |
| Event History | Search older events |
| Event Review | Confirm or dismiss an alert |
| Compliance Reports | Charts and CSV export |
| Model Training | Charts from training (view only — training is already done) |
| System Status | Database and service health |
| Rules | Turn safety rules and thresholds on or off |

---

## Models already in the repo

| File | Size | Job |
|---|---|---|
| `yolov8n.pt` | ~6 MB | Finds people |
| `models/ppe_best.pt` | ~6 MB | Finds PPE and missing PPE |

Datasets are **not** in this repo. They are large and you do not need them to run detection.

---

## Project layout

```
app.py                  start the dashboard from here
yolov8n.pt              person model
models/ppe_best.pt      PPE model
vision/                 camera, detect, track, draw
safety/                 zones, rules, events
backend/                FastAPI
dashboard/              Streamlit pages
database/               SQLite
config/settings.py      defaults
scripts/run_live.py     OpenCV window
tests/                  pytest
.env.example            copy this to .env
```

---

## Useful settings (`.env`)

| Variable | Meaning | Example |
|---|---|---|
| `CAMERA_SOURCE` | Webcam index, video path, or RTSP URL | `0` |
| `YOLO_DEVICE` | Where inference runs | `cpu` |
| `YOLO_CONFIDENCE` | Minimum person score | `0.5` |
| `FRAME_SKIP` | Detect every Nth frame (higher = faster) | `2` |
| `FRAME_WIDTH` / `FRAME_HEIGHT` | Capture size | `640` / `480` |

---

## Stack

Python 3.11 · YOLOv8 (Ultralytics) · OpenCV · ByteTrack (supervision) · PyTorch · FastAPI · Streamlit · Plotly · SQLite · Pytest

---

## If something fails

**`streamlit: command not found`**  
The virtual environment is not active. Run `source .venv/bin/activate` and try again.

**Model / MPS / CUDA error on startup**  
Set `YOLO_DEVICE=cpu` in `.env` and restart.

**Camera stays black**  
Another app is using the webcam, or the browser blocked it. You can also run `python scripts/run_live.py --source 0`.

**No PPE boxes**  
Person boxes come from `yolov8n.pt`. PPE labels come from `models/ppe_best.pt`. Both files must stay in the folders shown above.

---

Built by **3Titans** for factory safety monitoring.
