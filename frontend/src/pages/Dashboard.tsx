import { useEffect, useState } from 'react'
import { Activity, AlertTriangle, Camera, Cpu, Navigation, Radio } from 'lucide-react'
import { simulationsAPI, analyticsAPI, hardwareAPI, detectionAPI, createCameraWebSocket } from '../services/api'
import type { Simulation, AnalyticsSummary, ManagedCameraStatus } from '../types'
import { defaultHardwareStatus } from '../data/hardwareProfile'

// ---------------------------------------------------------------------------
// Compact live camera tile (dashboard only — no stop button)
// ---------------------------------------------------------------------------
const CameraTile = ({ camera }: { camera: ManagedCameraStatus }) => {
  const [frame, setFrame] = useState<string | null>(null)
  const [count, setCount] = useState(camera.vehicle_count)
  const [live, setLive] = useState(false)

  useEffect(() => {
    const socket = createCameraWebSocket(camera.camera_index)
    socket.onopen = () => setLive(true)
    socket.onmessage = (event) => {
      const msg = JSON.parse(event.data as string)
      if (msg.frame) setFrame(`data:image/jpeg;base64,${msg.frame}`)
      if (typeof msg.vehicle_count === 'number') setCount(msg.vehicle_count)
    }
    socket.onerror = () => setLive(false)
    socket.onclose = () => setLive(false)
    return () => socket.close()
  }, [camera.camera_index])

  return (
    <div className="relative overflow-hidden rounded-lg bg-black aspect-video border border-slate-700">
      {frame ? (
        <img src={frame} alt={`cam${camera.camera_index}`} className="h-full w-full object-cover" />
      ) : (
        <div className="flex h-full items-center justify-center text-slate-600">
          <Camera className="h-6 w-6" />
        </div>
      )}

      {/* LIVE badge */}
      <div className={`absolute left-2 top-2 flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-bold text-white ${live ? 'bg-red-600' : 'bg-slate-700'}`}>
        <span className={`h-1.5 w-1.5 rounded-full ${live ? 'bg-white animate-pulse' : 'bg-slate-400'}`} />
        {live ? 'LIVE' : 'OFF'}
      </div>

      {/* Vehicle count */}
      <div className="absolute bottom-2 right-2 rounded bg-slate-950/80 px-2 py-1 text-xs text-white backdrop-blur">
        🚗 {count}
      </div>

      {/* Label */}
      <div className="absolute bottom-2 left-2 rounded bg-slate-950/80 px-2 py-1 text-xs text-slate-300 backdrop-blur max-w-[60%] truncate">
        {camera.label ?? `Cam ${camera.camera_index}`} · Lane {camera.lane_id}
      </div>
    </div>
  )
}

// ---------------------------------------------------------------------------
// Placeholder tile for cameras that are not yet active
// ---------------------------------------------------------------------------
const InactiveTile = ({ index }: { index: number }) => (
  <div className="relative overflow-hidden rounded-lg bg-slate-900 aspect-video border border-slate-700/50 flex flex-col items-center justify-center gap-1 text-slate-600">
    <Camera className="h-6 w-6" />
    <span className="text-xs">Camera {index}</span>
    <span className="text-xs">Not active</span>
  </div>
)

const Dashboard = () => {
  const [recentSimulations, setRecentSimulations] = useState<Simulation[]>([])
  const [summary, setSummary] = useState<AnalyticsSummary | null>(null)
  const [hardware, setHardware] = useState(defaultHardwareStatus)
  const [loading, setLoading] = useState(true)
  const [hardwareError, setHardwareError] = useState(false)
  const [cameras, setCameras] = useState<ManagedCameraStatus[]>([])

  useEffect(() => {
    void Promise.all([loadDashboardData(), loadHardwareStatus()])
    // Poll camera list every 3 s so the grid reflects start/stop changes
    void loadCameras()
    const interval = window.setInterval(() => void loadCameras(), 3000)
    return () => window.clearInterval(interval)
  }, [])

  const loadCameras = async () => {
    try {
      const res = await detectionAPI.status()
      setCameras(res.data.cameras)
    } catch {
      // silent — camera grid just stays as-is
    }
  }

  const loadHardwareStatus = async () => {
    try {
      const response = await hardwareAPI.status()
      setHardware(response.data)
      setHardwareError(false)
    } catch (error) {
      console.error('Error loading hardware status:', error)
      setHardwareError(true)
    }
  }

  const loadDashboardData = async () => {
    try {
      const [simsResponse, summaryResponse] = await Promise.all([
        simulationsAPI.list(),
        analyticsAPI.summary()
      ])
      setRecentSimulations(simsResponse.data.slice(0, 5))
      setSummary(summaryResponse.data)
    } catch (error) {
      console.error('Error loading dashboard data:', error)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-slate-400">Loading dashboard...</p>
        </div>
      </div>
    )
  }

  const stats = [
    {
      name: 'Sensor Channels',
      value: hardware.capacity.sensor_channels,
      icon: Radio,
      color: 'bg-blue-500/10 text-blue-400',
      iconBg: 'bg-blue-500/20'
    },
    {
      name: 'Traffic Lights',
      value: hardware.capacity.traffic_lights,
      icon: Activity,
      color: 'bg-green-500/10 text-green-400',
      iconBg: 'bg-green-500/20'
    },
    {
      name: 'Signal Outputs',
      value: `${hardware.capacity.signal_outputs_used}/${hardware.capacity.signal_outputs_available}`,
      icon: Cpu,
      color: 'bg-yellow-500/10 text-yellow-400',
      iconBg: 'bg-yellow-500/20'
    },
    {
      name: 'Powered USB Ports',
      value: hardware.capacity.usb_hub_ports,
      icon: Camera,
      color: 'bg-purple-500/10 text-purple-400',
      iconBg: 'bg-purple-500/20'
    },
  ]

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">Operations Dashboard</h2>
          <p className="text-slate-400 mt-1">Live traffic monitoring — Municipality of Boac</p>
        </div>
      </div>

      {/* Hardware status error banner */}
      {hardwareError && (
        <div className="flex items-center gap-3 px-4 py-3 bg-red-500/10 border border-red-500/30 rounded-lg text-sm text-red-400">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>Could not reach the backend. Make sure the FastAPI server is running on port 8000.</span>
        </div>
      )}

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {stats.map((stat) => {
          const Icon = stat.icon
          return (
            <div
              key={stat.name}
              className="bg-slate-800 border border-slate-700 rounded-lg p-6 hover:border-primary-500/50 transition-colors"
            >
              <div className="flex items-center justify-between">
                <div className="flex-1">
                  <p className="text-sm font-medium text-slate-400">{stat.name}</p>
                  <p className="text-3xl font-bold text-white mt-2">{stat.value}</p>
                </div>
                <div className={`p-3 rounded-lg ${stat.iconBg}`}>
                  <Icon className={`w-6 h-6 ${stat.color.split(' ')[1]}`} />
                </div>
              </div>
            </div>
          )
        })}
      </div>

      {/* 8-Camera Live Grid */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg">
        <div className="p-4 border-b border-slate-700 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Camera className="w-4 h-4 text-indigo-400" />
            <h3 className="text-base font-semibold text-white">Live Camera Feed</h3>
          </div>
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <span className="h-2 w-2 rounded-full bg-green-400 animate-pulse" />
            {cameras.filter(c => c.status === 'running').length}/8 active
          </div>
        </div>
        <div className="p-4 grid grid-cols-2 sm:grid-cols-4 gap-3">
          {Array.from({ length: 8 }, (_, i) => {
            const cam = cameras.find(c => c.camera_index === i)
            return cam
              ? <CameraTile key={i} camera={cam} />
              : <InactiveTile key={i} index={i} />
          })}
        </div>
      </div>

      {/* Main Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent Simulations */}
        <div className="lg:col-span-2">
          <div className="bg-slate-800 border border-slate-700 rounded-lg">
            <div className="p-6 border-b border-slate-700 flex items-center justify-between gap-4">
              <h3 className="text-lg font-semibold text-white">Recent Simulations</h3>
              <span className="text-xs text-slate-500">
                {summary?.total_simulations || 0} runs · {summary?.total_vehicles || 0} vehicles
              </span>
            </div>
            <div className="p-6">
              {recentSimulations.length === 0 ? (
                <div className="text-center py-12">
                  <Activity className="w-12 h-12 text-slate-600 mx-auto mb-4" />
                  <p className="text-slate-400">No simulations yet</p>
                  <a
                    href="/simulation"
                    className="inline-block mt-4 px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white rounded-lg transition-colors"
                  >
                    Start First Simulation
                  </a>
                </div>
              ) : (
                <div className="space-y-4">
                  {recentSimulations.map((sim) => (
                    <div
                      key={sim.id}
                      className="flex items-center justify-between p-4 bg-slate-700/50 rounded-lg hover:bg-slate-700 transition-colors"
                    >
                      <div className="flex-1">
                        <div className="flex items-center gap-3">
                          <span className="text-sm font-medium text-white">Simulation #{sim.id}</span>
                          <span className={`px-2 py-1 text-xs font-medium rounded ${
                            sim.status === 'completed' ? 'bg-green-500/20 text-green-400' :
                            sim.status === 'running' ? 'bg-blue-500/20 text-blue-400' :
                            sim.status === 'failed' ? 'bg-red-500/20 text-red-400' :
                            'bg-slate-500/20 text-slate-400'
                          }`}>
                            {sim.status}
                          </span>
                        </div>
                        <div className="flex items-center gap-4 mt-2 text-sm text-slate-400">
                          <span>Vehicles: {sim.total_vehicles}</span>
                          <span>Avg Wait: {sim.avg_waiting_time.toFixed(1)}s</span>
                          <span>{sim.control_type.toUpperCase()}</span>
                        </div>
                      </div>
                      <a
                        href={`/analytics?sim=${sim.id}`}
                        className="px-3 py-1.5 text-sm bg-primary-600 hover:bg-primary-700 text-white rounded transition-colors"
                      >
                        View
                      </a>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Quick Actions */}
        <div className="space-y-6">
          <div className="bg-slate-800 border border-slate-700 rounded-lg">
            <div className="p-6 border-b border-slate-700">
              <h3 className="text-lg font-semibold text-white">Quick Actions</h3>
            </div>
            <div className="p-6 space-y-3">
              <a
                href="/analytics"
                className="block w-full px-4 py-3 bg-primary-600 hover:bg-primary-700 text-white text-center rounded-lg transition-colors font-medium"
              >
                View Analytics
              </a>
              <a
                href="/reports"
                className="block w-full px-4 py-3 bg-slate-700 hover:bg-slate-600 text-white text-center rounded-lg transition-colors font-medium"
              >
                View Reports
              </a>
              <a
                href="/settings"
                className="block w-full px-4 py-3 bg-slate-700 hover:bg-slate-600 text-white text-center rounded-lg transition-colors font-medium"
              >
                Settings
              </a>
            </div>
          </div>

          {/* System Info */}
          <div className="bg-slate-800 border border-slate-700 rounded-lg">
            <div className="p-6 border-b border-slate-700">
              <h3 className="text-lg font-semibold text-white">System Info</h3>
            </div>
            <div className="p-6 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm text-slate-400">Mode</span>
                <span className="text-sm font-medium text-white capitalize">{hardware.mode}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm text-slate-400">Main Controller</span>
                <span className="text-sm font-medium text-white">Raspberry Pi 4</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm text-slate-400">Sensor Controller</span>
                <span className="text-sm font-medium text-white">Pico / Pico 2</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm text-slate-400">Hardware</span>
                <span className={`text-sm font-medium ${hardware.hardware_enabled ? 'text-green-400' : 'text-amber-400'}`}>
                  {hardware.hardware_enabled ? 'Connected' : 'Configured'}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

    </div>
  )
}

export default Dashboard
