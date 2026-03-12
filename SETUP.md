# Quick Setup Guide

## Step 1: Backend Setup

1. Open terminal in `backend` folder
2. Create virtual environment:
   ```
   python -m venv venv
   venv\Scripts\activate
   ```
3. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
4. Create `.env` file with:
   ```
   GROQ_API_KEY=your_key_here
   ```
5. Start server:
   ```
   uvicorn main:app --reload --port 8000
   ```

## Step 2: Frontend Setup

1. Open new terminal in `frontend` folder
2. Install dependencies:
   ```
   npm install
   ```
3. Start development server:
   ```
   npm start
   ```

## Step 3: Set ICP

Visit `http://localhost:8000/form` or use API:
```bash
curl -X POST http://localhost:8000/icp \
  -H "Content-Type: application/json" \
  -d '{
    "company_size": "enterprise",
    "industry": "saas",
    "region": "north_america",
    "budget_range": "high",
    "use_case": "automation"
  }'
```

## Step 4: Add Test Data

```bash
curl -X POST http://localhost:8000/webhook/simulate \
  -H "Content-Type: application/json" \
  -d '{"type":"lead","company_size":"enterprise","industry":"saas","region":"north_america","budget_range":"high","score":85}'
```

## Step 5: View Dashboard

Open `http://localhost:3000` and see real-time analytics!

## Quick Start (Windows)

Double-click `start.bat` to launch both servers automatically.
