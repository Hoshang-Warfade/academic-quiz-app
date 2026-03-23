# Academic Quiz Web Application

A full-stack quiz application for academic institutions with three distinct roles: Student, Teacher, and Admin.

## Tech Stack

### Backend
- **FastAPI** - Python web framework
- **MongoDB** - Database (Motor async driver)
- **JWT** - Authentication
- **Pydantic** - Data validation

### Frontend
- **React 18** - UI library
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

### Prerequisites
- Python 3.10+
- Node.js 18+
- MongoDB Atlas account

### Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: .\venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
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
