import { useEffect, useState } from 'react'
import { FileText, TrendingDown, TrendingUp, Clock, Car, Activity } from 'lucide-react'
import { simulationsAPI, analyticsAPI } from '../services/api'
import type { Simulation, AnalyticsSummary } from '../types'

const badge = (status: string) => {
  const map: Record<string, string> = {
    completed: 'bg-green-500/15 text-green-400',
    running:   'bg-blue-500/15 text-blue-400',
    failed:    'bg-red-500/15 text-red-400',
    created:   'bg-slate-500/15 text-slate-400',
    paused:    'bg-yellow-500/15 text-yellow-400',
  }
  return map[status] ?? 'bg-slate-500/15 text-slate-400'
}

const Reports = () => {
  const [simulations, setSimulations] = useState<Simulation[]>([])
  const [summary, setSummary] = useState<AnalyticsSummary | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    void Promise.all([
      simulationsAPI.list().then(r => setSimulations(r.data)),
      analyticsAPI.summary().then(r => setSummary(r.data)),
    ]).finally(() => setLoading(false))
  }, [])

  if (loading) return (
    <div className="flex items-center justify-center h-64">
      <Activity className="w-6 h-6 animate-pulse text-indigo-400" />
    </div>
  )

  return (
    <div className="p-6 space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Reports</h2>
        <p className="text-slate-400 mt-1">Simulation run history and traffic performance summary</p>
      </div>

      {/* Summary cards */}
      {summary && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            { label: 'Total runs',       value: summary.total_simulations, icon: FileText,     color: 'text-indigo-400' },
            { label: 'Total vehicles',   value: summary.total_vehicles,    icon: Car,          color: 'text-blue-400' },
            { label: 'Avg waiting time', value: `${summary.avg_waiting_time.toFixed(1)}s`, icon: Clock, color: 'text-amber-400' },
            { label: 'Avg flow rate',    value: `${summary.avg_flow_rate.toFixed(1)}/min`, icon: TrendingUp, color: 'text-green-400' },
          ].map(card => {
            const Icon = card.icon
            return (
              <div key={card.label} className="bg-[#111827] border border-slate-800 rounded-xl p-5">
                <Icon className={`w-5 h-5 ${card.color} mb-3`} />
                <p className="text-2xl font-bold text-white">{card.value}</p>
                <p className="text-xs text-slate-500 mt-1">{card.label}</p>
              </div>
            )
          })}
        </div>
      )}

      {/* Simulation history */}
      <div className="bg-[#111827] border border-slate-800 rounded-xl overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-800">
          <h3 className="text-sm font-semibold text-white">Simulation History</h3>
          <p className="text-xs text-slate-500 mt-0.5">{simulations.length} total runs</p>
        </div>

        {simulations.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 text-slate-600">
            <FileText className="w-10 h-10 mb-3" />
            <p className="text-sm">No simulations recorded yet.</p>
          </div>
        ) : (
          <div className="divide-y divide-slate-800">
            {simulations.map(sim => (
              <div key={sim.id} className="px-5 py-4 flex items-center justify-between gap-4 hover:bg-slate-800/30 transition-colors">
                <div className="flex items-center gap-4 min-w-0">
                  <div className="w-8 h-8 rounded-lg bg-slate-800 flex items-center justify-center shrink-0 text-xs font-bold text-slate-400">
                    #{sim.id}
                  </div>
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-sm font-medium text-white">Simulation #{sim.id}</span>
                      <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${badge(sim.status)}`}>
                        {sim.status}
                      </span>
                      <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-indigo-500/15 text-indigo-400">
                        {sim.control_type}
                      </span>
                    </div>
                    <div className="flex items-center gap-4 mt-1 text-xs text-slate-500">
                      <span>{sim.total_vehicles} vehicles</span>
                      <span>Avg wait: {sim.avg_waiting_time.toFixed(1)}s</span>
                      <span>Queue: {sim.avg_queue_length.toFixed(1)}</span>
                      <span>{sim.duration_seconds.toFixed(0)}s duration</span>
                    </div>
                  </div>
                </div>
                <div className="shrink-0">
                  {sim.avg_waiting_time < 30 ? (
                    <TrendingDown className="w-4 h-4 text-green-400" />
                  ) : (
                    <TrendingUp className="w-4 h-4 text-red-400" />
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

export default Reports
