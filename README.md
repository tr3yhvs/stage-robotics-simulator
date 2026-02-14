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

# Create & activate virtual environment
python -m venv venv
source venv/bin/activate    # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set your Gemini API key
echo "GEMINI_API_KEY=your_key_here" > .env

# Run the server
python main.py
