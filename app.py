"""
Real-Time Chat Application Using WebSockets
Simple Internship Project - Codec Technologies

Tech Stack: Python, FastAPI, WebSockets, SQLite
Core Concepts: WebSockets, concurrency, message queues
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from typing import List, Dict
import json
import sqlite3
from datetime import datetime
import uvicorn

app = FastAPI(title="Real-Time Chat Application")

# Database setup
def init_db():
    conn = sqlite3.connect('chat.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            message TEXT NOT NULL,
            room TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# Connection Manager for WebSocket connections
class ConnectionManager:
    def __init__(self):
        # Dictionary to store active connections per room
        self.active_connections: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, room: str):
        await websocket.accept()
        if room not in self.active_connections:
            self.active_connections[room] = []
        self.active_connections[room].append(websocket)
    
    def disconnect(self, websocket: WebSocket, room: str):
        if room in self.active_connections:
            self.active_connections[room].remove(websocket)
            if not self.active_connections[room]:
                del self.active_connections[room]
    
    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)
    
    async def broadcast(self, message: str, room: str):
        if room in self.active_connections:
            for connection in self.active_connections[room]:
                await connection.send_text(message)
    
    def get_active_users(self, room: str) -> int:
        return len(self.active_connections.get(room, []))

manager = ConnectionManager()

# Save message to database
def save_message(username: str, message: str, room: str):
    conn = sqlite3.connect('chat.db')
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO messages (username, message, room) VALUES (?, ?, ?)',
        (username, message, room)
    )
    conn.commit()
    conn.close()

# Get chat history
def get_chat_history(room: str, limit: int = 50) -> List[Dict]:
    conn = sqlite3.connect('chat.db')
    cursor = conn.cursor()
    cursor.execute(
        'SELECT username, message, timestamp FROM messages WHERE room = ? ORDER BY timestamp DESC LIMIT ?',
        (room, limit)
    )
    messages = cursor.fetchall()
    conn.close()
    return [{'username': m[0], 'message': m[1], 'timestamp': m[2]} for m in reversed(messages)]

# HTML template for the chat interface
html = """
<!DOCTYPE html>
<html>
<head>
    <title>Real-Time Chat Application</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
        }
        .container {
            width: 100%;
            max-width: 800px;
            margin: 20px;
        }
        .chat-header {
            background: rgba(255,255,255,0.95);
            padding: 20px;
            border-radius: 15px 15px 0 0;
            text-align: center;
        }
        .chat-header h1 {
            color: #667eea;
            margin-bottom: 10px;
        }
        .chat-header p {
            color: #666;
        }
        #login-form {
            background: rgba(255,255,255,0.95);
            padding: 30px;
            border-radius: 15px;
            text-align: center;
        }
        #login-form input {
            padding: 12px 20px;
            margin: 10px;
            border: 2px solid #667eea;
            border-radius: 25px;
            font-size: 16px;
            width: 200px;
        }
        #login-form button {
            padding: 12px 30px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 25px;
            font-size: 16px;
            cursor: pointer;
            transition: transform 0.2s;
        }
        #login-form button:hover {
            transform: scale(1.05);
        }
        #chat-container {
            display: none;
        }
        #messages {
            background: rgba(255,255,255,0.95);
            height: 400px;
            overflow-y: auto;
            padding: 20px;
        }
        .message {
            margin: 10px 0;
            padding: 10px 15px;
            border-radius: 15px;
            max-width: 70%;
        }
        .message.own {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            margin-left: auto;
        }
        .message.other {
            background: #f0f0f0;
            color: #333;
        }
        .message .username {
            font-weight: bold;
            font-size: 12px;
            margin-bottom: 5px;
        }
        .message .timestamp {
            font-size: 10px;
            opacity: 0.7;
            margin-top: 5px;
        }
        .system-message {
            text-align: center;
            color: #666;
            font-style: italic;
            margin: 10px 0;
        }
        #message-form {
            background: rgba(255,255,255,0.95);
            padding: 20px;
            border-radius: 0 0 15px 15px;
            display: flex;
            gap: 10px;
        }
        #message-input {
            flex: 1;
            padding: 12px 20px;
            border: 2px solid #667eea;
            border-radius: 25px;
            font-size: 16px;
        }
        #message-form button {
            padding: 12px 25px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 25px;
            font-size: 16px;
            cursor: pointer;
        }
        .active-users {
            text-align: right;
            padding: 10px;
            color: #667eea;
            font-weight: bold;
        }
    </style>
</head>
<body>
    <div class="container">
        <div id="login-form">
            <h1>🗨️ Real-Time Chat</h1>
            <p>Enter your details to join the chat</p>
            <br>
            <input type="text" id="username" placeholder="Your Name" required>
            <input type="text" id="room" placeholder="Room Name" value="general" required>
            <br><br>
            <button onclick="joinChat()">Join Chat</button>
        </div>
        
        <div id="chat-container">
            <div class="chat-header">
                <h1>🗨️ Real-Time Chat</h1>
                <p>Room: <span id="room-name"></span></p>
                <div class="active-users">Active Users: <span id="user-count">0</span></div>
            </div>
            <div id="messages"></div>
            <form id="message-form" onsubmit="sendMessage(event)">
                <input type="text" id="message-input" placeholder="Type your message..." autocomplete="off">
                <button type="submit">Send</button>
            </form>
        </div>
    </div>
    
    <script>
        let ws;
        let username;
        let room;
        
        function joinChat() {
            username = document.getElementById('username').value.trim();
            room = document.getElementById('room').value.trim();
            
            if (!username || !room) {
                alert('Please enter both username and room name');
                return;
            }
            
            document.getElementById('login-form').style.display = 'none';
            document.getElementById('chat-container').style.display = 'block';
            document.getElementById('room-name').textContent = room;
            
            // Connect to WebSocket
            ws = new WebSocket(`ws://${window.location.host}/ws/${room}/${username}`);
            
            ws.onmessage = function(event) {
                const data = JSON.parse(event.data);
                displayMessage(data);
            };
            
            ws.onclose = function() {
                displaySystemMessage('Connection closed. Please refresh to reconnect.');
            };
            
            ws.onerror = function() {
                displaySystemMessage('Connection error occurred.');
            };
        }
        
        function displayMessage(data) {
            const messagesDiv = document.getElementById('messages');
            
            if (data.type === 'system') {
                const systemMsg = document.createElement('div');
                systemMsg.className = 'system-message';
                systemMsg.textContent = data.message;
                messagesDiv.appendChild(systemMsg);
            } else if (data.type === 'user_count') {
                document.getElementById('user-count').textContent = data.count;
            } else {
                const msgDiv = document.createElement('div');
                msgDiv.className = 'message ' + (data.username === username ? 'own' : 'other');
                msgDiv.innerHTML = `
                    <div class="username">${data.username}</div>
                    <div class="content">${data.message}</div>
                    <div class="timestamp">${data.timestamp || new Date().toLocaleTimeString()}</div>
                `;
                messagesDiv.appendChild(msgDiv);
            }
            
            messagesDiv.scrollTop = messagesDiv.scrollHeight;
        }
        
        function displaySystemMessage(message) {
            const messagesDiv = document.getElementById('messages');
            const systemMsg = document.createElement('div');
            systemMsg.className = 'system-message';
            systemMsg.textContent = message;
            messagesDiv.appendChild(systemMsg);
        }
        
        function sendMessage(event) {
            event.preventDefault();
            const input = document.getElementById('message-input');
            const message = input.value.trim();
            
            if (message && ws.readyState === WebSocket.OPEN) {
                ws.send(message);
                input.value = '';
            }
        }
    </script>
</body>
</html>
"""

@app.get("/")
async def get():
    return HTMLResponse(html)

@app.websocket("/ws/{room}/{username}")
async def websocket_endpoint(websocket: WebSocket, room: str, username: str):
    await manager.connect(websocket, room)
    
    # Send chat history
    history = get_chat_history(room)
    for msg in history:
        await manager.send_personal_message(
            json.dumps({
                'type': 'message',
                'username': msg['username'],
                'message': msg['message'],
                'timestamp': msg['timestamp']
            }),
            websocket
        )
    
    # Notify room about new user
    await manager.broadcast(
        json.dumps({
            'type': 'system',
            'message': f'{username} has joined the chat!'
        }),
        room
    )
    
    # Send updated user count
    await manager.broadcast(
        json.dumps({
            'type': 'user_count',
            'count': manager.get_active_users(room)
        }),
        room
    )
    
    try:
        while True:
            data = await websocket.receive_text()
            
            # Save message to database
            save_message(username, data, room)
            
            # Broadcast message to all users in the room
            await manager.broadcast(
                json.dumps({
                    'type': 'message',
                    'username': username,
                    'message': data,
                    'timestamp': datetime.now().strftime('%H:%M:%S')
                }),
                room
            )
    except WebSocketDisconnect:
        manager.disconnect(websocket, room)
        
        # Notify room about user leaving
        await manager.broadcast(
            json.dumps({
                'type': 'system',
                'message': f'{username} has left the chat.'
            }),
            room
        )
        
        # Send updated user count
        await manager.broadcast(
            json.dumps({
                'type': 'user_count',
                'count': manager.get_active_users(room)
            }),
            room
        )

@app.get("/api/rooms")
async def get_rooms():
    """Get list of active rooms"""
    return {"rooms": list(manager.active_connections.keys())}

@app.get("/api/history/{room}")
async def get_history(room: str):
    """Get chat history for a room"""
    return {"messages": get_chat_history(room)}

if __name__ == "__main__":
    print("Starting Real-Time Chat Application...")
    print("Open http://localhost:8000 in your browser")
    uvicorn.run(app, host="0.0.0.0", port=8000)
