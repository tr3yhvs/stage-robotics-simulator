import os
import json
import random
import threading
import asyncio
from dataclasses import dataclass
from typing import List, Tuple, Dict, Any

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("python-dotenv not installed → using only system environment variables")

from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from pydantic import BaseModel

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    print("ERROR: GEMINI_API_KEY not found!")
    print("Fix:")
    print("  1. Create .env file:")
    print("     GEMINI_API_KEY=your_real_key_here")
    print("  2. Or set in PowerShell:")
    print("     $env:GEMINI_API_KEY = 'your_real_key_here'")
    raise ValueError("GEMINI_API_KEY is required")

client = genai.Client(api_key=API_KEY)

app = FastAPI(title="Dynamic Stage Robotics Simulator")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

if not os.path.exists("static"):
    os.makedirs("static")
app.mount("/static", StaticFiles(directory="static"), name="static")

@dataclass
class Robot:
    id: int
    pos: Tuple[float, float]
    battery: float
    status: str = "idle"

@dataclass
class StageElement:
    id: int
    type: str
    pos: Tuple[float, float]
    size: str = "medium"
    weight_kg: float = 100.0

state_lock = threading.Lock()
state: Dict[str, Any] = {
    "venue": "Custom",
    "capacity": 0,
    "stage_width": 20.0,
    "stage_depth": 15.0,
    "genre": "rock",
    "show_type": "concert",
    "elements": [],
    "dynamic_phases": [],
    "robots": [Robot(id=1, pos=(2.0, 2.0), battery=100), Robot(id=2, pos=(3.0, 3.0), battery=100)],
    "current_phase": 0,
    "status": "idle",
    "plan_reason": "",
    "logs": [],
    "paused": False
}

VENUES = {
    "Madison Square Garden": {"capacity": 19812, "stage_width": 18, "stage_depth": 12, "city": "New York, USA"},
    "Wembley Stadium": {"capacity": 90000, "stage_width": 30, "stage_depth": 20, "city": "London, UK"},
    "O2 Arena": {"capacity": 20000, "stage_width": 22, "stage_depth": 15, "city": "London, UK"},
    "Custom (manual)": {"capacity": 10000, "stage_width": 20, "stage_depth": 15, "city": "Your choice"}
}

def is_valid_position(pos: Tuple[float, float]) -> bool:
    return 0 <= pos[0] <= state["stage_width"] and 0 <= pos[1] <= state["stage_depth"]

def check_collisions(pos: Tuple[float, float], ignore_id: int = None) -> bool:
    with state_lock:
        all_pos = [tuple(r.pos) for r in state['robots'] if r.id != ignore_id] + [tuple(e.pos) for e in state['elements']]
    return tuple(pos) in all_pos

def drain_battery(distance: float, load_weight: float) -> float:
    return distance * 0.5 + load_weight * 0.1

def select_best_robot() -> Robot:
    with state_lock:
        return max(state['robots'], key=lambda r: r.battery)

def apply_move(robot_id: int, new_pos: Tuple[float, float], load_weight: float = 0.0) -> bool:
    with state_lock:
        robot = next((r for r in state['robots'] if r.id == robot_id), None)
        if not robot or not is_valid_position(new_pos) or check_collisions(new_pos, robot_id):
            return False
        distance = ((new_pos[0] - robot.pos[0])**2 + (new_pos[1] - robot.pos[1])**2)**0.5
        robot.battery -= drain_battery(distance, load_weight)
        robot.pos = new_pos
        state['logs'].append(f"[Robot {robot_id}]: Moved to {new_pos}. Battery: {robot.battery:.1f}%")
        if robot.battery < 20:
            state['logs'].append(f"[Alert]: Robot {robot_id} low battery ({robot.battery:.1f}%)")
        return True

def generate_stage_plan(venue_data: dict, genre: str, show_type: str) -> dict:
    prompt = f"""
You are an AI stage robotics planner.
Venue: {venue_data['city']}, capacity {venue_data['capacity']}, stage {venue_data['stage_width']}x{venue_data['stage_depth']}m.
Show type: {show_type}, Genre: {genre}

Generate simple plan for robots to place and move elements during show.

Return ONLY valid JSON, no extra text, no markdown:

{{
  "verdict": "feasible",
  "reason": "simple plan",
  "initial_elements": [
    {{"type": "drum_riser", "pos": [15,12], "weight_kg": 500}},
    {{"type": "amp_stack_L", "pos": [5,5], "weight_kg": 150}},
    {{"type": "amp_stack_R", "pos": [25,5], "weight_kg": 150}},
    {{"type": "keyboard_riser", "pos": [8,8], "weight_kg": 200}},
    {{"type": "LED_wall_center", "pos": [15,18], "weight_kg": 1000}}
  ],
  "dynamic_phases": [
    {{"phase": "intro", "duration_sec": 60, "moves": [
      {{"element_id": 0, "new_pos": [6,6]}},
      {{"element_id": 2, "new_pos": [12,12]}}
    ]}},
    {{"phase": "opening_blast", "duration_sec": 90, "moves": [
      {{"element_id": 3, "new_pos": [10,7]}}
    ]}},
    {{"phase": "mid_song_shift", "duration_sec": 120, "moves": [
      {{"element_id": 2, "new_pos": [22,5]}}
    ]}},
    {{"phase": "climax_build", "duration_sec": 60, "moves": [
      {{"element_id": 0, "new_pos": [5,5]}},
      {{"element_id": 1, "new_pos": [15,5]}}
    ]}}
  ]
}}
"""
    try:
        response = client.models.generate_content(
            model="models/gemini-2.5-flash",
            contents=[{"role": "user", "parts": [{"text": prompt}]}]
        )
        text = response.text.strip()
        print("Raw Gemini response:", text)

        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif not text.startswith("{"):
            raise ValueError("No JSON")

        plan = json.loads(text)
        print("Parsed plan:", plan)
        return plan
    except Exception as e:
        print(f"Gemini error: {e}")
        print("Using fallback plan")
        return {
            "verdict": "feasible",
            "reason": "fallback plan",
            "initial_elements": [
                {"type": "speaker_left", "pos": [5, 5], "weight_kg": 100},
                {"type": "speaker_right", "pos": [15, 5], "weight_kg": 100},
                {"type": "LED_wall", "pos": [10, 10], "weight_kg": 200}
            ],
            "dynamic_phases": [
                {"phase": "intro", "duration_sec": 60, "moves": [
                    {"element_id": 0, "new_pos": [6, 6]},
                    {"element_id": 2, "new_pos": [12, 12]}
                ]},
                {"phase": "main", "duration_sec": 120, "moves": [
                    {"element_id": 1, "new_pos": [14, 6]}
                ]}
            ]
        }

# Pydantic models
class PhaseRequest(BaseModel):
    phase: int

# WebSocket
active_websockets: List[WebSocket] = []

async def broadcast_state():
    serialized = {
        **state,
        "robots": [{"id": r.id, "pos": list(r.pos), "battery": r.battery, "status": r.status} for r in state["robots"]],
        "elements": [{"id": e.id, "type": e.type, "pos": list(e.pos), "size": e.size, "weight_kg": e.weight_kg} for e in state["elements"]]
    }
    for ws in active_websockets[:]:
        try:
            await ws.send_json(serialized)
        except:
            active_websockets.remove(ws)

@app.on_event("startup")
async def startup_event():
    try:
        await broadcast_state()
        print("Initial broadcast done")
    except Exception as e:
        print(f"Startup broadcast error: {e}")

@app.get("/", response_class=HTMLResponse)
async def dashboard():
    html_content = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Dynamic Stage Robotics Simulator</title>
    <style>
        body {font-family:Arial,sans-serif;margin:20px;background:#111;color:#eee}
        #controls {margin-bottom:20px}
        canvas {border:3px solid #444;background:#222;display:block;margin:0 auto}
        #info {margin-top:15px;padding:10px;background:#333;border-radius:8px}
        #logs {height:150px;overflow-y:scroll;background:#222;padding:10px;border:1px solid #444;margin-top:10px;font-size:12px}
        #batteries {display:flex;justify-content:space-around}
        .battery {background:#444;padding:5px;border-radius:5px}
        select,button,input {padding:8px;margin:5px;font-size:16px}
    </style>
</head>
<body>
    <h1>Dynamic Concert Stage Simulator (Robots Only)</h1>
    <p>AI plans layout & real-time movements — no stage crew needed.</p>

    <div id="controls">
        <label>Venue:</label>
        <select id="venueSelect">""" + "".join(f'<option value="{k}">{k}</option>' for k in VENUES) + """</select>

        <label>Genre:</label>
        <select id="genre">
            <option value="rock">Rock</option>
            <option value="electronic">Electronic</option>
            <option value="pop">Pop</option>
        </select>

        <label>Show type:</label>
        <select id="showType">
            <option value="concert">Concert</option>
            <option value="musical theater">Theater</option>
        </select>

        <button onclick="generatePlan()">Generate & Simulate</button>
        <button onclick="togglePause()">Pause/Resume</button>
        <button onclick="emergencyStop()">Emergency Stop</button>
    </div>

    <canvas id="canvas" width="800" height="600"></canvas>
    <div id="info">Waiting...</div>
    <div id="batteries"></div>
    <div id="logs">Live Logs:<br></div>

    <script>
        const canvas = document.getElementById('canvas');
        const ctx = canvas.getContext('2d');
        const scaleX = canvas.width / 40;
        const scaleY = canvas.height / 30;

        let state = {
            elements: [],
            dynamic_phases: [],
            current_phase: 0,
            logs: [],
            robots: [],
            paused: false
        };

        const ws = new WebSocket(`ws://${location.host}/ws`);

        ws.onopen = () => {
            console.log('WebSocket connected successfully');
        };

        ws.onmessage = (e) => {
            try {
                const newState = JSON.parse(e.data);
                console.log('Received state from server:', newState);
                state = newState;
                animate();
            } catch (err) {
                console.error('WebSocket parse error:', err, 'Raw data:', e.data);
            }
        };

        ws.onerror = (err) => {
            console.error('WebSocket error:', err);
        };

        ws.onclose = () => {
            console.log('WebSocket closed');
        };

        function drawStage() {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            ctx.fillStyle = '#444';
            ctx.fillRect(0, 0, canvas.width, canvas.height);
            ctx.strokeStyle = '#555';
            for (let i = 0; i <= 40; i++) {
                ctx.beginPath();
                ctx.moveTo(i * scaleX, 0);
                ctx.lineTo(i * scaleX, canvas.height);
                ctx.stroke();
            }
            for (let i = 0; i <= 30; i++) {
                ctx.beginPath();
                ctx.moveTo(0, i * scaleY);
                ctx.lineTo(canvas.width, i * scaleY);
                ctx.stroke();
            }
        }

        function drawElement(el, pos) {
            let color = '#888';
            let label = (el.type || '').slice(0, 4).toUpperCase();

            if (el.type.includes('speaker') || el.type.includes('amp')) {
                color = '#ff8800';
                label = 'AMP';
            }
            if (el.type.includes('LED')) {
                color = '#00ccff';
                label = 'LED';
            }
            if (el.type.includes('drum')) {
                color = '#ff4444';
                label = 'DRUM';
            }
            if (el.type.includes('keyboard')) {
                color = '#88ff88';
                label = 'KEYB';
            }

            ctx.fillStyle = color;
            ctx.fillRect(pos[0] * scaleX - 20, pos[1] * scaleY - 20, 40, 40);
            ctx.fillStyle = '#000';
            ctx.font = '14px Arial';
            ctx.textAlign = 'center';
            ctx.fillText(label, pos[0] * scaleX, pos[1] * scaleY + 5);
        }

        function updateBatteries() {
            const batteriesDiv = document.getElementById('batteries');
            if (state.robots && state.robots.length > 0) {
                batteriesDiv.innerHTML = state.robots.map(r =>
                    `<div class="battery">Robot ${r.id}: ${r.battery ? r.battery.toFixed(1) : '??'}%</div>`
                ).join('');
            } else {
                batteriesDiv.innerHTML = '<div class="battery">No robots</div>';
            }
        }

        function updateLogs() {
            const logsDiv = document.getElementById('logs');
            logsDiv.innerHTML = 'Live Logs:<br>' + (state.logs && state.logs.length > 0 ?
                state.logs.join('<br>') : 'No logs yet');
            logsDiv.scrollTop = logsDiv.scrollHeight;
        }

        function animate() {
            drawStage();

            if (state.elements && state.elements.length > 0) {
                state.elements.forEach(el => {
                    const pos = el.pos || [0, 0];
                    drawElement(el, pos);
                });
            } else {
                console.log('No elements to draw');
            }

            const infoDiv = document.getElementById('info');
            infoDiv.innerHTML = `Phase: ${state.dynamic_phases && state.dynamic_phases[state.current_phase] ? state.dynamic_phases[state.current_phase].phase : 'ready'}<br>Status: ${state.status || 'idle'}`;

            updateBatteries();
            updateLogs();
        }

        async function generatePlan() {
            const venue = document.getElementById('venueSelect').value;
            const genre = document.getElementById('genre').value;
            const showType = document.getElementById('showType').value;

            try {
                const response = await fetch(`/plan?venue=${encodeURIComponent(venue)}&genre=${genre}&show_type=${showType}`);
                if (response.ok) {
                    alert('Plan generated! Waiting for movement...');
                    console.log('Plan request successful');
                } else {
                    alert(`Error: ${response.status} ${response.statusText}`);
                }
            } catch (e) {
                alert('Fetch error: ' + e.message);
                console.error('Generate plan fetch failed:', e);
            }
        }

        function togglePause() {
            state.paused = !state.paused;
            alert(state.paused ? 'Paused' : 'Resumed');
        }

        async function emergencyStop() {
            try {
                await fetch('/emergency_stop', { method: 'POST' });
                alert('Emergency stop!');
            } catch (e) {
                alert('Emergency stop failed: ' + e.message);
            }
        }

        // Initial draw
        animate();
    </script>
    """
    return HTMLResponse(content=html_content)

@app.get("/plan")
async def plan(venue: str = "Custom (manual)", genre: str = "rock", show_type: str = "concert"):
    with state_lock:
        venue_data = VENUES.get(venue, VENUES["Custom (manual)"])
        state.update({
            "venue": venue,
            "capacity": venue_data["capacity"],
            "stage_width": venue_data["stage_width"],
            "stage_depth": venue_data["stage_depth"],
            "genre": genre,
            "show_type": show_type,
            "logs": [],
            "paused": False
        })

        plan_data = generate_stage_plan(venue_data, genre, show_type)
        print("Generated plan_data:", plan_data)

        state["verdict"] = plan_data.get("verdict", "unknown")
        state["plan_reason"] = plan_data.get("reason", "")
        state["elements"] = [StageElement(id=i, type=e["type"], pos=tuple(e["pos"]), weight_kg=e.get("weight_kg", 100.0)) for i, e in enumerate(plan_data.get("initial_elements", []))]
        state["dynamic_phases"] = plan_data.get("dynamic_phases", [])
        state["status"] = "planned"
        state["logs"].append("[System]: Plan generated")

    await broadcast_state()
    return {"status": "success"}

@app.post("/apply_phase")
async def apply_phase(body: PhaseRequest):
    with state_lock:
        print(f"Apply phase requested: {body.phase}")

        # Real movement from phases
        if body.phase < len(state["dynamic_phases"]):
            moves = state["dynamic_phases"][body.phase].get("moves", [])
            for move in moves:
                eid = move.get("element_id")
                new_pos = tuple(move.get("new_pos", []))
                if eid is not None and len(new_pos) == 2:
                    robot = select_best_robot()
                    weight = state["elements"][eid].weight_kg if eid < len(state["elements"]) else 0
                    if apply_move(robot.id, new_pos, weight):
                        if eid < len(state["elements"]):
                            state["elements"][eid].pos = new_pos
                            state["logs"].append(f"[System]: Element {eid} moved to {new_pos} by Robot {robot.id}")

        # If no moves in phase, log it
        if not moves:
            state["logs"].append(f"[Phase {body.phase}]: No moves defined")

    await broadcast_state()
    return {"status": "success"}

@app.post("/emergency_stop")
async def emergency_stop():
    with state_lock:
        state["status"] = "stopped"
        state["paused"] = True
        state["logs"].append("[Alert]: Emergency stop!")
    await broadcast_state()
    return {"status": "success"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    active_websockets.append(websocket)
    try:
        while True:
            await asyncio.sleep(0.5)
    except:
        active_websockets.remove(websocket)

print("Stage Robotics Simulator running...")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
