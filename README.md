# Models

Both weights needed to run the project are already in the repo. Do not train again.

| File | Role |
|------|------|
| `../yolov8n.pt` | Person detection (COCO). Class `person` is 0. |
| `ppe_best.pt` | Custom YOLOv8 PPE model. |

PPE classes: `boots`, `gloves`, `goggles`, `helmet`, `no-boots`, `no-gloves`, `no-goggles`, `no-helmet`, `no-vest`, `vest`.

Training datasets are not included. They are not required to detect, track, or open the dashboard.
