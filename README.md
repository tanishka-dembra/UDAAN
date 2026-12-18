# UDAAN — Asset-to-Income Bank (Stage 2)

UDAAN is a social-impact platform connecting donors and enterprises with unused productive assets to partner NGOs and verified beneficiaries (women entrepreneurs, youth, skilled artisans, and self-help groups) to build sustainable livelihoods.

## Stage 2 Capabilities
- **Authentication & RBAC:** PBKDF2-SHA256 password hashing, HS256 JWT tokens, and strict backend role/ownership enforcement (`donor`, `ngo`, `admin`).
- **Amazon DynamoDB Integration:** Full `boto3` repository support (`DATA_SOURCE="dynamodb"`) with Global Secondary Indexes (GSIs) and local `DATA_SOURCE="mock"` fallback for offline development.
- **Amazon S3 Asset Media:** Secure pre-signed PUT/GET URLs, file type/size/magic-byte validation, and `image_s3_key` persistence in DynamoDB.
- **End-to-End Workflows:** Donor asset listing & photo uploads, NGO beneficiary & claim lifecycle management, Admin verification & claim approvals, and monthly livelihood impact tracking.

## Project Structure
- `frontend/` — React + Vite + Tailwind CSS application
- `backend/` — Python FastAPI + DynamoDB + S3 backend

---

## Local Development (Mock Mode — No AWS Credentials Needed)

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
   - `dynamodb:GetItem`, `dynamodb:PutItem`, `dynamodb:UpdateItem`, `dynamodb:Query`, `dynamodb:Scan`, `dynamodb:ListTables` on the 5 `udaan_*` tables and their `/index/*`.
   - `s3:PutObject`, `s3:GetObject`, `s3:HeadObject` on `arn:aws:s3:::udaan-asset-media-prod/assets/*`.

4. **Production JWT Secret**
   Generate a strong secret and set `JWT_SECRET_KEY` and `APP_ENV="production"` in `backend/.env`:
   ```powershell
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

---

## Running Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
All backend tests run cleanly offline without AWS credentials using mock mode and mocked `boto3` clients.
