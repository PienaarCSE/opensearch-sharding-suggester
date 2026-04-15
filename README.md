# OpenSearch Sharding Suggester

A tool that recommends optimal shard configurations for Amazon OpenSearch Service clusters. Provides primary shard counts, replica settings, rollover strategies, hardware suggestions, and instance upgrade recommendations.

## Features

- Single-index and multi-index shard recommendations
- Even shard distribution across data nodes and AZs
- Daily-ingest-aware rollover strategy (prefers time-based when achievable)
- Hardware right-sizing suggestions (node count + instance type)
- Instance generation upgrade suggestions
- OpenSearch Optimized instance awareness (OR1/OR2/OM2/OI2)
- Import from `_cat/indices` output (plain text, JSON, or concatenated JSON)
- Automatic index pattern detection with date suffix parsing
- Average daily ingestion rate calculation from historical data
- Best practices documentation with interactive diagrams
- PDF download for recommendations and best practices
- Full REST API for programmatic access

## Quick Start

### Backend (Python/FastAPI)

```bash
pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

API docs available at `http://127.0.0.1:8000/docs`

### Frontend (React/TypeScript/Vite)

```bash
cd frontend
npm install
npm run dev
```

Opens at `http://localhost:5173`

### Run Tests

```bash
python -m pytest backend/ -v
```

## Usage

### Manual Input
Enter your cluster configuration (nodes, instance type, AZs, workload) and index details to get shard recommendations.

### Import from _cat/indices
Paste or upload the output of `GET _cat/indices?v` (or `?format=json`) to automatically detect index patterns, calculate average daily ingestion rates, and populate the calculator. Supports:
- Plain text tabular format (with or without headers)
- JSON array format
- Concatenated JSON objects
- Date suffixes: `2024.03.15`, `2024-03-15`, `20240315`, month-only, numeric rollover
- Sequence numbers after dates: `-01`, `-000001`

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/instance-types` | List available OpenSearch instance types |
| POST | `/api/recommend` | Single-index sharding recommendation |
| POST | `/api/recommend-multi` | Multi-index sharding recommendation |
| POST | `/api/parse-cat-indices` | Parse _cat/indices output into index patterns |

## Project Structure

```
backend/                    # FastAPI backend
  engine.py                 # Core shard calculation logic
  hardware.py               # Hardware right-sizing suggestions
  rollover_strategy.py      # Rollover strategy evaluation
  instance_types.py         # OpenSearch instance catalog (200+ types)
  cat_indices_parser.py     # _cat/indices output parser
  models.py                 # Pydantic request/response models
  main.py                   # FastAPI app and routes
frontend/                   # React + TypeScript + Vite frontend
  src/
    components/
      InputForm.tsx          # Single-index input form
      MultiIndexCalculator.tsx  # Multi-index calculator
      CatIndicesUpload.tsx   # _cat/indices import panel
      ResultsDisplay.tsx     # Single-index results
      HardwareSuggestions.tsx # Hardware recommendation cards
      BestPractices.tsx      # Best practices documentation
    api.ts                   # API client
    types.ts                 # TypeScript types
generate_best_practices_doc.py  # Word document generator
```
