# Traffic Control System Simulation for Municipality of Boac

## Project Overview

This is a web-based Traffic Control System Simulation developed as a thesis project for demonstrating how an adaptive traffic control system can monitor traffic conditions, estimate vehicle density, dynamically adjust traffic signal timing, and improve traffic flow in the Municipality of Boac.

**IMPORTANT:** This is a PROTOTYPE/SIMULATION system. It is NOT intended to directly control real public-road traffic. The application demonstrates how the proposed system would work in a controlled simulation environment.

## System Architecture

```
┌───────────────────────┐
│   WEB FRONTEND        │
│   React + TypeScript  │
└───────────┬───────────┘
            │
      REST / WebSocket
            │
┌───────────▼───────────┐
│   FASTAPI BACKEND     │
└───────────┬───────────┘
            │
┌───────────┼───────────┐
│           │           │
▼           ▼           ▼
YOLO     Traffic    Simulation
Engine   Control    Engine
         Algorithm
            │
         ▼
    Raspberry Pi
    (Optional)
            │
         ▼
    Database
    SQLite
```

## Features

### Core Features
- **Traffic Simulation:** Visual browser-based traffic simulation with vehicles, intersections, and traffic signals
- **Vehicle Detection:** YOLO-based vehicle detection from video uploads (MODE A)
- **Manual Configuration:** Simulate traffic scenarios without camera/video input (MODE B)
- **Adaptive Traffic Control:** Dynamic signal timing based on real-time traffic density
- **Traffic Analytics:** Comprehensive traffic flow analysis and reporting
- **Intersection Monitoring:** Monitor multiple Boac locations simultaneously
- **Before/After Comparison:** Compare fixed-time vs. adaptive traffic control performance

### Supported Locations
1. Nepomuceno/Tabi Bridge
2. Crossroad 1 – Paula Lim
3. Crossroad 2 – Dalagita Hair Salon
4. Crossroad 3 – Blue/Cream Building

### Traffic Scenarios
- Low Traffic
- Moderate Traffic
- High Traffic
- Very High Traffic
- Peak Hour
- Custom

## Technology Stack

### Frontend
- React 18
- TypeScript
- Vite
- Tailwind CSS
- Recharts (for analytics)
- WebSocket (for real-time updates)

### Backend
- Python 3.9+
- FastAPI
- SQLAlchemy
- SQLite (development) / PostgreSQL (production-ready)
- WebSockets
- Pydantic

### Computer Vision
- YOLO (YOLOv3/YOLOv4)
- OpenCV
- NumPy

### Hardware Integration (Optional)
- Raspberry Pi support (abstracted interface)
- GPIO control for LED traffic lights

## Installation

### Prerequisites
- Python 3.9 or higher
- Node.js 18 or higher
- npm or yarn

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

5. Initialize the database:
```bash
python -m app.core.init_db
```

6. Run the backend:
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. Run the development server:
```bash
npm run dev
```

5. Open your browser to `http://localhost:5173`

## Running the Application

### Demo Mode (No YOLO/Camera Required)
Perfect for thesis demonstrations when hardware is unavailable.

1. Start the backend in demo mode:
```bash
cd backend
python -m app.main --demo
```

2. Start the frontend:
```bash
cd frontend
npm run dev
```

3. Navigate to Dashboard → Select a location and scenario → Start Simulation

### YOLO Mode (Vehicle Detection)
Requires YOLO model weights.

1. Confirm the included YOLOv4-tiny files:
```bash
cd backend
ls yolov4-tiny.weights yolov4-tiny.cfg coco.names
```

2. Start the backend:
```bash
cd backend
uvicorn app.main:app --reload
```

3. Upload a traffic video in the Vehicle Detection page

### Raspberry Pi Mode (Hardware Integration)
Optional physical prototype.

1. Configure Raspberry Pi connection in Settings
2. Enable hardware mode
3. The system will send signal commands to the Pi

## API Documentation

Once the backend is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Key Endpoints

```
GET  /api/intersections           # List all intersections
GET  /api/scenarios                # List traffic scenarios
POST /api/simulations              # Create simulation
POST /api/simulations/{id}/start   # Start simulation
POST /api/simulations/{id}/pause   # Pause simulation
POST /api/simulations/{id}/reset   # Reset simulation
GET  /api/simulations/{id}/metrics # Get real-time metrics
POST /api/detection/upload         # Upload video for detection
GET  /api/analytics                # Get analytics data
POST /api/reports/export           # Export reports
GET  /api/hardware/status          # Check hardware status
```

## Usage Workflow

### Complete Demonstration

1. **Open Dashboard** - View current system status
2. **Select Location** - Choose Paula Lim, Tabi Bridge, etc.
3. **Select Scenario** - Choose traffic scenario (High Traffic, Peak Hour, etc.)
4. **Configure Parameters** - Adjust vehicle arrival rates, density thresholds
5. **Start Simulation** - Begin traffic simulation
6. **Monitor Real-time** - Watch vehicles move, signals change, metrics update
7. **View Analytics** - Analyze traffic flow, waiting times, congestion
8. **Compare Results** - See fixed-time vs. adaptive control performance
9. **Generate Report** - Export simulation results

## Traffic Density Classification

Configurable thresholds (default):
- **LOW:** 0-5 vehicles
- **MODERATE:** 6-10 vehicles
- **HIGH:** 11-20 vehicles
- **VERY HIGH:** 21+ vehicles

## Adaptive Traffic Control Algorithm

The system adapts signal timing based on traffic conditions:

- **LOW TRAFFIC:** Green = 20s, Yellow = 3s
- **MODERATE TRAFFIC:** Green = 30s, Yellow = 3s
- **HIGH TRAFFIC:** Green = 45s, Yellow = 3s
- **VERY HIGH TRAFFIC:** Green = 60s, Yellow = 3s

All parameters are configurable in Settings.

## Project Structure

```
traffic-control-system/
├── frontend/              # React frontend
│   ├── src/
│   │   ├── components/    # Reusable components
│   │   ├── pages/         # Page components
│   │   ├── features/      # Feature modules
│   │   ├── services/      # API services
│   │   ├── types/         # TypeScript types
│   │   └── utils/         # Utilities
│   └── package.json
├── backend/               # FastAPI backend
│   ├── app/
│   │   ├── api/          # API routes
│   │   ├── core/         # Core config
│   │   ├── models/       # Database models
│   │   ├── schemas/      # Pydantic schemas
│   │   ├── services/     # Business logic
│   │   ├── simulation/   # Simulation engine
│   │   ├── detection/    # YOLO detection
│   │   └── hardware/     # Raspberry Pi interface
│   └── requirements.txt
├── models/               # YOLO models
├── data/                 # Sample data
└── docs/                 # Documentation
```

## Testing

### Backend Tests
```bash
cd backend
pytest
```

### Frontend Tests
```bash
cd frontend
npm run test
```

## Troubleshooting

### YOLO Model Not Found
- Ensure `yolov4-tiny.weights`, `yolov4-tiny.cfg`, and `coco.names` are in `backend/`
- System will fall back to demo mode

### Database Connection Issues
- Check if SQLite database is initialized
- Run: `python -m app.core.init_db`

### Simulation Not Starting
- Check browser console for errors
- Verify backend WebSocket connection
- Try demo mode first

### Raspberry Pi Not Connected
- System works without Pi in simulation mode
- Check hardware settings configuration
- Verify Pi network connectivity

## Thesis Demonstration Procedure

1. **Preparation:**
   - Start backend and frontend
   - Verify demo mode works
   - Load sample scenarios

2. **Presentation:**
   - Show dashboard overview
   - Select Boac location
   - Run simulation with different scenarios
   - Demonstrate adaptive algorithm
   - Show before/after comparison
   - Generate report

3. **Fallback:**
   - Always have demo mode ready
   - Pre-generate sample analytics
   - Have screenshots as backup

## Known Limitations

- This is a simulation/prototype system
- Results are based on simulation models, not real-world deployment
- Hardware integration requires additional setup
- YOLO requires pre-trained weights

## Future Enhancements

- Integration with real traffic cameras
- Multi-intersection coordination
- Machine learning-based prediction
- Mobile application
- Cloud deployment

## License

[Your License Here]

## Contributors

[Your Names Here]

## Acknowledgments

- Municipality of Boac
- [Your Institution]
- Drive.ai Dataset
- YOLO developers
