import { Car, Clock, TrendingUp, AlertCircle } from 'lucide-react'
import type { TrafficMetrics } from '../types'

interface Props {
  metrics: TrafficMetrics | null
}

const MetricsPanel = ({ metrics }: Props) => {
  if (!metrics) {
    return null
  }

  const metricsData = [
    {
      label: 'Total Vehicles',
      value: metrics.vehicle_count,
      icon: Car,
      color: 'text-blue-400'
    },
    {
      label: 'Avg Waiting Time',
      value: `${metrics.avg_waiting_time.toFixed(1)}s`,
      icon: Clock,
      color: 'text-yellow-400'
    },
    {
      label: 'Traffic Flow Rate',
      value: `${metrics.traffic_flow_rate.toFixed(1)}/min`,
      icon: TrendingUp,
      color: 'text-green-400'
    },
    {
      label: 'Lane Occupancy',
      value: `${metrics.lane_occupancy.toFixed(0)}%`,
      icon: AlertCircle,
      color: 'text-purple-400'
    }
  ]

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
      <h3 className="text-lg font-semibold text-white mb-4">Real-Time Metrics</h3>
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {metricsData.map((metric) => {
          const Icon = metric.icon
          return (
            <div key={metric.label} className="bg-slate-700/50 rounded-lg p-4">
              <div className="flex items-center gap-2 mb-2">
                <Icon className={`w-4 h-4 ${metric.color}`} />
                <span className="text-xs text-slate-400">{metric.label}</span>
              </div>
              <div className="text-2xl font-bold text-white">{metric.value}</div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

export default MetricsPanel
