# LIFELINE — Mumbai Crisis Supply Planner

[![Watch Demo Video](../preview.png)](https://raw.githubusercontent.com/kavyavala007-pixel/Astra/main/LIFELINE_Demo.mp4)

> **▶ [Play / Download the 2-Minute Live Demo (`4.3 MB`)](https://raw.githubusercontent.com/kavyavala007-pixel/Astra/main/LIFELINE_Demo.mp4)**

Smart crisis resource allocator for **Mumbai monsoon floods** (BKC Relief Hub → Borivali, Thane, Andheri, Ghatkopar, Dadar, Colaba). Optimizes limited **medical, water, and power** across 3 trucks while automatically rerouting around moving flood zones.

---

## How to Run

### Quickest (macOS / Linux)
```bash
git clone https://github.com/kavyavala007-pixel/Astra.git
cd Astra/lifeline
./run.sh
```

### Manual (Windows / macOS / Linux)
```bash
cd Astra/lifeline
pip install -r requirements.txt
uvicorn main:app
```

Open **http://127.0.0.1:8000**

---

## Folder Layout

```text
lifeline/
├── static/
│   ├── index.html          # 4-tab web interface
│   ├── style.css           # Glossy dark emerald theme & animations
│   └── app.js              # Interactive Mumbai SVG map, chart & report
├── engine.py               # Dijkstra routing, rationing & simulation engine
├── main.py                 # FastAPI backend server
├── test_lifeline.py        # 7 automated pytest checks
├── requirements.txt        # Python packages
└── run.sh                  # One-command launcher
```

---

## Key Features

- **Live Rerouting (Dijkstra):** Avoids flooded or manually closed Mumbai highways automatically.
- **Why / Why Not:** Click any area to see why it got supplies, what was denied, and who would lose out.
- **Find Weakest Road:** Finds which single road closure hurts most and suggests what to stock early.
- **Compare & Try:** 24-hour chart against equal splitting + sliders to test your own plan.
- **Save Report:** Exports a clean, printable HTML summary (zero raw code).

## Run Tests

```bash
pytest test_lifeline.py -v
```
*(7/7 passing — checks capacity limits, blocked roads, rerouting, unreachable areas, and no empty trucks.)*
