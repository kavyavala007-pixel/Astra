# Astra — LIFELINE (Mumbai Crisis Supply Planner)

[![Watch Live Demo](preview.png)](https://raw.githubusercontent.com/kavyavala007-pixel/Astra/main/LIFELINE_Demo.mp4)

> **▶ [Play / Download the 2-Minute Live Demo Video (`4.3 MB`)](https://raw.githubusercontent.com/kavyavala007-pixel/Astra/main/LIFELINE_Demo.mp4)**

**LIFELINE** optimizes **medical, water, and power** deliveries across 6 Mumbai areas (**Borivali, Thane, Andheri, Ghatkopar, Dadar, Colaba**) from **BKC Relief Hub** using 3 capacity-limited vehicles and live rerouting around moving flood zones.

---

## Run in 1 Command

```bash
cd lifeline
./run.sh
```

Or manually:
```bash
cd lifeline
pip install -r requirements.txt
uvicorn main:app
```

Open **http://127.0.0.1:8000**

---

## Main Folder

Everything for the live hackathon project is cleanly inside **[`lifeline/`](lifeline/)**:

- `LIFELINE_Demo.mp4` — Narrated live screen recording (right here in the root folder)
- `lifeline/engine.py` — Routing, rationing & simulation engine
- `lifeline/main.py` — FastAPI server
- `lifeline/static/` — Interactive 4-tab web UI (`index.html`, `style.css`, `app.js`)
- `lifeline/test_lifeline.py` — Automated tests (`pytest test_lifeline.py -v`, **7/7 passing**)
