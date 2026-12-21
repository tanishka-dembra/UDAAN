UDAAN — Winter Relief & Productive Asset Bank
Built for Winter Hacks (Bharat Builds Tour by WeMakeDevs & AWS Builder Center)

UDAAN connects donors, verified NGOs, administrators, and beneficiaries to distribute winter relief gear and productive livelihood assets—engineered with Amazon DynamoDB (TransactWriteItems) and Amazon S3 (pre-signed URLs) running locally on LocalStack to eliminate double-allocation under concurrent demand.

Core Architecture & AWS Features
Atomic Concurrency Control (Amazon DynamoDB): Uses TransactWriteItems with conditional expressions (attribute_exists(asset_id) AND #status = :available and attribute_not_exists(claim_id)) to verify availability, flip an asset from available → reserved, and write the claim record as a single all-or-nothing transaction. When two NGOs race for the same asset, the second request aborts cleanly with HTTP 409 Conflict, and the UI locks on the requested asset as Unavailable with zero silent reassignments.

Direct-to-S3 Media Uploads (Amazon S3): Generates secure pre-signed PUT/GET URLs (with file type, size, and magic-byte validation) so browsers upload equipment photos directly to S3—keeping the FastAPI backend lightweight and stateless.

Authentication & RBAC: PBKDF2-SHA256 password hashing, HS256 JWT tokens, and strict backend role enforcement (donor, ngo, admin).

Transaction-Safe Lifecycles:

Asset: available → reserved → claimed → deployed (rejected claims release reserved → available)

Claim: pending_review → approved → in_transit → delivered (or rejected)

Quick Start: LocalStack Environment (Recommended)
Run real AWS DynamoDB and Amazon S3 locally using Docker + LocalStack with zero AWS cloud bill.

1. Start LocalStack Container
PowerShell
docker compose up -d
2. Configure, Bootstrap Tables/S3 & Start Backend
PowerShell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
copy .env.localstack.example .env
.\.venv\Scripts\python.exe -m app.db.init_localstack
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
init_localstack creates all 5 DynamoDB tables (udaan_users, udaan_assets, udaan_beneficiaries, udaan_claims, udaan_impact_records), creates the udaan-winter-media-local S3 bucket with CORS for http://localhost:5173, and seeds the Winter Relief & Livelihood demo data.

Verify health check at http://localhost:8000/api/v1/health:

"localstack": true

"dynamodb": "active"

"s3_media_storage": "active"

Interactive API docs: http://localhost:8000/docs

3. Start Frontend
PowerShell
cd frontend
npm install
copy .env.example .env
npm run dev
Open http://localhost:5173 — the header displays LocalStack DynamoDB and LocalStack S3, and 1-click demo accounts (password Udaan@123) are ready for testing.

Reproducing the Side-by-Side 409 Conflict Demo
Open two browser windows side by side at http://localhost:5173.

Log in as NGO 1 in the left window and NGO 2 in the right window.

On both Claims pages, select the same available asset (e.g., ast-004).

Click Submit Claim on NGO 1 (Left) → succeeds immediately (200/201).

Click Submit Claim on NGO 2 (Right) → DynamoDB aborts the transaction via TransactionCanceledException, FastAPI returns 409 Conflict, and the dropdown stays locked on ast-004 (Unavailable) with a clear conflict banner.

Project Structure
frontend/ — React + Vite + Tailwind CSS application

backend/ — FastAPI + Boto3/Botocore (DynamoDB + S3 via LocalStack)

Running Tests & Build
PowerShell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
PowerShell
cd frontend
npm run build
Alternative Modes
Uses an in-process threading.RLock critical section (MockDataStore.lock) to simulate atomic claiming offline.

PowerShell
cd backend
copy .env.example .env
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
Configure AWS credentials (aws configure or an IAM Role) and set DATA_SOURCE="dynamodb", AWS_REGION="ap-south-1", S3_BUCKET_NAME, JWT_SECRET_KEY, and APP_ENV="production" in backend/.env.

Create the 5 tables:

PowerShell
cd backend
.\.venv\Scripts\python.exe -m app.db.init_tables
Configure S3 Bucket CORS for your frontend origin (PUT, GET, AllowedHeaders: ["*"], ExposeHeaders: ["ETag"]).

Grant least-privilege IAM permissions:

dynamodb:GetItem, PutItem, UpdateItem, ConditionCheckItem, Query, Scan, ListTables on the 5 udaan_* tables.

s3:PutObject, GetObject, HeadObject on arn:aws:s3:::<bucket-name>/assets/*.
