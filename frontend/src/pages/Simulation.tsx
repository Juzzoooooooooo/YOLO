import { useEffect, useState } from 'react'
import { Play, Pause, RotateCcw, Settings } from 'lucide-react'
import { intersectionsAPI, scenariosAPI, simulationsAPI, createWebSocket } from '../services/api'
import type { Intersection, Scenario, Simulation as SimulationType, TrafficMetrics } from '../types'
import TrafficSimulationCanvas from '../components/TrafficSimulationCanvas'
import TrafficSignalDisplay from '../components/TrafficSignalDisplay'
import MetricsPanel from '../components/MetricsPanel'

const Simulation = () => {
  const [intersections, setIntersections] = useState<Intersection[]>([])
  const [scenarios, setScenarios] = useState<Scenario[]>([])
  const [selectedIntersection, setSelectedIntersection] = useState<number | null>(null)
  const [selectedScenario, setSelectedScenario] = useState<number | null>(null)
  const [controlType, setControlType] = useState<'fixed' | 'adaptive'>('adaptive')
  const [duration, setDuration] = useState(300)
  const [simulation, setSimulation] = useState<SimulationType | null>(null)
  const [metrics, setMetrics] = useState<TrafficMetrics | null>(null)
  const [ws, setWs] = useState<WebSocket | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadData()
  }, [])

  useEffect(() => {
    if (simulation && simulation.status === 'running') {
      connectWebSocket(simulation.id)
    }
    return () => {
      if (ws) {
        ws.close()
      }
    }
  }, [simulation])

  const loadData = async () => {
    try {
      const [intersectionsRes, scenariosRes] = await Promise.all([
        intersectionsAPI.list(),
        scenariosAPI.list(true)
      ])
      setIntersections(intersectionsRes.data)
      setScenarios(scenariosRes.data)
      
      // Set defaults
      if (intersectionsRes.data.length > 0) {
        setSelectedIntersection(intersectionsRes.data[0].id)
      }
      if (scenariosRes.data.length > 0) {
        setSelectedScenario(scenariosRes.data[1].id) // Default to Moderate Traffic
      }
    } catch (error) {
      console.error('Error loading data:', error)
    } finally {
      setLoading(false)
    }
  }

  const connectWebSocket = (simId: number) => {
    const websocket = createWebSocket(simId)
    
    websocket.onmessage = (event) => {
      const data = JSON.parse(event.data)
      setMetrics(data)
    }
    
    websocket.onerror = (error) => {
      console.error('WebSocket error:', error)
    }
    
    websocket.onclose = () => {
      console.log('WebSocket closed')
    }
    
    setWs(websocket)
  }

  const handleCreateSimulation = async () => {
    if (!selectedIntersection || !selectedScenario) {
      alert('Please select intersection and scenario')
      return
    }

    try {
      const response = await simulationsAPI.create({
        intersection_id: selectedIntersection,
        scenario_id: selectedScenario,
        control_type: controlType,
        mode: 'simulation',
        duration_seconds: duration
      })
      setSimulation(response.data)
    } catch (error) {
      console.error('Error creating simulation:', error)
      alert('Failed to create simulation')
    }
  }

  const handleStart = async () => {
    if (!simulation) {
      await handleCreateSimulation()
      return
    }

    try {
      await simulationsAPI.start(simulation.id, 1.0)
      setSimulation({ ...simulation, status: 'running' })
    } catch (error) {
      console.error('Error starting simulation:', error)
      alert('Failed to start simulation')
    }
  }

  const handlePause = async () => {
    if (!simulation) return

    try {
      await simulationsAPI.pause(simulation.id)
      setSimulation({ ...simulation, status: 'paused' })
    } catch (error) {
      console.error('Error pausing simulation:', error)
    }
  }

  const handleReset = async () => {
    if (!simulation) return

    try {
      await simulationsAPI.reset(simulation.id)
      setSimulation(null)
      setMetrics(null)
      if (ws) {
        ws.close()
        setWs(null)
      }
    } catch (error) {
      console.error('Error resetting simulation:', error)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-slate-400">Loading simulation...</p>
        </div>
      </div>
    )
  }

  const selectedIntersectionData = intersections.find(i => i.id === selectedIntersection)
  const selectedScenarioData = scenarios.find(s => s.id === selectedScenario)

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">Traffic Simulation</h2>
          <p className="text-slate-400 mt-1">Configure and run traffic control simulations</p>
        </div>
        <div className="flex items-center gap-3">
          {simulation && (
            <>
              <button
                onClick={simulation.status === 'running' ? handlePause : handleStart}
                className="px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white rounded-lg transition-colors flex items-center gap-2"
              >
                {simulation.status === 'running' ? (
                  <>
                    <Pause className="w-4 h-4" />
                    Pause
                  </>
                ) : (
                  <>
                    <Play className="w-4 h-4" />
                    {simulation.status === 'paused' ? 'Resume' : 'Start'}
                  </>
                )}
              </button>
              <button
                onClick={handleReset}
                className="px-4 py-2 bg-slate-700 hover:bg-slate-600 text-white rounded-lg transition-colors flex items-center gap-2"
              >
                <RotateCcw className="w-4 h-4" />
                Reset
              </button>
            </>
          )}
        </div>
      </div>

      {/* Configuration Panel */}
      {!simulation && (
        <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
          <div className="flex items-center gap-2 mb-6">
            <Settings className="w-5 h-5 text-primary-400" />
            <h3 className="text-lg font-semibold text-white">Simulation Configuration</h3>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Intersection Location
              </label>
              <select
                value={selectedIntersection || ''}
                onChange={(e) => setSelectedIntersection(Number(e.target.value))}
                className="w-full px-4 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:outline-none focus:border-primary-500"
              >
                {intersections.map((intersection) => (
                  <option key={intersection.id} value={intersection.id}>
                    {intersection.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Traffic Scenario
              </label>
              <select
                value={selectedScenario || ''}
                onChange={(e) => setSelectedScenario(Number(e.target.value))}
                className="w-full px-4 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:outline-none focus:border-primary-500"
              >
                {scenarios.map((scenario) => (
                  <option key={scenario.id} value={scenario.id}>
                    {scenario.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Control Type
              </label>
              <select
                value={controlType}
                onChange={(e) => setControlType(e.target.value as 'fixed' | 'adaptive')}
                className="w-full px-4 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:outline-none focus:border-primary-500"
              >
                <option value="adaptive">Adaptive Control</option>
                <option value="fixed">Fixed-Time Control</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Duration (seconds)
              </label>
              <input
                type="number"
                value={duration}
                onChange={(e) => setDuration(Number(e.target.value))}
                min="60"
                max="3600"
                className="w-full px-4 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:outline-none focus:border-primary-500"
              />
            </div>
          </div>

          {selectedScenarioData && (
            <div className="mt-6 p-4 bg-slate-700/50 rounded-lg">
              <h4 className="text-sm font-medium text-white mb-2">Scenario Details</h4>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                <div>
                  <span className="text-slate-400">Density: </span>
                  <span className="text-white font-medium">{selectedScenarioData.density_level}</span>
                </div>
                <div>
                  <span className="text-slate-400">Initial Vehicles: </span>
                  <span className="text-white font-medium">{selectedScenarioData.initial_vehicle_count}</span>
                </div>
                <div>
                  <span className="text-slate-400">Arrival Rate: </span>
                  <span className="text-white font-medium">{selectedScenarioData.vehicle_arrival_rate}/min</span>
                </div>
                <div>
                  <span className="text-slate-400">Lane Occupancy: </span>
                  <span className="text-white font-medium">{selectedScenarioData.lane_occupancy}%</span>
                </div>
              </div>
            </div>
          )}

          <button
            onClick={handleStart}
            className="mt-6 w-full px-6 py-3 bg-primary-600 hover:bg-primary-700 text-white font-medium rounded-lg transition-colors flex items-center justify-center gap-2"
          >
            <Play className="w-5 h-5" />
            Start Simulation
          </button>
        </div>
      )}

      {/* Simulation View */}
      {simulation && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Main Simulation Area */}
          <div className="lg:col-span-2 space-y-6">
            <TrafficSimulationCanvas metrics={metrics} intersection={selectedIntersectionData} />
            <MetricsPanel metrics={metrics} />
          </div>

          {/* Traffic Signals */}
          <div>
            <TrafficSignalDisplay metrics={metrics} />
          </div>
        </div>
      )}
    </div>
  )
}

export default Simulation
