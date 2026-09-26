import { useEffect, useRef } from 'react'
import type { TrafficMetrics, Intersection } from '../types'

interface Props {
  metrics: TrafficMetrics | null
  intersection: Intersection | undefined
}

const TrafficSimulationCanvas = ({ metrics, intersection }: Props) => {
  const canvasRef = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    if (!canvasRef.current || !metrics) return

    const canvas = canvasRef.current
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    // Clear canvas
    ctx.fillStyle = '#1e293b'
    ctx.fillRect(0, 0, canvas.width, canvas.height)

    // Draw intersection
    drawIntersection(ctx, canvas.width, canvas.height)

    // Draw vehicles
    drawVehicles(ctx, metrics, canvas.width, canvas.height)

    // Draw traffic signals
    drawTrafficSignals(ctx, metrics, canvas.width, canvas.height)
  }, [metrics])

  const drawIntersection = (ctx: CanvasRenderingContext2D, width: number, height: number) => {
    const centerX = width / 2
    const centerY = height / 2
    const roadWidth = 80

    // Draw roads
    ctx.fillStyle = '#475569'
    
    // Vertical road (North-South)
    ctx.fillRect(centerX - roadWidth / 2, 0, roadWidth, height)
    
    // Horizontal road (East-West)
    ctx.fillRect(0, centerY - roadWidth / 2, width, roadWidth)

    // Draw lane markers
    ctx.strokeStyle = '#94a3b8'
    ctx.lineWidth = 2
    ctx.setLineDash([10, 10])

    // Vertical center line
    ctx.beginPath()
    ctx.moveTo(centerX, 0)
    ctx.lineTo(centerX, centerY - roadWidth / 2)
    ctx.moveTo(centerX, centerY + roadWidth / 2)
    ctx.lineTo(centerX, height)
    ctx.stroke()

    // Horizontal center line
    ctx.beginPath()
    ctx.moveTo(0, centerY)
    ctx.lineTo(centerX - roadWidth / 2, centerY)
    ctx.moveTo(centerX + roadWidth / 2, centerY)
    ctx.lineTo(width, centerY)
    ctx.stroke()

    ctx.setLineDash([])

    // Draw intersection box
    ctx.fillStyle = '#334155'
    ctx.fillRect(centerX - roadWidth / 2, centerY - roadWidth / 2, roadWidth, roadWidth)
  }

  const drawVehicles = (ctx: CanvasRenderingContext2D, metrics: TrafficMetrics, width: number, height: number) => {
    const centerX = width / 2
    const centerY = height / 2
    const vehicleSize = 20
    const spacing = 30

    // Draw North-South vehicles
    for (let i = 0; i < Math.min(metrics.vehicle_count_ns, 10); i++) {
      const x = centerX - 15
      const y = centerY - 100 - (i * spacing)
      
      ctx.fillStyle = metrics.current_signal_ns === 'GREEN' ? '#10b981' : 
                      metrics.current_signal_ns === 'YELLOW' ? '#f59e0b' : '#ef4444'
      ctx.fillRect(x, y, vehicleSize, vehicleSize)
      
      ctx.strokeStyle = '#1e293b'
      ctx.lineWidth = 2
      ctx.strokeRect(x, y, vehicleSize, vehicleSize)
    }

    // Draw East-West vehicles
    for (let i = 0; i < Math.min(metrics.vehicle_count_ew, 10); i++) {
      const x = centerX + 100 + (i * spacing)
      const y = centerY - 15
      
      ctx.fillStyle = metrics.current_signal_ew === 'GREEN' ? '#10b981' : 
                      metrics.current_signal_ew === 'YELLOW' ? '#f59e0b' : '#ef4444'
      ctx.fillRect(x, y, vehicleSize, vehicleSize)
      
      ctx.strokeStyle = '#1e293b'
      ctx.lineWidth = 2
      ctx.strokeRect(x, y, vehicleSize, vehicleSize)
    }
  }

  const drawTrafficSignals = (ctx: CanvasRenderingContext2D, metrics: TrafficMetrics, width: number, height: number) => {
    const centerX = width / 2
    const centerY = height / 2
    const signalRadius = 8

    // North signal
    drawSignal(ctx, centerX - 50, centerY - 100, signalRadius, metrics.current_signal_ns)
    
    // South signal
    drawSignal(ctx, centerX + 50, centerY + 100, signalRadius, metrics.current_signal_ns)
    
    // East signal
    drawSignal(ctx, centerX + 100, centerY - 50, signalRadius, metrics.current_signal_ew)
    
    // West signal
    drawSignal(ctx, centerX - 100, centerY + 50, signalRadius, metrics.current_signal_ew)
  }

  const drawSignal = (ctx: CanvasRenderingContext2D, x: number, y: number, radius: number, state: string) => {
    // Signal background
    ctx.fillStyle = '#1e293b'
    ctx.fillRect(x - 12, y - 12, 24, 24)
    
    // Signal light
    ctx.beginPath()
    ctx.arc(x, y, radius, 0, Math.PI * 2)
    
    switch (state) {
      case 'GREEN':
        ctx.fillStyle = '#10b981'
        break
      case 'YELLOW':
        ctx.fillStyle = '#f59e0b'
        break
      case 'RED':
        ctx.fillStyle = '#ef4444'
        break
      default:
        ctx.fillStyle = '#64748b'
    }
    
    ctx.fill()
    
    // Add glow effect for active signal
    if (state !== 'RED') {
      ctx.shadowBlur = 10
      ctx.shadowColor = ctx.fillStyle
      ctx.fill()
      ctx.shadowBlur = 0
    }
  }

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg overflow-hidden">
      <div className="p-4 border-b border-slate-700 flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold text-white">Traffic Simulation</h3>
          <p className="text-sm text-slate-400 mt-1">
            {intersection?.name || 'Intersection'}
          </p>
        </div>
        {metrics && (
          <div className="text-right">
            <div className="text-2xl font-bold text-white">
              {Math.floor(metrics.elapsed_time)}s
            </div>
            <div className="text-xs text-slate-400">Elapsed Time</div>
          </div>
        )}
      </div>
      <div className="p-6 flex items-center justify-center">
        <canvas
          ref={canvasRef}
          width={800}
          height={600}
          className="border border-slate-700 rounded-lg"
        />
      </div>
    </div>
  )
}

export default TrafficSimulationCanvas
