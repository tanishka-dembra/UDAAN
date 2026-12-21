Markdown
<div align="center">

# UDAAN

### Winter Relief & Productive Asset Bank

**Atomic Concurrency Control** • **Direct-to-S3 Media Uploads** • **End-to-End Accountability**

Built for **Winter Hacks** — Bharat Builds Tour by WeMakeDevs & AWS Builder Center

![Amazon DynamoDB](https://img.shields.io/badge/AWS-DynamoDB-4053D6?style=for-the-badge&logo=amazondynamodb&logoColor=white)
![Amazon S3](https://img.shields.io/badge/AWS-Amazon%20S3-569A31?style=for-the-badge&logo=amazons3&logoColor=white)
![LocalStack](https://img.shields.io/badge/LocalStack-Enabled-00C7B7?style=for-the-badge&logo=docker&logoColor=white)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React + Vite](https://img.shields.io/badge/Frontend-React%20%2B%20Vite-61DAFB?style=for-the-badge&logo=react&logoColor=black)
![Tailwind CSS](https://img.shields.io/badge/Styling-Tailwind%20CSS-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)

</div>

---

## Overview

**UDAAN** is a social-impact platform connecting **donors**, **verified NGOs**, **administrators**, and **beneficiaries** to distribute winter relief gear and productive livelihood assets (sewing machines, heating units, artisan tools).

During high-demand relief drives, standard check-then-update databases allow competing NGOs to double-claim the exact same asset. **UDAAN** resolves this directly at the database layer using **Amazon DynamoDB `TransactWriteItems`** and handles equipment photos directly via **Amazon S3 pre-signed URLs**—runnable locally through **LocalStack** with zero cloud bill.

---

## Architecture & Core Features

| Capability | Implementation | Stack |
| :--- | :--- | :--- |
| **Atomic Concurrency Control** | Verifies the asset is `available`, flips status to `reserved`, and writes the claim record in one all-or-nothing transaction. Racing NGOs deterministically receive HTTP `409 Conflict`. | Amazon DynamoDB (`TransactWriteItems`), Botocore |
| **Zero Silent Reassignment** | When a claim fails with `409 Conflict`, the frontend keeps the dropdown locked on the requested asset as `Unavailable` alongside an explicit error banner. | React, FastAPI |
| **Direct-to-S3 Media Uploads** | Generates pre-signed PUT/GET URLs with file type, size, and magic-byte validation so browsers upload photos directly to S3 without proxying binaries through FastAPI. | Amazon S3, Boto3 |
| **Role-Based Access Control** | PBKDF2-SHA256 password hashing, HS256 JWT tokens, and strict backend role/ownership enforcement for `donor`, `ngo`, and `admin`. | FastAPI, JWT |
| **Transaction-Safe Lifecycles** | **Asset:** `available` → `reserved` → `claimed` → `deployed`<br>**Claim:** `pending_review` → `approved` → `in_transit` → `delivered` (or `rejected`) | Amazon DynamoDB |

---

## Quick Start: LocalStack Environment (Recommended)

Run real **Amazon DynamoDB** and **Amazon S3** locally using Docker and LocalStack with zero AWS costs.

### 1. Start LocalStack

```powershell
docker compose up -d
2. Bootstrap Tables, S3 Bucket & Start Backend
PowerShell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
copy .env.localstack.example .env
.\.venv\Scripts\python.exe -m app.db.init_localstack
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
Automatic Setup via init_localstack:

Creates all 5 DynamoDB tables: udaan_users, udaan_assets, udaan_beneficiaries, udaan_claims, udaan_impact_records

Creates the udaan-winter-media-local S3 bucket with CORS enabled for http://localhost:5173

Seeds Winter Relief & Livelihood demo accounts and assets

Health endpoint: http://localhost:8000/api/v1/health ("localstack": true, "dynamodb": "active", "s3_media_storage": "active")

Interactive API docs: http://localhost:8000/docs

3. Start Frontend
PowerShell
cd frontend
npm install
copy .env.example .env
npm run dev
Open http://localhost:5173. The header displays LocalStack DynamoDB and LocalStack S3, with one-click demo accounts available (password: Udaan@123).

Reproducing the Live 409 Conflict Demo
Open two browser windows side by side at http://localhost:5173.

Sign in as NGO 1 in the left window and NGO 2 in the right window.

On both Claims pages, select the same available asset (e.g., ast-004).

Submit the claim from NGO 1 — succeeds immediately (200/201).

Submit the claim from NGO 2 — DynamoDB aborts the transaction via TransactionCanceledException, FastAPI returns 409 Conflict, and the selector remains locked on ast-004 (Unavailable) with a clear conflict message.

Project Structure
UDAAN/
├── backend/              # FastAPI + Boto3/Botocore (DynamoDB & S3 via LocalStack)
│   ├── app/db/           # init_localstack.py, init_tables.py, reconcile_stage3.py
│   └── app/repositories/ # Atomic TransactWriteItems & conditional expressions
├── frontend/             # React + Vite + Tailwind CSS
│   └── src/pages/        # ClaimsPage.jsx (409 UI locking), Asset Bank, Ledger
└── docker-compose.yml    # LocalStack container configuration

Testing & Production Build
PowerShell
# Backend unit & concurrency tests (mocked boto3 TransactWriteItems)
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend production build
cd frontend
npm run build
Alternative Environments
Uses an in-process threading.RLock critical section (MockDataStore.lock) to simulate atomic claiming offline.

PowerShell
cd backend
copy .env.example .env
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
Configure AWS credentials (aws configure or an IAM Role) and set DATA_SOURCE="dynamodb", AWS_REGION="ap-south-1", S3_BUCKET_NAME, JWT_SECRET_KEY, and APP_ENV="production" in backend/.env.

Provision the 5 DynamoDB tables:

PowerShell
cd backend
.\.venv\Scripts\python.exe -m app.db.init_tables
Configure S3 Bucket CORS for your frontend origin (PUT, GET, AllowedHeaders: ["*"], ExposeHeaders: ["ETag"]).

Attach least-privilege IAM permissions:

dynamodb:GetItem, PutItem, UpdateItem, ConditionCheckItem, Query, Scan, ListTables on the 5 udaan_* tables and indexes.

s3:PutObject, GetObject, HeadObject on arn:aws:s3:::<bucket-name>/assets/*.
