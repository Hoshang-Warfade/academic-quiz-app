# Academic Quiz Web Application

A full-stack quiz application for academic institutions with three distinct roles: Student, Teacher, and Admin.

## Tech Stack

### Backend
- **FastAPI** - Python web framework
- **MongoDB** - Database (Motor async driver)
- **JWT** - Authentication
- **Pydantic** - Data validation

### Frontend
- **React 19** - UI library
- **Vite** - Build tool
- **Tailwind CSS** - Styling
- **Redux Toolkit** - State management
- **RTK Query** - API data fetching

## Features

### Student
- Take quizzes with timer
- Auto-save answers
- View results and analytics
- Leaderboard
- Earn badges

### Teacher
- Create and manage quizzes
- Add questions (MCQ, True/False, Fill in Blank)
- Bulk upload via CSV
- Publish quizzes

### Admin
- Dashboard with statistics
- User management
- Quiz scheduling
- Dispute resolution

## Project Structure

```
academic-quiz-app/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI app
│   │   ├── config.py         # Settings
│   │   ├── database.py       # MongoDB connection
│   │   ├── models/           # Pydantic schemas
│   │   ├── routes/           # API endpoints
│   │   ├── services/         # Business logic
│   │   └── middleware/       # Auth middleware
│   ├── requirements.txt
│   └── .env.example
│
└── frontend/
    ├── src/
    │   ├── api/              # RTK Query slices
    │   ├── store/            # Redux store
    │   ├── pages/            # Route components
    │   ├── components/       # Reusable UI
    │   └── hooks/            # Custom hooks
    ├── package.json
    └── .env.example
```

## Getting Started

### Quick Start (Docker Compose)

If you want the easiest clone-and-run setup, use Docker Compose:

```bash
docker compose up --build
```

This starts:
- MongoDB on `localhost:27017`
- Backend API on `localhost:8000`
- Frontend app on `localhost:5173`

Stop everything with:

```bash
docker compose down
```

To also remove MongoDB persisted data:

```bash
docker compose down -v
```

### Prerequisites
- Docker (for one-command setup)
- Python 3.10+
- Node.js 18+
- MongoDB (local or Atlas)

### Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: .\venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# For local MongoDB, use: mongodb://127.0.0.1:27017/quizdb
# Edit .env with your MongoDB URL and secrets
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup

```bash
cd frontend
npm install
cp .env.example .env.local
# Edit .env.local with your API URL
npm run dev
```

### Configure Frontend For Remote Backend

Create `frontend/.env.local` and set the backend URL:

```bash
VITE_API_BASE_URL=https://your-render-service.onrender.com
```

Restart frontend after changing this value.

### Deploy Backend To Render

This repository includes `render.yaml` for backend deployment.

1. Push repository to GitHub.
2. In Render dashboard, choose `New +` -> `Blueprint`.
3. Connect your repository and deploy using `render.yaml`.
4. Backend Python version is pinned using `backend/runtime.txt`.
    If Render still detects Python 3.14 in logs, add `PYTHON_VERSION=3.11.11` in service environment variables and redeploy.
5. Set environment variables in Render:
6. `MONGODB_URL` (Atlas connection string)
7. `SECRET_KEY` (long random string)
8. `FRONTEND_URL` (your frontend origin, for CORS)
9. `CORS_ORIGINS` (comma-separated list of allowed frontend origins, no spaces)
10. Keep defaults for `ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, and `DEBUG` unless needed.
11. After deploy, copy backend URL (for example `https://academic-quiz-backend.onrender.com`).
12. Update `frontend/.env.local` with this URL and redeploy/restart frontend.

If deploy logs show MongoDB TLS handshake errors:

1. Confirm Atlas `Network Access` allows Render egress (`0.0.0.0/0` for development).
2. Confirm Atlas user/password in `MONGODB_URL` are correct.
3. Verify URL uses `mongodb+srv://` format.
4. Redeploy after updating env vars.

## API Documentation

Once the backend is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Branch Strategy

- `main` - Production-ready code
- `develop` - Integration branch
- `feature/*` - Feature branches

## Development Workflow

1. Create feature branch from `develop`
2. Implement feature
3. Create PR to `develop`
4. After review, merge to `develop`
5. Periodically merge `develop` to `main`

## License

MIT License
