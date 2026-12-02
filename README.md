# ARCHIVE-09 // Real-Time Social Media Fake Profile Detection

A **detection-only** social media authenticity analysis platform styled as a **Classified Analog Intelligence Archive** (manila folders, aged ivory documents, redaction bars, typewriter typography, military-green telemetry console, and Framer Motion transitions).

## Architecture
- **Backend**: Python 3.12, FastAPI, SQLAlchemy (PostgreSQL 16 / SQLite fallback), WebSockets, Scikit-learn (`RandomForestClassifier` + `StandardScaler`), Pandas, NumPy, Pillow, httpx.
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Framer Motion.
- **8 Platform Adapters**: Reddit (public JSON API), YouTube (Data API v3), X/Twitter (API v2), Instagram (Meta Graph API), Facebook (Meta Graph API), TikTok (Display/Research API), LinkedIn (API), Telegram (Bot API `getChat`). Unavailable APIs are reported explicitly as `INCONCLUSIVE` without bypassing auth or fabricating data.
- **8 Independent Detection Modules**: Metadata, Follower, Engagement, Behavioral, Content, Image Intelligence (perceptual dHash), Network Cluster Analysis, and ML Classification (`GENUINE INDICATORS` | `SUSPICIOUS` | `INCONCLUSIVE`).

## Quick Start

### Backend
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### Frontend
```powershell
cd frontend
npm run dev
```

### Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### Docker Compose (PostgreSQL + Backend + Frontend)
```powershell
docker compose up --build
```
