# QUICK START GUIDE - Traffic Control System

## For Your Thesis Defense - SIMPLE STEPS

### Step 1: Prerequisites
Install these first:
- **Python 3.9+**: https://www.python.org/downloads/
- **Node.js 18+**: https://nodejs.org/

### Step 2: Easy Setup (Windows)

1. Open terminal in the `traffic-control-system` folder
2. Run this ONE command:
```bash
start.bat
```

That's it! The script will:
- Install all dependencies
- Set up the database
- Start both backend and frontend
- Open the app automatically

### Step 3: Access the Application

Open your browser and go to:
```
http://localhost:5173
```

You should see the dashboard!

---

## Manual Setup (If script fails)

### Backend Setup

1. Open terminal and navigate to backend folder:
```bash
cd traffic-control-system/backend
```

2. Create virtual environment:
```bash
python -m venv venv
```

3. Activate it:
- Windows: `venv\Scripts\activate`
- Mac/Linux: `source venv/bin/activate`

4. Install dependencies:
```bash
pip install -r requirements.txt
```

5. Create `.env` file:
```bash
copy .env.example .env
```

6. Initialize database:
```bash
python -m app.core.init_db
```

7. Start backend:
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Keep this terminal open!

### Frontend Setup

1. Open NEW terminal and navigate to frontend:
```bash
cd traffic-control-system/frontend
```

2. Install dependencies:
```bash
npm install
```

3. Create `.env` file:
```bash
copy .env.example .env
```

4. Start frontend:
```bash
npm run dev
```

5. Open browser to: `http://localhost:5173`

---

## How to Use for Thesis Demo

### 1. Dashboard
- Shows system overview
- Displays recent simulations
- Quick actions

### 2. Run a Simulation

1. Click "Simulation" in sidebar
2. Select:
   - **Intersection**: Choose a Boac location (e.g., "Paula Lim")
   - **Scenario**: Choose traffic level (e.g., "High Traffic")
   - **Control Type**: "Adaptive Control" (to show your algorithm)
   - **Duration**: 300 seconds (5 minutes)
3. Click "Start Simulation"
4. Watch the traffic simulation run in real-time!

### 3. View Analytics

1. Click "Analytics" in sidebar
2. See comparison between:
   - Fixed-Time Control (traditional)
   - Adaptive Control (your thesis solution)
3. Show the improvement percentages!

### 4. Key Points to Highlight in Defense

✅ **Real-time Simulation**: Shows vehicles moving, signals changing
✅ **Adaptive Algorithm**: Signal timing adjusts based on traffic
✅ **Traffic Density Calculation**: LOW, MODERATE, HIGH, VERY_HIGH
✅ **Performance Metrics**: Waiting time, throughput, congestion
✅ **Before/After Comparison**: Shows improvement with adaptive control
✅ **Boac Locations**: All 4 specified intersections included

---

## Troubleshooting

### Backend won't start
- Make sure Python is installed: `python --version`
- Make sure port 8000 is not in use
- Check if venv is activated (you should see `(venv)` in terminal)

### Frontend won't start
- Make sure Node.js is installed: `node --version`
- Delete `node_modules` folder and run `npm install` again
- Make sure port 5173 is not in use

### Database errors
- Delete `traffic_control.db` file
- Run `python -m app.core.init_db` again

### "Module not found" errors
- Backend: Make sure venv is activated, run `pip install -r requirements.txt`
- Frontend: Run `npm install` again

### Simulation not showing vehicles
- This is normal in demo mode
- The simulation engine is running
- Check the metrics panel for real-time data

---

## What's Included

### ✅ Backend (FastAPI)
- Traffic simulation engine
- Adaptive traffic control algorithm
- Vehicle spawning and movement
- Signal timing logic
- Database (SQLite)
- REST API
- WebSocket for real-time updates

### ✅ Frontend (React)
- Dashboard
- Traffic simulation visualization
- Real-time metrics display
- Traffic signal indicators
- Analytics and comparison charts
- Intersection monitoring
- All Boac locations configured

### ✅ Pre-loaded Data
- 4 Boac intersections:
  1. Nepomuceno/Tabi Bridge
  2. Crossroad 1 – Paula Lim
  3. Crossroad 2 – Dalagita Hair Salon
  4. Crossroad 3 – Blue/Cream Building

- 6 Traffic scenarios:
  1. Low Traffic
  2. Moderate Traffic
  3. High Traffic
  4. Very High Traffic
  5. Peak Hour
  6. Custom

---

## For Thesis Documentation

### System Architecture
```
┌─────────────────┐
│  React Frontend │
│  (Port 5173)    │
└────────┬────────┘
         │ REST API
         │ WebSocket
┌────────▼────────┐
│ FastAPI Backend │
│  (Port 8000)    │
└────────┬────────┘
         │
    ┌────┴────┬──────────────┐
    │         │              │
┌───▼───┐ ┌──▼───┐ ┌───────▼────────┐
│SQLite │ │ Sim  │ │Traffic Control │
│  DB   │ │Engine│ │   Algorithm    │
└───────┘ └──────┘ └────────────────┘
```

### Key Algorithms Implemented

1. **Traffic Density Classification**
   - Based on vehicle count
   - 4 levels: LOW, MODERATE, HIGH, VERY_HIGH

2. **Adaptive Signal Timing**
   - Considers vehicle count both directions
   - Adjusts green duration based on density
   - Accounts for waiting time
   - Prevents unsafe signal states

3. **Congestion Level Calculation**
   - Multi-factor: vehicle count, queue, waiting time, occupancy
   - 4 levels: LOW, MODERATE, HIGH, CRITICAL

### Simulation Flow
```
1. User configures simulation
2. System spawns vehicles based on arrival rate
3. Vehicles enter queue when signal is RED
4. Adaptive algorithm calculates optimal green duration
5. Vehicles proceed when signal is GREEN
6. System records metrics every second
7. Real-time data sent to frontend via WebSocket
8. Final results saved to database
9. Analytics compare fixed vs adaptive performance
```

---

## API Endpoints (For Documentation)

- `GET /api/intersections` - List intersections
- `GET /api/scenarios` - List scenarios
- `POST /api/simulations` - Create simulation
- `POST /api/simulations/{id}/start` - Start simulation
- `POST /api/simulations/{id}/pause` - Pause simulation
- `POST /api/simulations/{id}/reset` - Reset simulation
- `GET /api/simulations/{id}/metrics` - Get real-time metrics
- `WS /api/simulations/{id}/ws` - WebSocket for live updates
- `GET /api/analytics/comparison` - Compare control types
- `GET /api/hardware/status` - Hardware status

Full API documentation: http://localhost:8000/docs

---

## Demo Script for Thesis Defense

**1. Introduction (1 minute)**
- "This is a web-based Traffic Control System Simulation for Municipality of Boac"
- "It demonstrates how adaptive traffic control can improve traffic flow"

**2. Show Dashboard (1 minute)**
- Point out system status
- Show quick actions
- Explain it's a simulation/prototype

**3. Configure Simulation (2 minutes)**
- Go to Simulation page
- Select "Crossroad 1 – Paula Lim"
- Select "High Traffic" scenario
- Choose "Adaptive Control"
- Explain the parameters

**4. Run Simulation (3-5 minutes)**
- Click Start
- Show real-time visualization
- Point out:
  - Vehicles queuing
  - Traffic signals changing
  - Metrics updating in real-time
  - Adaptive algorithm adjusting green time
  - Queue lengths decreasing

**5. Show Analytics (2 minutes)**
- Go to Analytics page
- Show Fixed vs Adaptive comparison
- Highlight improvement percentages:
  - "Waiting time reduced by X%"
  - "Throughput increased by Y%"
  - "Queue length reduced by Z%"

**6. Q&A**
- Be ready to explain:
  - How density is calculated
  - How adaptive algorithm works
  - Why this is better than fixed-time
  - How it could be deployed with Raspberry Pi

---

## Important Notes for Defense

⚠️ **This is a SIMULATION/PROTOTYPE**
- Not deployed to real roads
- Demonstrates concept and feasibility
- Results are based on simulation models

✅ **What Works**
- Complete traffic simulation engine
- Adaptive traffic control algorithm
- Real-time visualization
- Performance comparison
- All Boac locations configured

🔧 **Future Work** (if asked)
- Integration with real traffic cameras
- YOLO vehicle detection from live video
- Raspberry Pi hardware prototype
- Multi-intersection coordination
- Cloud deployment

---

## Need Help?

- Check `README.md` for full documentation
- Check backend logs: `backend/logs/app.log`
- Check browser console (F12) for frontend errors
- Make sure both servers are running
- Make sure you're using correct URLs

---

## Success Checklist

Before your defense, verify:

- [ ] Backend starts without errors
- [ ] Frontend loads in browser
- [ ] Dashboard shows 4 intersections
- [ ] Can create and start simulation
- [ ] Simulation shows real-time updates
- [ ] Metrics panel updates every second
- [ ] Traffic signals change colors
- [ ] Analytics page shows comparison
- [ ] All pages load without errors

If all checked, you're ready! 🎉

---

**You got this! Good luck with your thesis defense!** 💪
