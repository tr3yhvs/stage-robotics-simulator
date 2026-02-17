# AI-Powered Robotics Stage Simulator

**Autonomous concert stage planning and robotic element movement powered by Gemini AI**

This project is an AI-driven simulator that generates intelligent stage layouts and movement sequences for concerts/shows. Gemini 2.5-flash creates executable plans, robots autonomously relocate elements (speakers, LED walls, lighting trusses, risers), while the simulation shows real-time movement, collision avoidance, and battery drain.

**Live Demo:**  
http://70.34.248.186:8000

## Features
- AI-generated stage plans tailored to venue, genre, and show type
- Real-time simulation with Canvas & WebSocket
- Multi-phase show structure (Intro → Drop → Climax → Finale)
- Realistic robot coordination, energy consumption & collision detection
- Fully autonomous execution — no human crew needed on stage
- Hosted on Vultr VPS with persistent runtime (screen/systemd)

## Screenshots

### Interface & Generation
![Interface & Generate](demo-screenshots/interface.png)

### Simulation in Action
![Simulation Before/After](demo-screenshots/simulation.png)

### Live Logs & Battery Status
![Logs & Battery](demo-screenshots/logs.png)

(Add your actual screenshots to the `demo-screenshots/` folder)

## Tech Stack
- **Backend** — FastAPI + Uvicorn
- **AI Planning** — Google Gemini 2.5-flash
- **Frontend** — HTML5 Canvas + JavaScript + WebSocket
- **Hosting** — Vultr VPS (Ubuntu 24.04 LTS)
- **Autonomy** — screen / systemd for persistent execution
- **Dependencies** — see [requirements.txt](requirements.txt)

## Quick Start (Local)

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/ai-stage-robotics-simulator.git
cd ai-stage-robotics-simulator

# Create & activate virtual environment<img width="1366" height="768" alt="Снимок экрана (497)" src="https://github.com/user-attachments/assets/a5e63b13-a7aa-4c82-a416-0b5fa7590a95" />
<img width="1366" height="768" alt="Снимок экрана (496)" src="https://github.com/user-attachments/assets/d92ee15e-9d24-4a4e-bb48-c8dd0dd6b5e4" />
<img width="1366" height="768" alt="Снимок экрана (495)" src="https://github.com/user-attachments/assets/38dcc6ba-4f2b-4338-bc4b-af1aaecf2e60" />
<img width="1366" height="768" alt="Снимок экрана (494)" src="https://github.com/user-attachments/assets/e680dc75-cb93-4ea8-ae9c-dd2497de8a50" />
<img width="1366" height="768" alt="Снимок экрана (493)" src="https://github.com/user-attachments/assets/e553f113-a604-41a7-886d-f0e47dbb1ece" />

python -m venv venv
source venv/bin/activate    # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set your Gemini API key
echo "GEMINI_API_KEY=your_key_here" > .env

# Run the server
python main.py
