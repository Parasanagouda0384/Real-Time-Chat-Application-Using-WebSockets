# Real-Time Chat Application Using WebSockets

## Simple Internship Project - Codec Technologies

### Project Overview
A scalable real-time chat system with private & group messaging capabilities built using Python, FastAPI, and WebSockets.

### Tech Stack
- **Python** - Core programming language
- **FastAPI** - Modern web framework for building APIs
- **WebSockets** - Real-time bidirectional communication
- **SQLite** - Lightweight database for message persistence

### Core Concepts
- WebSockets for real-time communication
- Concurrency handling
- Message queues
- Database persistence

### Features
- ✅ Real-time messaging
- ✅ Multiple chat rooms
- ✅ User join/leave notifications
- ✅ Message history persistence
- ✅ Active user count
- ✅ Beautiful responsive UI

### Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the application:
```bash
python app.py
```

3. Open your browser and navigate to:
```
http://localhost:8000
```

### Usage
1. Enter your username
2. Enter a room name (or use 'general' as default)
3. Click 'Join Chat'
4. Start chatting in real-time!

### API Endpoints
- `GET /` - Main chat interface
- `WS /ws/{room}/{username}` - WebSocket connection for chat
- `GET /api/rooms` - Get list of active rooms
- `GET /api/history/{room}` - Get chat history for a room

### Project Structure
```
simple internship project/
├── app.py              # Main application file
├── requirements.txt    # Python dependencies
├── README.md           # Project documentation
└── chat.db             # SQLite database (created on first run)
```

### Engineering Value
- Network programming concepts
- Async/await patterns in Python
- Real-time system architecture
- Database integration

---
**Author:** Codec Technologies Internship Program
**Date:** February 2026
