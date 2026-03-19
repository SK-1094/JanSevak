# Jansevak — Smart Governance & Complaint Management Platform

A production-grade SaaS platform for smart governance. Citizens file complaints → AI auto-classifies them → Officers manage via Kanban → Admins monitor in real-time.

---

## 🏗 Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14, TypeScript, Tailwind CSS, ShadCN UI, Zustand, React Query, dnd-kit |
| Backend | FastAPI, SQLAlchemy, PostgreSQL, Redis, WebSockets |
| AI | OpenAI GPT-4o-mini |
| DevOps | Docker, docker-compose |

---

## 🚀 Quick Start (Docker — Recommended)

### Prerequisites
- Docker & Docker Compose installed
- An OpenAI API key (optional, for AI features)

### 1. Clone and configure

```bash
cd jansevak
cp backend/.env.example backend/.env
# Edit backend/.env and set your OPENAI_API_KEY
```

### 2. Start all services

```bash
docker-compose up --build
```

### 3. Seed the database

```bash
docker exec -it jansevak-backend python seed.py
```

### 4. Start the frontend

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) 🎉

---

## 💻 Manual Setup (Without Docker)

### Prerequisites
- Python 3.12+
- PostgreSQL 16
- Redis 7
- Node.js 18+

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# or: source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your DB credentials

# Create PostgreSQL database
# psql -U postgres -c "CREATE USER jansevak WITH PASSWORD 'jansevak123';"
# psql -U postgres -c "CREATE DATABASE jansevak_db OWNER jansevak;"

# Start backend
uvicorn app.main:app --reload --port 8000
```

### Seed Data

```bash
cd backend
python seed.py
```

### Frontend Setup

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

---

## 👤 Demo Accounts

After running `seed.py`:

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@jansevak.gov | Admin@123 |
| Officer | officer@jansevak.gov | Officer@123 |
| Citizen | ramesh@example.com | Citizen@123 |

---

## 📡 API Documentation

Once backend is running, visit:
- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

### Key Endpoints

```
POST   /api/v1/auth/register        — Register new user
POST   /api/v1/auth/login           — Login
GET    /api/v1/auth/me              — Current user

GET    /api/v1/complaints           — List complaints (filters + pagination)
POST   /api/v1/complaints           — Create complaint
GET    /api/v1/complaints/{id}      — Get complaint
PUT    /api/v1/complaints/{id}      — Update complaint
DELETE /api/v1/complaints/{id}      — Delete complaint

GET    /api/v1/tasks/pipeline       — Kanban pipeline data
PUT    /api/v1/tasks/{id}/transition — Transition status

POST   /api/v1/ai/classify          — AI classify complaint
POST   /api/v1/ai/chat              — AI chat

GET    /api/v1/analytics/overview   — Dashboard stats
GET    /api/v1/search?q=...         — Global search

WS     /ws/notifications/{user_id}?token=... — Real-time notifications
```

---

## 🔌 WebSocket Usage

```javascript
const ws = new WebSocket(
  `ws://localhost:8000/ws/notifications/${userId}?token=${jwtToken}`
);
ws.onmessage = (e) => {
  const data = JSON.parse(e.data);
  console.log(data.event, data.message);
};
// Keep alive
setInterval(() => ws.send("ping"), 30000);
```

---

## 📁 Project Structure

```
jansevak/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app
│   │   ├── core/                # Config, security, dependencies
│   │   ├── db/                  # Database engine + init
│   │   ├── models/              # SQLAlchemy models
│   │   ├── schemas/             # Pydantic schemas
│   │   ├── routes/              # API routers
│   │   ├── services/            # Business logic
│   │   ├── ai/                  # OpenAI agent
│   │   ├── websocket/           # WS manager + router
│   │   └── middleware/          # Error handlers
│   ├── seed.py                  # Seed data script
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env
├── frontend/
│   └── src/
│       ├── app/                 # Next.js App Router pages
│       │   ├── (auth)/          # login, register
│       │   └── (app)/           # dashboard, complaints, etc.
│       ├── components/          # Reusable components
│       │   ├── layout/         # Sidebar, Navbar, AIChatPanel
│       │   ├── complaints/     # KanbanBoard, ComplaintCard
│       │   └── shared/         # DataTable, FilterBar
│       ├── store/               # Zustand stores
│       ├── lib/                 # API client
│       └── services/
├── schema.sql                   # PostgreSQL schema
├── docker-compose.yml
└── README.md
```

---

## 🧪 Features Checklist

- [x] JWT Authentication (3 roles: Admin, Officer, Citizen)
- [x] Complaint CRUD with full-text search
- [x] Kanban drag-drop (dnd-kit) with enforced transitions
- [x] AI complaint classification (OpenAI)
- [x] AI admin chat assistant
- [x] Real-time WebSocket notifications
- [x] Redis caching for complaint lists
- [x] Activity logs for audit trail
- [x] Analytics dashboard with Recharts
- [x] Dark mode toggle
- [x] Responsive layout (ClickUp-inspired)
- [x] Role-based access control
- [x] Paginated & filterable table view
- [x] Docker Compose deployment ready
- [x] PostgreSQL with pg_trgm full-text search index

---

## ☁️ Vercel Deployment (Frontend)

```bash
cd frontend
npx vercel --prod
# Set NEXT_PUBLIC_API_URL to your production backend URL
```

---

## 🐛 Troubleshooting

| Issue | Fix |
|-------|-----|
| `OPENAI_API_KEY` error | AI features disabled — the rest works fine |
| DB connection error | Check `DATABASE_URL` in `backend/.env` |
| Redis connection refused | Start Redis: `redis-server` |
| Port 8000 in use | Change port: `uvicorn app.main:app --port 8001` |
| CORS error | Add frontend URL to `ALLOWED_ORIGINS` in `.env` |
