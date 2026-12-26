# CRISISIQ — Adaptive Crisis Intelligence & Resource Optimization Platform

Foundational monorepo scaffold using **React + Tailwind CSS** (frontend), **Python FastAPI** (backend), and **SQLite** (database), organized around modular domain engines.

## Architecture Overview

```mermaid
flowchart TB
    UI["frontend (React + Tailwind CSS)"] -->|REST / JSON| API["backend (FastAPI Gateway)"]
    API --> DB["database (SQLite)"]
    API --> ING["data_ingestion"]
    API --> PRI["priority_scoring"]
    API --> FCT["forecasting"]
    API --> OPT["optimization"]
    API --> LOG["logistics"]
    API --> SIM["simulation"]
    ING --> DB
    PRI --> DB
    FCT --> OPT
    OPT --> LOG
    SIM --> OPT
    SIM --> LOG
```

## Quick Start

### 1. Backend (FastAPI + SQLite)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000
```
Health check: http://localhost:8000/api/health  
API docs: http://localhost:8000/docs

### 2. Frontend (React + Vite + Tailwind CSS)
```bash
cd frontend
npm install
npm run dev
```
UI shell: http://localhost:5173
