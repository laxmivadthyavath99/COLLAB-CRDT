# CollabCRDT 🚀

**Real-time Collaborative Python Code Editor using CRDTs (Conflict-free Replicated Data Types)**

A full-stack web application for collaborative code editing with real-time synchronization, built with FastAPI, React, and Yjs.

---

## 🌟 Features

### ✅ Working
- **Real-time WebSocket connections** between multiple clients
- **Multi-user awareness** - see who's editing and their cursor positions (avatars with usernames)
- **Monaco Editor** integration with Python syntax highlighting
- **Room-based collaboration** - join/create rooms by name
- **User presence** - online user count and avatars
- **CORS enabled** for cross-origin requests
- **Docker containerization** for easy deployment
- **Responsive UI** with dark theme

### ⚠️ In Progress
- **CRDT sync** - Yjs protocol implementation needs refinement for real-time code synchronization
- **Conflict detection** - AST-aware conflict resolution (Phase 3 code exists, needs integration)
- **Persistence** - Document storage and history

### 🔜 Future
- Database integration (PostgreSQL/SQLite)
- User authentication
- Room history and rollback
- Export/import functionality
- Syntax-aware formatting

---

## 🏗️ Tech Stack

**Frontend**
- React 18 + TypeScript
- Vite (build tool)
- Monaco Editor
- Yjs (CRDT library)
- y-websocket (WebSocket provider)
- Lucide React (icons)

**Backend**
- FastAPI (Python)
- Uvicorn (ASGI server)
- WebSockets (async communication)
- Pydantic (validation)

**Infrastructure**
- Docker & Docker Compose
- Nginx (proxy)
- Render.yaml (deployment)

---

## 🚀 Quick Start

### Local Development

**Terminal 1 - Backend:**
```bash
cd backend
pip install -r requirements.txt
python run.py
```

Backend runs on: `http://localhost:8000`

**Terminal 2 - Frontend:**
```bash
cd frontend
npm install
npm run dev
```

Frontend runs on: `http://localhost:5173`

### With Docker

```bash
docker-compose up --build
```

Then open: `http://localhost`

---

## 📂 Project Structure

```
collab-crdt/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app
│   │   ├── core/
│   │   │   └── config.py        # Settings
│   │   ├── routers/
│   │   │   ├── websocket.py     # WebSocket endpoint
│   │   │   ├── rooms.py         # Room management
│   │   │   └── analysis.py      # Code analysis
│   │   ├── services/
│   │   │   ├── connection_manager.py  # Client management
│   │   │   └── document_store.py      # Document handling
│   │   ├── models/
│   │   │   └── room.py          # Data models
│   │   └── crdt_engine/         # CRDT logic
│   ├── tests/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── run.py
│
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/
│   │   │   ├── JoinScreen.tsx
│   │   │   ├── CollabEditor.tsx
│   │   │   └── StatusBar.tsx
│   │   ├── hooks/
│   │   │   └── useCollabEditor.ts  # WebSocket logic
│   │   └── types/
│   │       └── index.ts
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   └── vite.config.ts
│
├── docs/
│   └── paper/
│       └── PAPER.md             # Research paper
│
├── docker-compose.yml
├── docker-compose.prod.yml
└── render.yaml
```

---

## 🔌 How It Works

### 1. User Joins Room
1. Enter room name and username
2. Frontend connects WebSocket to `ws://localhost:8000/ws/{roomId}`
3. Backend accepts connection and registers client

### 2. Real-time Editing
1. User types in Monaco editor
2. Yjs detects changes and sends updates via WebSocket
3. Backend receives update and broadcasts to other clients
4. Other clients receive update and apply to their Yjs document
5. Monaco editor updates in real-time

### 3. Multi-user Awareness
1. Each client sends presence info (cursor position, selection)
2. Backend propagates awareness updates
3. Frontend displays user avatars and colors

---

## 🔧 Configuration

### Backend (.env)
```ini
DEBUG=true
APP_VERSION=1.0.0
HOST=0.0.0.0
PORT=8000
ALLOWED_ORIGINS=*
MAX_ROOMS=100
MAX_CLIENTS_PER_ROOM=20
DOCUMENT_TTL_SECONDS=3600
```

### Frontend (.env)
```ini
VITE_WS_URL=ws://127.0.0.1:8000/ws/
VITE_API_URL=http://127.0.0.1:8000
```

---

## 📊 API Endpoints

### WebSocket
- `GET /ws/{room_id}?username=X&color=Y` - WebSocket connection

### REST (for future use)
- `GET /api/health` - Server status
- `GET /api/rooms` - List rooms
- `POST /api/rooms` - Create room
- `GET /api/rooms/{id}` - Room details
- `DELETE /api/rooms/{id}` - Delete room
- `POST /api/analysis/` - Analyze code (Phase 3)

---

## 🧪 Testing

```bash
# Backend tests
cd backend
python -m pytest tests/ -v

# Frontend tests
cd frontend
npm test
```

---

## 🐳 Docker Commands

```bash
# Build images
docker-compose build

# Run development
docker-compose up

# Run production
docker-compose -f docker-compose.prod.yml up

# View logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Stop containers
docker-compose down
```

---

## 📚 Documentation

- [ARCHITECTURE.md](./ARCHITECTURE.md) - Detailed system design
- [STATUS.md](./STATUS.md) - What's working vs. what needs work
- [DEPLOYMENT.md](./DEPLOYMENT.md) - Production deployment guide
- [docs/paper/PAPER.md](./docs/paper/PAPER.md) - Research paper (Phase 5)

---

## 🚢 Deployment

### Render (Recommended - 5 min setup)
```bash
git push origin main
# Go to https://dashboard.render.com
# Click "New" → "Web Service"
# Connect GitHub repo
# Render auto-detects render.yaml and deploys
```

### Docker
```bash
docker build -t collab-crdt-backend ./backend
docker build -t collab-crdt-frontend ./frontend
docker run -p 8000:8000 collab-crdt-backend
docker run -p 80:80 collab-crdt-frontend
```

### AWS / Kubernetes
See [DEPLOYMENT.md](./DEPLOYMENT.md)

---

## 🤝 Contributing

1. Create a feature branch
2. Make changes
3. Test locally
4. Push and create PR

---

## 📝 Research

This project implements **syntax-aware conflict resolution in CRDTs for collaborative code editing**. See [PAPER.md](./docs/paper/PAPER.md) for research details.

**Target venues:** UIST, CSCW, ICSE, OOPSLA

---

## 🐛 Known Issues

1. **CRDT Sync** - Yjs protocol needs implementation in connection_manager
2. **Indent Conflicts** - Edge cases in AST detection (0% precision on some scenarios)
3. **Large Documents** - Performance degrades with 10k+ lines

See [STATUS.md](./STATUS.md) for details.

---

## 📄 License

MIT

---

## 👤 Author

**Laxmi Vadthyavath**
- GitHub: [@laxmivadthyavath99](https://github.com/laxmivadthyavath99)
- Email: laxmi.aitech@gmail.com
- CGPA: 8.64 (CBIT Hyderabad)

---

## 🙏 Acknowledgments

- Yjs for CRDT implementation
- Monaco Editor for code editing
- FastAPI for web framework
- React community

---

**Built with ❤️ for collaborative coding**
