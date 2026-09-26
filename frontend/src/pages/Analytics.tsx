import { useEffect, useState } from 'react'
import { TrendingUp, TrendingDown } from 'lucide-react'
import { analyticsAPI } from '../services/api'
import type { ComparisonData } from '../types'

const Analytics = () => {
  const [comparison, setComparison] = useState<ComparisonData | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadComparison()
  }, [])

  const loadComparison = async () => {
    try {
      const response = await analyticsAPI.comparison()
      setComparison(response.data)
    } catch (error) {
      console.error('Error loading comparison:', error)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-slate-400">Loading analytics...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="p-6 space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Traffic Analytics</h2>
        <p className="text-slate-400 mt-1">Compare fixed-time vs adaptive traffic control performance</p>
      </div>

      {comparison && comparison.fixed && comparison.adaptive ? (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Fixed Control */}
            <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
              <h3 className="text-lg font-semibold text-white mb-4">Fixed-Time Control</h3>
              <div className="space-y-4">
                <div className="flex justify-between items-center">
                  <span className="text-slate-400">Avg Waiting Time</span>
                  <span className="text-2xl font-bold text-white">{comparison.fixed.avg_waiting_time.toFixed(1)}s</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-slate-400">Avg Throughput</span>
                  <span className="text-2xl font-bold text-white">{comparison.fixed.avg_throughput.toFixed(0)}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-slate-400">Avg Queue Length</span>
                  <span className="text-2xl font-bold text-white">{comparison.fixed.avg_queue_length.toFixed(1)}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-slate-400">Sample Size</span>
                  <span className="text-sm text-slate-500">{comparison.fixed.sample_size} simulations</span>
                </div>
              </div>
            </div>

            {/* Adaptive Control */}
            <div className="bg-slate-800 border border-primary-500/50 rounded-lg p-6">
              <h3 className="text-lg font-semibold text-white mb-4">Adaptive Control</h3>
              <div className="space-y-4">
                <div className="flex justify-between items-center">
                  <span className="text-slate-400">Avg Waiting Time</span>
                  <span className="text-2xl font-bold text-green-400">{comparison.adaptive.avg_waiting_time.toFixed(1)}s</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-slate-400">Avg Throughput</span>
                  <span className="text-2xl font-bold text-green-400">{comparison.adaptive.avg_throughput.toFixed(0)}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-slate-400">Avg Queue Length</span>
                  <span className="text-2xl font-bold text-green-400">{comparison.adaptive.avg_queue_length.toFixed(1)}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-slate-400">Sample Size</span>
                  <span className="text-sm text-slate-500">{comparison.adaptive.sample_size} simulations</span>
                </div>
              </div>
            </div>
          </div>

          {/* Improvements */}
          <div className="bg-gradient-to-r from-green-500/10 to-blue-500/10 border border-green-500/30 rounded-lg p-6">
            <h3 className="text-lg font-semibold text-white mb-4">Performance Improvement with Adaptive Control</h3>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
              <div className="text-center">
                <div className="flex items-center justify-center gap-2 mb-2">
                  {comparison.improvement.waiting_time > 0 ? (
                    <TrendingDown className="w-5 h-5 text-green-400" />
                  ) : (
                    <TrendingUp className="w-5 h-5 text-red-400" />
                  )}
                  <span className={`text-3xl font-bold ${comparison.improvement.waiting_time > 0 ? 'text-green-400' : 'text-red-400'}`}>
                    {Math.abs(comparison.improvement.waiting_time).toFixed(1)}%
                  </span>
                </div>
                <p className="text-sm text-slate-400">Waiting Time</p>
              </div>
              <div className="text-center">
                <div className="flex items-center justify-center gap-2 mb-2">
                  {comparison.improvement.throughput > 0 ? (
                    <TrendingUp className="w-5 h-5 text-green-400" />
                  ) : (
                    <TrendingDown className="w-5 h-5 text-red-400" />
                  )}
                  <span className={`text-3xl font-bold ${comparison.improvement.throughput > 0 ? 'text-green-400' : 'text-red-400'}`}>
                    {Math.abs(comparison.improvement.throughput).toFixed(1)}%
                  </span>
                </div>
                <p className="text-sm text-slate-400">Throughput</p>
              </div>
              <div className="text-center">
                <div className="flex items-center justify-center gap-2 mb-2">
                  {comparison.improvement.queue_length > 0 ? (
                    <TrendingDown className="w-5 h-5 text-green-400" />
                  ) : (
                    <TrendingUp className="w-5 h-5 text-red-400" />
                  )}
                  <span className={`text-3xl font-bold ${comparison.improvement.queue_length > 0 ? 'text-green-400' : 'text-red-400'}`}>
                    {Math.abs(comparison.improvement.queue_length).toFixed(1)}%
                  </span>
                </div>
                <p className="text-sm text-slate-400">Queue Length</p>
              </div>
              <div className="text-center">
                <div className="flex items-center justify-center gap-2 mb-2">
                  {comparison.improvement.flow_rate > 0 ? (
                    <TrendingUp className="w-5 h-5 text-green-400" />
                  ) : (
                    <TrendingDown className="w-5 h-5 text-red-400" />
                  )}
                  <span className={`text-3xl font-bold ${comparison.improvement.flow_rate > 0 ? 'text-green-400' : 'text-red-400'}`}>
                    {Math.abs(comparison.improvement.flow_rate).toFixed(1)}%
                  </span>
                </div>
                <p className="text-sm text-slate-400">Flow Rate</p>
              </div>
            </div>
          </div>
        </>
      ) : (
        <div className="bg-slate-800 border border-slate-700 rounded-lg p-12 text-center">
          <p className="text-slate-400">
            Insufficient data for comparison. Run simulations with both fixed and adaptive control to see comparison.
          </p>
        </div>
      )}
    </div>
  )
}

export default Analytics
