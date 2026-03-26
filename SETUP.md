# AI Movement Intelligence Platform — Setup Guide

## Prerequisites

- Python 3.10+
- Node.js 18+
- pip / npm

---

## Backend Setup (Flask)

```bash
cd backend

# 1. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt
# YOLOv8 will auto-download the ~6 MB yolov8n.pt weights on first inference.
# DeepSORT also downloads a small re-id model on first use.

# 3. Run the Flask server
python app.py
```

Server starts at: http://localhost:5000

Health check: http://localhost:5000/health

---

## Frontend Setup (React + Vite)

```bash
cd frontend

# 1. Install dependencies
npm install

# 2. Start the dev server
npm run dev
```

Dashboard opens at: http://localhost:5173

> The Vite dev server proxies all /api/* requests to Flask on port 5000,
> so CORS is not an issue during development.

---

## Typical Workflow

1. Open http://localhost:5173
2. Go to the **Upload** page
3. Drag-and-drop or select a video file
4. Choose frame skip (2 = recommended) and mode (full)
5. Click **Generate Heatmap**
6. You are redirected to the **Dashboard**
7. The dashboard auto-polls status every 3 seconds
8. Once processing completes, all panels populate automatically

---

## API Quick Reference

### Upload a video
```
POST /api/upload
Content-Type: multipart/form-data
Body: file=<video file>

Response 201:
{ "video_id": 1, "filename": "video.mp4", "status": "uploaded" }
```

### Trigger processing
```
POST /api/process
Content-Type: application/json
Body: { "video_id": 1, "skip": 2, "mode": "full" }

Response 202:
{ "video_id": 1, "status": "processing" }
```

### Poll status
```
GET /api/status/1

Response 200:
{ "video_id": 1, "status": "done" }   # uploaded | processing | done | error
```

### Get heatmap image
```
GET /api/heatmap/1?type=image
→ Returns PNG file

GET /api/heatmap/1?type=overlay_video
→ Returns MP4 file
```

### Get analytics
```
GET /api/analytics/1

Response 200:
{
  "video_id": 1,
  "total_people": 7,
  "avg_dwell": 4.32,
  "zone_data": {
    "R1C1": { "visits": 3, "dwell_seconds": 12.5, "density": 0.8 },
    "R1C2": { "visits": 1, "dwell_seconds": 2.1, "density": 0.13 },
    ...
  }
}
```

### Get anomalies
```
GET /api/anomalies/1

Response 200:
{
  "video_id": 1,
  "count": 2,
  "anomalies": [
    {
      "id": 1,
      "video_id": 1,
      "person_id": 3,
      "frame_num": 180,
      "timestamp": 6.0,
      "anomaly_type": "stationary",
      "description": "Person 3 has been stationary for 2.4s at (0.45, 0.62)."
    },
    {
      "id": 2,
      "video_id": 1,
      "person_id": -1,
      "frame_num": 250,
      "timestamp": 10.0,
      "anomaly_type": "crowd_spike",
      "description": "Crowd count jumped from 2 to 6 within 10 frames."
    }
  ]
}
```

---

## Without YOLO / DeepSORT

If you don't want to install the heavy ML libraries:

```bash
# Minimal install — uses built-in dummy detections + centroid tracker
pip install flask flask-cors opencv-python werkzeug
```

The system still works end-to-end with synthetic dummy detections.
All heatmaps, analytics, and anomaly detection function normally.

---

## Project Structure

```
heatmap generation/
├── backend/
│   ├── app.py                  ← Flask entry point
│   ├── requirements.txt
│   ├── routes/
│   │   └── video_routes.py     ← All API endpoints
│   ├── services/
│   │   ├── detector.py         ← YOLOv8 (+ dummy fallback)
│   │   ├── tracker.py          ← DeepSORT (+ centroid fallback)
│   │   ├── heatmap.py          ← Gaussian heatmap generation
│   │   ├── analytics.py        ← Zone visit/dwell analytics
│   │   └── anomaly.py          ← Rule-based + Isolation Forest
│   ├── database/
│   │   ├── db.py               ← SQLite init + connection
│   │   └── models.py           ← Data access functions
│   ├── uploads/                ← Uploaded video files
│   └── outputs/                ← Generated heatmaps + overlay videos
│
└── frontend/
    ├── src/
    │   ├── App.jsx             ← Router + nav
    │   ├── pages/
    │   │   ├── Upload.jsx      ← Upload + trigger processing
    │   │   └── Dashboard.jsx   ← Results dashboard
    │   ├── components/
    │   │   ├── VideoPlayer.jsx     ← Overlay video player
    │   │   ├── HeatmapView.jsx     ← Heatmap image display
    │   │   ├── AnalyticsCharts.jsx ← Recharts bar/radar charts
    │   │   └── AnomalyList.jsx     ← Filterable anomaly list
    │   └── services/
    │       └── api.js          ← Axios API client
    ├── package.json
    └── vite.config.js
```
