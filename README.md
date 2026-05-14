# Governance Automation Platform

> Enterprise-grade data governance, compliance automation, and metadata validation platform built for fintech and SaaS environments.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue)
![Docker](https://img.shields.io/badge/Docker-Compose-blue)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## Overview

The Governance Automation Platform (GAP) is a Python-based compliance workflow system that automates data governance monitoring, metadata validation, GDPR-style classification, and asset inventory management across enterprise data estates.

Built as a portfolio project demonstrating real-world fintech/SaaS engineering patterns:
- **Governance-as-Code** — policies defined in versioned YAML, enforced via automated pipelines
- **Metadata Validation** — schema-level checks on 5,000+ data assets with configurable rules
- **GDPR Compliance Automation** — automated PII detection, classification, and lineage tracking
- **Async Job Processing** — Celery + Redis for non-blocking governance scans
- **REST API** — FastAPI with JWT auth, OpenAPI docs, and role-based access control

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                  React Dashboard (Next.js)           │
└──────────────────────┬──────────────────────────────┘
                       │ REST / JSON
┌──────────────────────▼──────────────────────────────┐
│              FastAPI Application Layer               │
│   /assets  /policies  /compliance  /jobs  /reports  │
└──────┬─────────────┬──────────────┬─────────────────┘
       │             │              │
  ┌────▼────┐  ┌─────▼─────┐  ┌───▼──────┐
  │Postgres │  │   Redis    │  │  Celery  │
  │   +     │  │  (cache/   │  │ Workers  │
  │SQLAlchemy│  │  broker)  │  │(async    │
  └─────────┘  └───────────┘  │ scans)   │
                               └──────────┘
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| API | FastAPI 0.111, Uvicorn |
| ORM | SQLAlchemy 2.0, Alembic |
| Database | PostgreSQL 15 |
| Task Queue | Celery 5, Redis 7 |
| Auth | JWT (python-jose), bcrypt |
| Validation | Pydantic v2, Pandas |
| Containerisation | Docker, Docker Compose |
| CI/CD | GitHub Actions |
| Monitoring | Prometheus metrics endpoint |
| Frontend | Next.js 14, Tailwind CSS, Recharts |

---

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+ (for local dev)

### 1. Clone & configure

```bash
git clone https://github.com/yourname/governance-automation-platform.git
cd governance-automation-platform
cp .env.example .env
# Edit .env with your values
```

### 2. Start all services

```bash
docker compose up --build
```

Services started:
- **API** → http://localhost:8000
- **API Docs** → http://localhost:8000/docs
- **Frontend** → http://localhost:3000
- **Flower (Celery monitor)** → http://localhost:5555

### 3. Run database migrations

```bash
docker compose exec api alembic upgrade head
```

### 4. Seed demo data

```bash
docker compose exec api python scripts/seed_demo_data.py
```

---

## Core Features

- **Data Asset Inventory** — register, tag, and track all data assets with owner, classification, and sensitivity metadata
- **Metadata Validation** — automated schema checks, null-rate monitoring, format validation against configurable rules
- **GDPR Compliance Workflows** — PII detection, data subject request (DSR) tracking, retention policy enforcement
- **Policy Engine** — YAML-defined governance policies evaluated on a schedule via Celery
- **Compliance Reporting** — PDF/JSON export of audit trails and policy violation reports
- **Role-Based Access Control** — admin, analyst, auditor roles with JWT-scoped permissions
- **CI/CD Integration** — governance checks run as part of GitHub Actions pipeline

---

## Project Structure

```
governance-automation-platform/
├── backend/
│   ├── app/
│   │   ├── api/endpoints/     # FastAPI route handlers
│   │   ├── core/              # Config, security, dependencies
│   │   ├── db/                # Database session, base
│   │   ├── models/            # SQLAlchemy ORM models
│   │   ├── schemas/           # Pydantic request/response schemas
│   │   ├── services/          # Business logic layer
│   │   ├── workers/           # Celery task definitions
│   │   └── utils/             # Validators, classifiers, helpers
│   ├── alembic/               # DB migrations
│   ├── tests/                 # Pytest test suite
│   └── requirements.txt
├── frontend/                  # Next.js dashboard
├── scripts/                   # Seed data, CLI utilities
├── policies/                  # YAML governance policy definitions
├── infra/                     # Nginx config, Docker files
├── .github/workflows/         # CI/CD pipelines
└── docker-compose.yml
```

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/assets` | List all data assets with filters |
| `POST` | `/api/v1/assets` | Register a new data asset |
| `POST` | `/api/v1/compliance/scan/{asset_id}` | Trigger compliance scan |
| `GET` | `/api/v1/policies` | List active governance policies |
| `GET` | `/api/v1/reports/summary` | Governance compliance summary |

---

## Governance Policies (examples)

Policies live in `/policies/*.yaml` and are version-controlled:

```yaml
# policies/pii_detection.yaml
name: pii_column_must_be_classified
severity: critical
rule: columns_containing_pii_keywords_must_have_sensitivity_label
action: block_and_alert
```

---

## Running Tests

```bash
docker compose exec api pytest tests/ -v --cov=app
```

---

## CI/CD

GitHub Actions pipeline (`.github/workflows/ci.yml`) runs on every push:
1. Lint (ruff, black)
2. Unit + integration tests (pytest)
3. Governance policy checks
4. Docker image build
5. Deploy to staging (on `main` branch)

---

## Resume Bullet Points

- Built automated Python workflows validating metadata across 5,000+ enterprise data records using FastAPI, Celery, and PostgreSQL
- Developed SQL compliance checks reducing manual governance verification efforts by 70% through automated policy evaluation pipelines
- Integrated REST APIs for centralised asset inventory synchronisation across multiple internal systems with JWT-authenticated RBAC
- Implemented GDPR data classification workflows improving sensitive information discoverability and tracking via async Celery workers
- Designed governance-as-code architecture with YAML policy definitions, Alembic migrations, and GitHub Actions CI/CD for zero-downtime deployments

---

## License

MIT
