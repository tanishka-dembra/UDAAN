# UDAAN — Asset-to-Income Bank (Stage 3)

UDAAN is a social-impact platform connecting donors and enterprises with unused productive assets to partner NGOs and verified beneficiaries (women entrepreneurs, youth, skilled artisans, and self-help groups) to build sustainable livelihoods.

## Stage 2 & Stage 3 Capabilities
- **Authentication & RBAC:** PBKDF2-SHA256 password hashing, HS256 JWT tokens, and strict backend role/ownership enforcement (`donor`, `ngo`, `admin`).
- **Atomic Asset Claiming & Transaction-Safe Lifecycle (Stage 3):**
  - **Asset Lifecycle:** `available` -> `reserved` -> `claimed` -> `deployed` (with `rejected` claims releasing `reserved` -> `available` and clearing `active_claim_id`).
  - **Claim Lifecycle:** `pending_review` -> `approved` -> `in_transit` -> `delivered`, or `pending_review` -> `rejected`.
  - **DynamoDB Mode (`DATA_SOURCE="dynamodb"`):** Uses `TransactWriteItems` with conditional checks (`attribute_exists(asset_id) AND #status = :available` and `attribute_not_exists(claim_id)`) so concurrent NGOs cannot claim the same asset, and claim/asset/beneficiary state transitions execute atomically. Conflicts return HTTP `409 Conflict` via the standard error envelope.
  - **Mock Mode (`DATA_SOURCE="mock"`):** Uses an in-process `threading.RLock` critical section (`MockDataStore.lock`) to serialize check-and-reserve and lifecycle transitions across threads in local development. *(Note: mock locking is an in-process simulation; production cross-process concurrency guarantees are enforced by DynamoDB transactions.)*
- **Amazon S3 Asset Media:** Secure pre-signed PUT/GET URLs, file type/size/magic-byte validation, and `image_s3_key` persistence in DynamoDB.
- **End-to-End Workflows:** Donor asset listing & photo uploads, NGO beneficiary & atomic claim lifecycle management, Admin verification & claim approvals, and monthly livelihood impact tracking.

## Project Structure
- `frontend/` — React + Vite + Tailwind CSS application
- `backend/` — Python FastAPI + DynamoDB + S3 backend

---

## LocalStack Setup (Recommended for Winter Hacks — Real DynamoDB + S3 Locally)

Run genuine AWS DynamoDB (`TransactWriteItems`) and Amazon S3 (pre-signed uploads) locally using Docker + LocalStack with zero AWS cloud bill:

### 1. Start LocalStack Container
```powershell
docker compose up -d
```

### 2. Configure & Bootstrap LocalStack Tables, S3 Bucket, and Seed Data
```powershell
cd backend
copy .env.localstack.example .env
.\.venv\Scripts\python.exe -m app.db.init_localstack
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
- `init_localstack` creates all 5 DynamoDB tables, creates the `udaan-winter-media-local` S3 bucket with CORS for `http://localhost:5173`, and seeds the Winter Relief + Livelihood demo records.
- Verify at `http://localhost:8000/api/v1/health` (`"localstack": true`, `"dynamodb": "active"`, `"s3_media_storage": "active"`).

### 3. Start Frontend
```powershell
cd frontend
copy .env.example .env
npm run dev
```
- Open `http://localhost:5173` — the header displays **LocalStack DynamoDB** and **LocalStack S3**, and 1-click demo accounts (including two active competing NGOs) are available for testing.

---

## Local Development (Mock Mode — No Docker or AWS Credentials Needed)

### 1. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
copy .env.example .env
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
- Interactive Swagger docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/api/v1/health`

### 2. Frontend Setup
```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```
- Application URL: `http://localhost:5173`
- When `DATA_SOURCE="mock"`, the login screen displays 1-click demo accounts (password `Udaan@123`) for Donor, Verified NGO, and Admin testing, alongside full user registration.

---

## AWS Production / Staging Setup (DynamoDB + S3 + IAM)

1. **Provision DynamoDB Tables**
   - Configure AWS credentials via `aws configure` (CLI profile) or an IAM Role (ECS / EC2 / Lambda). Never hardcode AWS keys.
   - Set `DATA_SOURCE="dynamodb"` and `AWS_REGION="ap-south-1"` in `backend/.env`.
   - Create the 5 tables (`udaan_users`, `udaan_assets`, `udaan_beneficiaries`, `udaan_claims`, `udaan_impact_records`):
     ```powershell
     cd backend
     .\.venv\Scripts\python.exe -m app.db.init_tables
     ```

2. **Provision Private Amazon S3 Bucket**
   - Create a private S3 bucket (Block Public Access enabled) such as `udaan-asset-media-prod`.
   - Configure Bucket CORS so your frontend origin can perform `PUT` requests directly to pre-signed URLs:
     ```json
     [
       {
         "AllowedHeaders": ["*"],
         "AllowedMethods": ["PUT", "GET"],
         "AllowedOrigins": ["http://localhost:5173"],
         "ExposeHeaders": ["ETag"],
         "MaxAgeSeconds": 3000
       }
     ]
     ```
   - Set `S3_BUCKET_NAME="udaan-asset-media-prod"` in `backend/.env`.

3. **Recommended Least-Privilege IAM Policy**
   Grant the backend IAM role:
   - `dynamodb:GetItem`, `dynamodb:PutItem`, `dynamodb:UpdateItem`, `dynamodb:ConditionCheckItem`, `dynamodb:Query`, `dynamodb:Scan`, `dynamodb:ListTables` on the 5 `udaan_*` tables and their `/index/*`.
   - `s3:PutObject`, `s3:GetObject`, `s3:HeadObject` on `arn:aws:s3:::udaan-asset-media-prod/assets/*`.

4. **Stage 3 Existing Data Reconciliation (DynamoDB)**
   If upgrading an existing DynamoDB environment created prior to Stage 3, run a dry-run audit first to check for assets with active claims that need `status="reserved"` / `active_claim_id` populated:
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m app.db.reconcile_stage3
   ```
   Review the printed plan and resolve any reported `[CONFLICT]` items manually, then apply conditional updates with:
   ```powershell
   .\.venv\Scripts\python.exe -m app.db.reconcile_stage3 --apply
   ```

5. **Production JWT Secret**
   Generate a strong secret and set `JWT_SECRET_KEY` and `APP_ENV="production"` in `backend/.env`:
   ```powershell
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

---

## Running Tests & Frontend Build
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
```powershell
cd frontend
npm run build
```
All backend tests run cleanly offline without AWS credentials using mock mode (including concurrent multi-threaded claim tests) and mocked `boto3` `TransactWriteItems` tests.
