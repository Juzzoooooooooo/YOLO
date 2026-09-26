import { Circle } from 'lucide-react'
import type { TrafficMetrics } from '../types'

interface Props {
  metrics: TrafficMetrics | null
}

const TrafficSignalDisplay = ({ metrics }: Props) => {
  if (!metrics) {
    return (
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
        <h3 className="text-lg font-semibold text-white mb-4">Traffic Signals</h3>
        <p className="text-slate-400 text-center py-8">No active simulation</p>
      </div>
    )
  }

  const SignalLight = ({ color, active }: { color: string; active: boolean }) => (
    <div className={`w-16 h-16 rounded-full flex items-center justify-center ${
      active ? `bg-${color}-500` : 'bg-slate-700'
    } ${active ? 'shadow-lg' : ''}`}>
      <Circle className={`w-10 h-10 ${active ? `text-${color}-100` : 'text-slate-600'}`} fill="currentColor" />
    </div>
  )

  return (
    <div className="space-y-6">
      {/* North/South Signal */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-white">North / South</h3>
          <span className={`px-3 py-1 rounded-full text-sm font-medium ${
            metrics.current_signal_ns === 'GREEN' ? 'bg-green-500/20 text-green-400' :
            metrics.current_signal_ns === 'YELLOW' ? 'bg-yellow-500/20 text-yellow-400' :
            'bg-red-500/20 text-red-400'
          }`}>
            {metrics.current_signal_ns}
          </span>
        </div>

        <div className="flex justify-center gap-4 mb-6">
          <SignalLight color="red" active={metrics.current_signal_ns === 'RED'} />
          <SignalLight color="yellow" active={metrics.current_signal_ns === 'YELLOW'} />
          <SignalLight color="green" active={metrics.current_signal_ns === 'GREEN'} />
        </div>

        <div className="space-y-3 text-sm">
          <div className="flex justify-between">
            <span className="text-slate-400">Vehicles</span>
            <span className="text-white font-medium">{metrics.vehicle_count_ns}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-400">Remaining Time</span>
            <span className="text-white font-medium">{Math.ceil(metrics.signal_remaining_time)}s</span>
          </div>
        </div>
      </div>

      {/* East/West Signal */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-white">East / West</h3>
          <span className={`px-3 py-1 rounded-full text-sm font-medium ${
            metrics.current_signal_ew === 'GREEN' ? 'bg-green-500/20 text-green-400' :
            metrics.current_signal_ew === 'YELLOW' ? 'bg-yellow-500/20 text-yellow-400' :
            'bg-red-500/20 text-red-400'
          }`}>
            {metrics.current_signal_ew}
          </span>
        </div>

        <div className="flex justify-center gap-4 mb-6">
          <SignalLight color="red" active={metrics.current_signal_ew === 'RED'} />
          <SignalLight color="yellow" active={metrics.current_signal_ew === 'YELLOW'} />
          <SignalLight color="green" active={metrics.current_signal_ew === 'GREEN'} />
        </div>

        <div className="space-y-3 text-sm">
          <div className="flex justify-between">
            <span className="text-slate-400">Vehicles</span>
            <span className="text-white font-medium">{metrics.vehicle_count_ew}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-400">Remaining Time</span>
            <span className="text-white font-medium">{Math.ceil(metrics.signal_remaining_time)}s</span>
          </div>
        </div>
      </div>

      {/* Overall Status */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
        <h3 className="text-lg font-semibold text-white mb-4">Overall Status</h3>
        <div className="space-y-3 text-sm">
          <div className="flex justify-between">
            <span className="text-slate-400">Traffic Density</span>
            <span className={`font-medium ${
              metrics.traffic_density === 'VERY_HIGH' ? 'text-red-400' :
              metrics.traffic_density === 'HIGH' ? 'text-orange-400' :
              metrics.traffic_density === 'MODERATE' ? 'text-yellow-400' :
              'text-green-400'
            }`}>
              {metrics.traffic_density}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-400">Congestion Level</span>
            <span className={`font-medium ${
              metrics.congestion_level === 'CRITICAL' || metrics.congestion_level === 'HIGH' ? 'text-red-400' :
              metrics.congestion_level === 'MODERATE' ? 'text-yellow-400' :
              'text-green-400'
            }`}>
              {metrics.congestion_level}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-400">Queue Length</span>
            <span className="text-white font-medium">{metrics.queue_length}</span>
          </div>
        </div>
      </div>
    </div>
  )
}

export default TrafficSignalDisplay
