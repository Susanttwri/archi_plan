# ArchVastu AI — Text & Voice to 3D Architecture Generator

> **BIS685 Capstone Project · ISE Department · Atria Institute of Technology**

An AI-powered full-stack web application that converts natural language descriptions (text or voice) into complete architectural floor plans with **2D SVG**, **interactive 3D models**, **Vastu Shastra compliance analysis**, and **construction cost estimates** — all in real time.

---

## Demo

Type or speak: *"3BHK south-facing house, 1200 sqft, 2 bathrooms, pooja room, balcony"*

The system instantly generates:
- ✅ Structured room constraints (NLP extraction)
- ✅ 2D architectural SVG floor plan
- ✅ Interactive 3D model with furniture (wood floors, beds, sofa, kitchen counter, etc.)
- ✅ Vastu Shastra score (0–100) with violations & recommendations
- ✅ Construction cost estimate (Bengaluru rates) with EMI breakdown

---

## Features

| Feature | Description |
|---|---|
| 🗣️ **NLP Extraction** | spaCy + rule-based parser; extracts BHK, area, orientation, rooms from free text |
| 🎙️ **Voice Input** | Browser MediaRecorder → Whisper STT (optional) |
| 🏠 **Floor Plan Generation** | Pure Python SVG generator with Vastu-aware room placement |
| 🧱 **3D Visualization** | Pure Three.js — extruded rooms, per-room furniture, textured floors, isometric view |
| 🪬 **Vastu Shastra Engine** | 30-rule compliance checker with score, grade, violations, recommendations |
| 💰 **Cost Estimator** | Bengaluru construction rates, 4 quality tiers, EMI calculator |
| 📜 **History** | SQLite-backed session history with Vastu scores and costs |
| 📄 **Export** | Download SVG, PNG floor plan, GLTF 3D model, text report |

---

## Tech Stack

### Backend
- **FastAPI** (Python 3.10+) — REST API
- **spaCy** — NLP constraint extraction
- **SQLite + SQLAlchemy** — history storage
- **OpenCV** — wall detection from SVG
- **Pydantic v2** — schema validation

### Frontend
- **React 18** + **Vite 5** — UI framework
- **Three.js** — 3D rendering (pure, no R3F)
- **Recharts** — cost breakdown charts
- **Axios** — API client
- **Lucide React** — icons

---

## Project Structure

```
architecture-ai/
├── backend/
│   ├── main.py                    # FastAPI app + all routes
│   ├── models/schemas.py          # Pydantic request/response models
│   ├── nlp/
│   │   ├── intent_extractor.py    # spaCy NLP extractor
│   │   ├── bert_extractor.py      # BERT NER (optional, falls back to spaCy)
│   │   ├── preprocessing.py       # Text normalisation
│   │   └── validator.py           # Constraint validation
│   ├── floorplan/
│   │   ├── svg_generator.py       # Vastu-aware SVG floor plan generator
│   │   └── housegan_wrapper.py    # Floor plan entry point + graph builder
│   ├── threed/
│   │   ├── wall_detector.py       # OpenCV wall extraction
│   │   └── blender_exporter.py    # GLTF export (Blender optional)
│   ├── utils/
│   │   ├── vastu_checker.py       # 30-rule Vastu engine
│   │   ├── cost_estimator.py      # Construction cost + EMI
│   │   ├── database.py            # SQLite history
│   │   ├── pdf_generator.py       # PDF report
│   │   └── logger.py              # Logging setup
│   ├── requirements.txt
│   └── tests/                     # pytest test suite
└── frontend/
    ├── src/
    │   ├── App.jsx                 # Main layout + state
    │   ├── components/
    │   │   ├── ThreeDViewer.jsx    # Pure Three.js 3D viewer
    │   │   ├── FloorPlanView.jsx   # 2D SVG viewer + download
    │   │   ├── VastuPanel.jsx      # Vastu score ring + details
    │   │   ├── CostBreakdown.jsx   # Cost chart + tier selector
    │   │   ├── ChatInterface.jsx   # Conversational input UI
    │   │   ├── Sidebar.jsx         # Navigation + quick prompts
    │   │   └── ...
    │   ├── hooks/
    │   │   ├── useFloorPlanAPI.js  # API calls
    │   │   └── useVoiceRecording.js
    │   └── utils/helpers.js
    ├── package.json
    └── vite.config.js
```

---

## Getting Started

### Prerequisites
- Python 3.10+
- Node.js 18+

### Backend Setup

```bash
cd backend
pip install -r requirements.txt
python -m spacy download en_core_web_sm
uvicorn main:app --reload --port 8000
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/extract-constraints` | NLP extraction from text |
| `POST` | `/api/generate-floorplan` | Generate SVG floor plan |
| `POST` | `/api/vastu-check` | Vastu compliance analysis |
| `POST` | `/api/estimate-cost` | Construction cost estimate |
| `POST` | `/api/generate-3d` | 3D GLTF export |
| `POST` | `/api/refine` | Refine existing constraints |
| `GET`  | `/api/history` | Get generation history |
| `GET`  | `/api/health` | Health check |

---

## Research Context

This project demonstrates the viability of **AI-assisted architectural design** for the Indian residential market, incorporating:
- Vernacular design principles (Vastu Shastra)
- Regional cost parameters (Bengaluru construction rates)
- Multilingual input support (English + Hinglish)
- Accessibility via voice input

---

## Author

**Susant Tiwari** · BIS685 Capstone · ISE · Atria Institute of Technology · 2026

---

## License

MIT License — see [LICENSE](LICENSE) for details.
