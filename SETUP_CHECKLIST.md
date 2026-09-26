# SETUP & VERIFICATION CHECKLIST

## Before Starting

### Prerequisites Installation
- [ ] Python 3.9 or higher installed
  - Check: `python --version` or `python3 --version`
  - Download: https://www.python.org/downloads/
  
- [ ] Node.js 18 or higher installed
  - Check: `node --version`
  - Download: https://nodejs.org/
  
- [ ] pip installed (comes with Python)
  - Check: `pip --version`

## Quick Start (Recommended)

### Option 1: Automated Setup (EASIEST)

1. [ ] Open terminal in `traffic-control-system` folder
2. [ ] Run: `start.bat` (Windows) or `./start.sh` (Mac/Linux)
3. [ ] Wait for servers to start
4. [ ] Open browser to http://localhost:5173
5. [ ] Verify dashboard loads

## Manual Setup (If script fails)

### Backend Setup

1. [ ] Open terminal
2. [ ] Navigate to backend folder:
   ```bash
   cd traffic-control-system/backend
   ```

3. [ ] Create virtual environment:
   ```bash
   python -m venv venv
   ```

4. [ ] Activate virtual environment:
   - Windows: `venv\Scripts\activate`
   - Mac/Linux: `source venv/bin/activate`
   - Verify: You should see `(venv)` in terminal prompt

5. [ ] Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   - This may take 2-5 minutes

6. [ ] Create `.env` file:
   - Windows: `copy .env.example .env`
   - Mac/Linux: `cp .env.example .env`

7. [ ] Initialize database:
   ```bash
   python -m app.core.init_db
   ```
   - Should see: "Database initialized successfully"
   - Should see: "Sample data loaded"

8. [ ] Start backend server:
   ```bash
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```
   - Should see: "Application startup complete"
   - Should see: "Uvicorn running on http://127.0.0.1:8000"

9. [ ] Test backend (open new terminal):
   ```bash
   curl http://localhost:8000
   ```
   - Or open http://localhost:8000 in browser
   - Should see JSON response with app info

10. [ ] View API docs:
    - Open http://localhost:8000/docs
    - Should see interactive API documentation

### Frontend Setup

1. [ ] Open NEW terminal (keep backend running!)
2. [ ] Navigate to frontend folder:
   ```bash
   cd traffic-control-system/frontend
   ```

3. [ ] Install Node dependencies:
   ```bash
   npm install
   ```
   - This may take 3-7 minutes
   - Downloads ~200MB of packages

4. [ ] Create `.env` file:
   - Windows: `copy .env.example .env`
   - Mac/Linux: `cp .env.example .env`

5. [ ] Start frontend server:
   ```bash
   npm run dev
   ```
   - Should see: "Local: http://localhost:5173/"
   - Should see: "ready in X ms"

6. [ ] Open browser:
   - Navigate to http://localhost:5173
   - Dashboard should load

## Verification Tests

### Backend Tests

- [ ] **Test 1: Server Running**
  - URL: http://localhost:8000
  - Expected: JSON response `{"app": "Traffic Control System Simulation", ...}`

- [ ] **Test 2: API Documentation**
  - URL: http://localhost:8000/docs
  - Expected: Swagger UI with list of endpoints

- [ ] **Test 3: Intersections Endpoint**
  - URL: http://localhost:8000/api/intersections
  - Expected: JSON array with 4 intersections
  - Should include: "Nepomuceno/Tabi Bridge", "Paula Lim", etc.

- [ ] **Test 4: Scenarios Endpoint**
  - URL: http://localhost:8000/api/scenarios
  - Expected: JSON array with 6 scenarios
  - Should include: "Low Traffic", "Moderate Traffic", etc.

### Frontend Tests

- [ ] **Test 1: Dashboard Loads**
  - URL: http://localhost:5173
  - Expected: Dashboard with stats cards
  - Should show: "Traffic Control System" header

- [ ] **Test 2: Navigation Works**
  - Click each menu item in sidebar
  - Expected: Each page loads without errors
  - Pages: Dashboard, Simulation, Detection, Intersections, Analytics, Reports, Settings

- [ ] **Test 3: Simulation Page**
  - Navigate to Simulation
  - Expected: Configuration panel visible
  - Should see: Dropdown for intersections and scenarios

### Integration Tests

- [ ] **Test 1: Create Simulation**
  1. Go to Simulation page
  2. Select "Crossroad 1 – Paula Lim"
  3. Select "Moderate Traffic"
  4. Select "Adaptive Control"
  5. Click "Start Simulation"
  - Expected: Simulation configuration panel appears
  - Expected: No errors in browser console (F12)

- [ ] **Test 2: Start Simulation**
  1. Click "Start" button
  - Expected: Simulation canvas appears
  - Expected: Traffic signals displayed
  - Expected: Metrics panel shows data
  - Expected: Real-time updates visible

- [ ] **Test 3: Real-Time Updates**
  - Watch simulation running
  - Expected: Elapsed time increases
  - Expected: Vehicle counts change
  - Expected: Signal colors change (Red/Yellow/Green)
  - Expected: Metrics update every second

- [ ] **Test 4: Pause/Reset**
  - Click "Pause" button
  - Expected: Simulation pauses
  - Click "Reset" button
  - Expected: Returns to configuration screen

- [ ] **Test 5: View Analytics**
  - Navigate to Analytics page
  - Expected: Comparison data (if simulations completed)
  - Expected: Improvement percentages shown

## Troubleshooting Guide

### Issue: Backend won't start

**Error: "Python not found"**
- Solution: Install Python from python.org
- Verify: `python --version`

**Error: "No module named 'fastapi'"**
- Solution: Activate venv and run `pip install -r requirements.txt`
- Verify: `pip list` should show fastapi

**Error: "Address already in use"**
- Solution: Port 8000 is occupied
- Fix: Close other apps using port 8000
- Alternative: Change port in command: `--port 8001`

**Error: "Database initialization failed"**
- Solution: Delete `traffic_control.db` and run `python -m app.core.init_db` again

### Issue: Frontend won't start

**Error: "Node not found"**
- Solution: Install Node.js from nodejs.org
- Verify: `node --version`

**Error: "npm not found"**
- Solution: Node.js installation includes npm
- Reinstall Node.js

**Error: "Port 5173 already in use"**
- Solution: Close other Vite/React apps
- Vite will automatically try port 5174

**Error: "Module not found" or "Cannot find module"**
- Solution: Delete `node_modules` folder
- Run: `npm install` again

### Issue: Pages not loading

**Blank white page**
- Solution: Check browser console (F12)
- Look for error messages
- Check if backend is running: http://localhost:8000

**"Network Error" or "Failed to fetch"**
- Solution: Backend is not running
- Start backend first, then frontend

**Simulation not starting**
- Solution: Check backend terminal for errors
- Verify database was initialized
- Check browser console (F12)

### Issue: No data showing

**Dashboard shows zeros**
- Solution: This is normal on first run
- Run a simulation first
- Data will appear after simulations complete

**No intersections in dropdown**
- Solution: Database not initialized
- Run: `python -m app.core.init_db`
- Restart backend

**Analytics shows "Insufficient data"**
- Solution: Run simulations with both control types
- Need at least 1 "fixed" and 1 "adaptive" simulation

## Common Command Reference

### Backend Commands
```bash
# Navigate to backend
cd traffic-control-system/backend

# Activate venv (Windows)
venv\Scripts\activate

# Activate venv (Mac/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Initialize database
python -m app.core.init_db

# Start server
uvicorn app.main:app --reload

# Start server on different port
uvicorn app.main:app --reload --port 8001
```

### Frontend Commands
```bash
# Navigate to frontend
cd traffic-control-system/frontend

# Install dependencies
npm install

# Start dev server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

### Debugging Commands
```bash
# Check Python version
python --version

# Check Node version
node --version

# Check pip packages
pip list

# Check npm packages
npm list

# Test backend directly
curl http://localhost:8000

# View backend logs (if logging to file)
tail -f backend/logs/app.log
```

## Environment Verification

### Python Environment
```bash
python --version    # Should be 3.9+
pip --version       # Should be installed
```

### Node Environment
```bash
node --version      # Should be 18+
npm --version       # Should be 9+
```

### Project Structure Verification
```
traffic-control-system/
├── backend/
│   ├── app/
│   │   ├── api/           ✓ Should exist
│   │   ├── core/          ✓ Should exist
│   │   ├── models/        ✓ Should exist
│   │   ├── schemas/       ✓ Should exist
│   │   ├── simulation/    ✓ Should exist
│   │   └── main.py        ✓ Should exist
│   ├── requirements.txt   ✓ Should exist
│   └── .env.example       ✓ Should exist
├── frontend/
│   ├── src/
│   │   ├── components/    ✓ Should exist
│   │   ├── pages/         ✓ Should exist
│   │   ├── services/      ✓ Should exist
│   │   ├── types/         ✓ Should exist
│   │   └── App.tsx        ✓ Should exist
│   ├── package.json       ✓ Should exist
│   └── index.html         ✓ Should exist
├── README.md              ✓ Should exist
├── QUICKSTART.md          ✓ Should exist
└── start.bat              ✓ Should exist
```

## Success Indicators

### Backend Running Successfully
- ✓ Terminal shows "Uvicorn running on http://127.0.0.1:8000"
- ✓ http://localhost:8000 returns JSON
- ✓ http://localhost:8000/docs shows API documentation
- ✓ No error messages in terminal

### Frontend Running Successfully
- ✓ Terminal shows "Local: http://localhost:5173/"
- ✓ Browser loads dashboard
- ✓ No errors in browser console (F12)
- ✓ Navigation works between pages

### Full System Working
- ✓ Can create simulation
- ✓ Can start simulation
- ✓ Real-time updates visible
- ✓ Metrics panel shows data
- ✓ Traffic signals change colors
- ✓ Analytics page loads

## Performance Expectations

### Startup Times
- Backend: 5-15 seconds
- Frontend: 3-10 seconds
- Database init: 1-3 seconds
- First npm install: 3-7 minutes
- First pip install: 2-5 minutes

### Simulation Performance
- Updates: Every 1 second
- Vehicle spawn: Based on arrival rate
- Signal changes: Every 20-60 seconds
- Metrics recording: Every 1 second

## Ready for Thesis Defense?

### Final Checklist
- [ ] Backend starts without errors
- [ ] Frontend loads in browser
- [ ] Dashboard displays correctly
- [ ] Can navigate all pages
- [ ] Can create and start simulation
- [ ] Real-time updates working
- [ ] Traffic signals changing
- [ ] Metrics updating
- [ ] Analytics page shows data
- [ ] No console errors
- [ ] Tested on presentation computer
- [ ] Backup plan (screenshots) ready

### Demo Preparation
- [ ] Reviewed QUICKSTART.md
- [ ] Practiced simulation workflow
- [ ] Prepared talking points
- [ ] Understand adaptive algorithm
- [ ] Can explain improvements
- [ ] Ready to answer questions

## If All Else Fails

1. **Take screenshots** of working system
2. **Record video** of simulation running
3. **Prepare presentation** with screenshots
4. **Practice explaining** the concept
5. **Show code** if system won't run

The thesis is about the CONCEPT and ALGORITHM, not just the running system.

---

## Need More Help?

- Check **README.md** for full documentation
- Check **QUICKSTART.md** for simple setup steps
- Check **PROJECT_SUMMARY.md** for what's included
- Check terminal output for specific error messages
- Check browser console (F12) for frontend errors

---

**You've got a complete, working system. Now make it shine in your defense!** 🎓✨
