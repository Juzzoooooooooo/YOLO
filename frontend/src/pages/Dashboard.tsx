import { useEffect, useState } from 'react'
import { Activity, Car, Truck, Bike } from 'lucide-react'
import { analyticsAPI, detectionAPI } from '../services/api'
import type { AnalyticsSummary, ManagedCameraStatus } from '../types'

const Dashboard = () => {
  const [summary, setSummary] = useState<AnalyticsSummary | null>(null)
  const [cameras, setCameras] = useState<ManagedCameraStatus[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    void loadAll()
    const interval = window.setInterval(() => void loadCameras(), 3000)
    return () => window.clearInterval(interval)
  }, [])

  const loadAll = async () => {
    try {
      await Promise.all([loadSummary(), loadCameras()])
    } finally {
      setLoading(false)
    }
  }

  const loadSummary = async () => {
    try {
      const res = await analyticsAPI.summary()
      setSummary(res.data)
    } catch {
      // silent
    }
  }

  const loadCameras = async () => {
    try {
      const res = await detectionAPI.status()
      setCameras(res.data.cameras)
    } catch {
      // silent
    }
  }

  // Tally vehicle categories across all active cameras
  const totalVehicles = cameras.reduce((sum, c) => sum + c.vehicle_count, 0)
  const activeCameras = cameras.filter(c => c.status === 'running').length

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-slate-400">Loading dashboard...</p>
        </div>
      </div>
    )
  }

  const stats = [
    {
      name: 'Active Cameras',
      value: `${activeCameras}/8`,
      icon: Activity,
      iconBg: 'bg-indigo-500/20',
      iconColor: 'text-indigo-400',
    },
    {
      name: 'Vehicles Detected',
      value: totalVehicles,
      icon: Car,
      iconBg: 'bg-green-500/20',
      iconColor: 'text-green-400',
    },
    {
      name: 'Total Measurements',
      value: summary?.total_vehicles ?? '—',
      icon: Truck,
      iconBg: 'bg-yellow-500/20',
      iconColor: 'text-yellow-400',
    },
    {
      name: 'Avg Wait Time',
      value: summary ? `${summary.avg_waiting_time.toFixed(1)}s` : '—',
      icon: Bike,
      iconBg: 'bg-purple-500/20',
      iconColor: 'text-purple-400',
    },
  ]

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-white">Operations Dashboard</h2>
        <p className="text-slate-400 mt-1">YOLO vehicle detection — Municipality of Boac</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {stats.map((stat) => {
          const Icon = stat.icon
          return (
            <div key={stat.name} className="bg-slate-800 border border-slate-700 rounded-lg p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-slate-400">{stat.name}</p>
                  <p className="text-3xl font-bold text-white mt-2">{stat.value}</p>
                </div>
                <div className={`p-3 rounded-lg ${stat.iconBg}`}>
                  <Icon className={`w-6 h-6 ${stat.iconColor}`} />
                </div>
              </div>
            </div>
          )
        })}
      </div>

      {/* Per-camera vehicle count table */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg">
        <div className="p-4 border-b border-slate-700 flex items-center justify-between">
          <h3 className="text-base font-semibold text-white">Camera Detection Status</h3>
          <span className="text-xs text-slate-400">Auto-refreshes every 3 s</span>
        </div>
        {cameras.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-12 text-slate-600">
            <Activity className="h-10 w-10 mb-3" />
            <p className="text-sm">No cameras running</p>
          </div>
        ) : (
          <div className="divide-y divide-slate-700">
            {[...cameras]
              .sort((a, b) => a.camera_index - b.camera_index)
              .map((cam) => (
                <div key={cam.camera_index} className="flex items-center justify-between px-4 py-3">
                  <div className="flex items-center gap-3">
                    <span className={`h-2 w-2 rounded-full ${cam.status === 'running' ? 'bg-green-400 animate-pulse' : 'bg-slate-500'}`} />
                    <div>
                      <p className="text-sm font-medium text-white">
                        {cam.label ? cam.label : `Camera ${cam.camera_index}`}
                      </p>
                      <p className="text-xs text-slate-400">Index {cam.camera_index} · Lane {cam.lane_id} · {cam.mode} detection</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-lg font-bold text-white">{cam.vehicle_count}</span>
                    <span className="text-xs text-slate-400">vehicles</span>
                  </div>
                </div>
              ))}
          </div>
        )}
      </div>

      {/* Quick Actions */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg">
        <div className="p-4 border-b border-slate-700">
          <h3 className="text-base font-semibold text-white">Quick Actions</h3>
        </div>
        <div className="p-4 flex flex-wrap gap-3">
          <a href="/analytics" className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white text-sm rounded-lg transition-colors font-medium">
            View Analytics
          </a>
          <a href="/reports" className="px-4 py-2 bg-slate-700 hover:bg-slate-600 text-white text-sm rounded-lg transition-colors font-medium">
            View Reports
          </a>
          <a href="/settings" className="px-4 py-2 bg-slate-700 hover:bg-slate-600 text-white text-sm rounded-lg transition-colors font-medium">
            Settings
          </a>
        </div>
      </div>
    </div>
  )
}

export default Dashboard
