# ArchVastu AI — Text & Voice to 3D Architecture Generator

<div align="center">

![ArchVastu AI](https://img.shields.io/badge/ArchVastu-AI-c8a96e?style=for-the-badge&logo=react)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?style=for-the-badge&logo=fastapi)
![React](https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react)
![Three.js](https://img.shields.io/badge/Three.js-r165-black?style=for-the-badge&logo=three.js)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

**BIS685 Capstone Project · ISE Department · Atria Institute of Technology · 2026**

*Convert natural language into complete architectural floor plans with 2D blueprints, interactive 3D models, Vastu analysis, and cost estimates — in seconds.*

</div>

---

## What is ArchVastu AI?

ArchVastu AI is a full-stack AI-powered web application that bridges the gap between a homeowner's imagination and professional architectural design. A user simply describes their dream home in plain English or Hinglish — via text or voice — and the system instantly produces:

- A **structured room layout** (constraints extracted by NLP)
- A **2D architectural SVG floor plan** with rooms, doors, windows, and a north arrow
- An **interactive 3D model** with per-room furniture (beds, sofas, kitchen counters, etc.)
- A **Vastu Shastra compliance report** (score, grade, violations, recommendations)
- A **detailed construction cost estimate** (Bengaluru rates, 4 quality tiers, EMI)

---

## Live Demo

Type: `3BHK south-facing house, 1200 sqft, 2 bathrooms, pooja room, balcony`

| Step | Output |
|------|--------|
| NLP Extraction | BHK=3, Area=1200 sqft, Orientation=south, Rooms=[living, 3×bed, 2×bath, kitchen, pooja, balcony] |
| Floor Plan | SVG with 10 rooms, Vastu-zoned, doors + windows |
| 3D Model | Isometric view — wood floors, beds with pillows, sofa + TV, kitchen counter, toilet + sink |
| Vastu Score | 82/100 — Grade: Good |
| Cost Estimate | ₹32,45,000 — EMI ₹26,800/month @ 8.5% for 20 years |

---

## Features

### 🧠 AI & NLP
- **spaCy rule-based extractor** — parses BHK count, area (sqft/sq m), orientation, room types, kitchen type, and style from free-form text
- **BERT NER** integration (optional, falls back to spaCy gracefully)
- **Hinglish support** — understands mixed Hindi-English input
- **Constraint validation** — catches impossible layouts (e.g. 10 bedrooms in 400 sqft)

### 🏠 Floor Plan Generation
- **Pure Python SVG generator** — no external dependencies
- **Vastu-aware room placement** — kitchen in SE, pooja in NE, master bedroom in SW, etc.
- **Grid-based layout** — no overlapping rooms, proportional sizing
- **Architectural details** — door arcs, window lines, area labels, north compass, scale bar
- **Download** as SVG or PNG

### 🧱 Interactive 3D Viewer
- **Pure Three.js** — no React Three Fiber, maximum stability
- **Per-room furniture** generated from room type:
  - Bedroom → Bed (headboard, pillows, wardrobe)
  - Living Room → Sofa (with arms), coffee table, TV unit, plant
  - Kitchen → L-shaped counter, stove burners, sink
  - Bathroom → Toilet (tank + seat), pedestal sink, tap
  - Dining → Table + 4 chairs
  - Pooja Room → Altar with dome, plant
- **Textured floors** — warm wood for bedrooms/living, cool tile for kitchen/bathroom, marble for entrance
- **Realistic lighting** — directional sun, warm fill, cool fill
- **Camera presets** — Isometric, Top, Front, Free
- **Room selection** — click any room to see info card
- **Wireframe toggle**, fullscreen mode, room legend

### 🪬 Vastu Shastra Engine
- **30 architectural rules** covering:
  - Entrance / main door directions (North, East, Northeast preferred)
  - Kitchen placement (Southeast zone)
  - Master bedroom (Southwest zone)
  - Bathroom (Northwest zone, avoid Northeast)
  - Pooja room (Northeast zone)
  - Living room (North/East zone)
  - Staircase, overhead beams, toilet placement
- **Scoring** — 0–100 with grade (Excellent / Good / Average / Poor)
- **Violations, warnings, recommendations** separately categorised

### 💰 Construction Cost Estimator
- **Bengaluru market rates** (2026)
- **4 quality tiers** — Basic / Standard / Premium / Luxury
- **Breakdown** — Structure, Finishing, Fixtures line items
- **EMI calculator** — 8.5% interest, 20-year tenure
- **City multipliers** — supports other Indian cities

### 🎙️ Voice Input
- Browser **MediaRecorder API** → WebM/MP4 audio
- **OpenAI Whisper** transcription (optional, degrades gracefully)
- Real-time waveform animation during recording

### 📜 History & Export
- **SQLite** session history — all generations saved automatically
- **Export** — SVG, PNG, GLTF 3D model, text report
- **Refine** — conversational follow-up to update any constraint

---

## Tech Stack

### Backend
| Component | Technology |
|-----------|-----------|
| API Framework | FastAPI 0.111 + Uvicorn |
| NLP | spaCy 3.7 (`en_core_web_sm`) |
| NLP (optional) | BERT NER (Hugging Face Transformers) |
| Schema Validation | Pydantic v2 |
| Database | SQLite + SQLAlchemy (async) |
| Image Processing | OpenCV 4 |
| PDF Reports | ReportLab |
| Voice Transcription | OpenAI Whisper (optional) |
| 3D Export | Blender Python API (optional, GLTF fallback) |

### Frontend
| Component | Technology |
|-----------|-----------|
| UI Framework | React 18 + Vite 5 |
| 3D Rendering | Three.js r165 (pure, no R3F) |
| Charts | Recharts 2 |
| HTTP Client | Axios |
| Markdown | react-markdown |
| Icons | Lucide React |
| Notifications | react-hot-toast |

---

## Project Structure

```
architecture-ai/
├── README.md
├── .gitignore
├── docker-compose.yml
├── Dockerfile.backend
├── Dockerfile.frontend
│
├── backend/
│   ├── main.py                        # FastAPI app — all routes, middleware, lifecycle
│   ├── requirements.txt
│   ├── .env.example                   # Environment variable template
│   ├── pytest.ini
│   │
│   ├── models/
│   │   └── schemas.py                 # Pydantic v2 request/response models
│   │
│   ├── nlp/
│   │   ├── intent_extractor.py        # spaCy + rule-based NLP extractor
│   │   ├── bert_extractor.py          # BERT NER extractor (optional)
│   │   ├── preprocessing.py           # Text normalisation, number expansion
│   │   └── validator.py               # Architectural feasibility validation
│   │
│   ├── floorplan/
│   │   ├── svg_generator.py           # Vastu-aware SVG floor plan generator
│   │   └── housegan_wrapper.py        # Entry point + room-adjacency graph builder
│   │
│   ├── threed/
│   │   ├── wall_detector.py           # OpenCV wall extraction from SVG
│   │   └── blender_exporter.py        # GLTF 3D export (Blender optional)
│   │
│   ├── utils/
│   │   ├── vastu_checker.py           # 30-rule Vastu Shastra compliance engine
│   │   ├── cost_estimator.py          # Construction cost + EMI calculator
│   │   ├── database.py                # SQLite async history management
│   │   ├── pdf_generator.py           # PDF report generation
│   │   └── logger.py                  # Centralised logging setup
│   │
│   └── tests/
│       ├── conftest.py
│       ├── test_nlp.py
│       ├── test_vastu.py
│       ├── test_cost.py
│       ├── test_floorplan.py
│       └── test_api.py
│
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── App.jsx                    # Main layout, global state, routing
│       ├── App.css                    # Dark architectural blueprint theme
│       ├── main.jsx                   # React entry point
│       │
│       ├── components/
│       │   ├── ThreeDViewer.jsx       # Pure Three.js 3D viewer with furniture
│       │   ├── FloorPlanView.jsx      # 2D SVG viewer + SVG/PNG download
│       │   ├── VastuPanel.jsx         # Vastu score ring, violations, tips
│       │   ├── CostBreakdown.jsx      # Cost chart, tier selector, line items
│       │   ├── ChatInterface.jsx      # Conversational input with markdown
│       │   ├── ConstraintDisplay.jsx  # Extracted constraints grid
│       │   ├── Sidebar.jsx            # Navigation, quick prompts, history
│       │   ├── VoiceInput.jsx         # Mic recording + Whisper transcription
│       │   ├── ExportPanel.jsx        # SVG/GLTF/report download
│       │   └── MetricsDashboard.jsx   # Research metrics + project info
│       │
│       ├── hooks/
│       │   ├── useFloorPlanAPI.js     # All API calls (Axios)
│       │   └── useVoiceRecording.js   # MediaRecorder hook
│       │
│       └── utils/
│           └── helpers.js             # INR formatter, room colours, demo data
│
└── ml_training/
    ├── data/annotations/              # NLP training/val/test JSON datasets
    └── scripts/create_nlp_dataset.py  # Dataset creation script
```

---

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js 18+
- pip

### 1. Clone the Repository

```bash
git clone https://github.com/Susanttwri/archi_plan.git
cd archi_plan/architecture-ai
```

### 2. Backend Setup

```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Download spaCy model
python -m spacy download en_core_web_sm

# Copy environment file
copy .env.example .env

# Start the backend
uvicorn main:app --reload --port 8000
```

Backend runs at **http://localhost:8000**
API docs at **http://localhost:8000/docs**

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
```

Frontend runs at **http://localhost:5173**

### 4. (Optional) Docker

```bash
# From architecture-ai/
docker-compose up --build
```

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/api/health` | Health check — backend status |
| `POST` | `/api/extract-constraints` | Extract room constraints from text |
| `POST` | `/api/generate-floorplan` | Generate SVG floor plan |
| `POST` | `/api/vastu-check` | Run Vastu compliance analysis |
| `POST` | `/api/estimate-cost` | Construction cost estimate |
| `POST` | `/api/generate-3d` | Generate GLTF 3D model |
| `POST` | `/api/refine` | Refine constraints conversationally |
| `POST` | `/api/transcribe` | Transcribe audio (Whisper) |
| `GET`  | `/api/history` | Get generation history |
| `DELETE` | `/api/history/{id}` | Delete history entry |

### Example Request

```bash
curl -X POST http://localhost:8000/api/extract-constraints \
  -H "Content-Type: application/json" \
  -d '{"text": "3BHK south facing 1200 sqft with pooja room and 2 bathrooms"}'
```

```json
{
  "bedrooms": 3,
  "bathrooms": 2,
  "total_area_sqft": 1200,
  "orientation": "south",
  "pooja_room": true,
  "balcony": false,
  "bhk_label": "3BHK",
  "style": "modern",
  "confidence_score": 0.92
}
```

---

## Screenshots

> After generating `3BHK 1200 sqft south-facing with pooja room`:

- **Chat Interface** — Dark blueprint theme, markdown AI responses
- **Extracted Constraints** — BHK, area, orientation, room tags
- **2D Floor Plan** — SVG with Vastu-zoned rooms, doors, windows, north arrow
- **3D Model** — Isometric view with wood floors and furniture per room
- **Vastu Score** — Animated ring (82/100 — Good), violations and tips
- **Cost Breakdown** — ₹32.4L total, bar chart, 4 tier comparison

---

## Running Tests

```bash
cd backend
pytest tests/ -v
```

Test coverage:
- `test_nlp.py` — NLP extraction accuracy (area, orientation, BHK)
- `test_vastu.py` — Vastu scoring and rule classification
- `test_cost.py` — Cost calculation across quality tiers
- `test_floorplan.py` — SVG generation and room adjacency graph
- `test_api.py` — FastAPI endpoint integration tests

---

## Environment Variables

Create `backend/.env` from `.env.example`:

```env
APP_NAME=ArchVastu AI
APP_VERSION=1.0.0
DATABASE_URL=sqlite+aiosqlite:///./archvastu.db
ALLOWED_ORIGINS=http://localhost:5173,http://localhost:5174
HOUSEGAN_WEIGHTS_PATH=ml_training/saved_models/housegan_finetuned.pth
WHISPER_MODEL_SIZE=base
LOG_LEVEL=INFO
```

---

## Research Context

This project addresses a real gap in the Indian residential construction market:

- **80%+ of Indian homebuyers** rely on word-of-mouth or generic templates for home design
- **Vastu Shastra** is a critical requirement for most Indian families but requires specialist knowledge
- **Language barriers** prevent effective communication between homeowners and architects
- **Cost opacity** leads to budget overruns in 60%+ of residential projects

ArchVastu AI democratises access to architectural design tools by combining AI, cultural knowledge (Vastu), and regional cost data into a single accessible interface.

---

## Author

**Susant Tiwari**
BIS685 Capstone Project · Information Science & Engineering
Atria Institute of Technology, Bengaluru · 2026

---

## License

MIT License — free to use, modify, and distribute with attribution.
