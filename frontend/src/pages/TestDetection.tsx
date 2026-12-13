import { useCallback, useEffect, useRef, useState } from 'react'
import { Upload, RotateCcw, Car, Truck, Bike, Bus } from 'lucide-react'
import api from '../services/api'

interface DetectionResult {
  vehicle_count: number
  mode: string
  counts_by_category: Record<string, number>
  detections: Array<{ class: string; confidence: number; bbox: number[] }>
  annotated_image: string
}

const LOOP_DELAY_MS = 3000   // show result for 3 s then loop

const categoryIcons: Record<string, React.ReactNode> = {
  car:        <Car  className="w-4 h-4" />,
  truck:      <Truck className="w-4 h-4" />,
  bus:        <Bus  className="w-4 h-4" />,
  motorcycle: <Bike className="w-4 h-4" />,
  bicycle:    <Bike className="w-4 h-4" />,
}

const categoryColors: Record<string, string> = {
  car:        'bg-green-500/20 text-green-300 border-green-500/30',
  truck:      'bg-orange-500/20 text-orange-300 border-orange-500/30',
  bus:        'bg-pink-500/20 text-pink-300 border-pink-500/30',
  motorcycle: 'bg-cyan-500/20 text-cyan-300 border-cyan-500/30',
  bicycle:    'bg-yellow-500/20 text-yellow-300 border-yellow-500/30',
}

export default function TestDetection() {
  const [result, setResult] = useState<DetectionResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [looping, setLooping] = useState(false)
  const [countdown, setCountdown] = useState(0)

  // Store the last file so the loop can re-submit it
  const fileRef = useRef<File | null>(null)
  const loopTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const countdownRef = useRef<ReturnType<typeof setInterval> | null>(null)
  const loopingRef = useRef(false)

  const clearTimers = () => {
    if (loopTimerRef.current) clearTimeout(loopTimerRef.current)
    if (countdownRef.current) clearInterval(countdownRef.current)
  }

  const runDetection = useCallback(async (file: File) => {
    setLoading(true)
    setError(null)
    setCountdown(0)
    clearTimers()

    try {
      const form = new FormData()
      form.append('file', file)
      const res = await api.post<DetectionResult>('/api/detection/test-image', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setResult(res.data)

      // If loop is on, start the 3-second countdown then re-run
      if (loopingRef.current) {
        let secs = Math.ceil(LOOP_DELAY_MS / 1000)
        setCountdown(secs)
        countdownRef.current = setInterval(() => {
          secs -= 1
          setCountdown(secs)
          if (secs <= 0 && countdownRef.current) clearInterval(countdownRef.current)
        }, 1000)
        loopTimerRef.current = setTimeout(() => {
          if (loopingRef.current && fileRef.current) void runDetection(fileRef.current)
        }, LOOP_DELAY_MS)
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Detection failed'
      setError(msg)
    } finally {
      setLoading(false)
    }
  }, [])

  const handleFile = (file: File) => {
    fileRef.current = file
    void runDetection(file)
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    const file = e.dataTransfer.files[0]
    if (file) handleFile(file)
  }

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) handleFile(file)
    e.target.value = ''   // reset so same file can be re-uploaded
  }

  const toggleLoop = () => {
    const next = !looping
    loopingRef.current = next
    setLooping(next)
    if (!next) {
      clearTimers()
      setCountdown(0)
    } else if (fileRef.current && !loading) {
      // Start loop immediately if a file is already loaded
      void runDetection(fileRef.current)
    }
  }

  const reset = () => {
    clearTimers()
    loopingRef.current = false
    setLooping(false)
    setResult(null)
    setError(null)
    setCountdown(0)
    fileRef.current = null
  }

  // Cleanup on unmount
  useEffect(() => () => clearTimers(), [])

  return (
    <div className="p-6 space-y-6 max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">Test Detection</h2>
          <p className="text-slate-400 mt-1">Upload a photo — YOLO detects and tags vehicles, then loops every 3 s</p>
        </div>
        <div className="flex gap-2 mt-3 sm:mt-0">
          <button
            onClick={toggleLoop}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              looping
                ? 'bg-indigo-600 text-white hover:bg-indigo-700'
                : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
            }`}
          >
            <RotateCcw className={`w-4 h-4 ${looping ? 'animate-spin' : ''}`} />
            {looping ? `Loop ON${countdown > 0 ? ` · ${countdown}s` : ''}` : 'Loop OFF'}
          </button>
          {result && (
            <button
              onClick={reset}
              className="px-4 py-2 rounded-lg text-sm font-medium bg-slate-700 text-slate-300 hover:bg-slate-600 transition-colors"
            >
              Reset
            </button>
          )}
        </div>
      </div>

      {/* Upload zone */}
      {!result && !loading && (
        <label
          onDrop={handleDrop}
          onDragOver={(e) => e.preventDefault()}
          className="flex flex-col items-center justify-center w-full h-64 rounded-xl border-2 border-dashed border-slate-600 bg-slate-800/50 cursor-pointer hover:border-indigo-500 hover:bg-slate-800 transition-colors"
        >
          <Upload className="w-10 h-10 text-slate-500 mb-3" />
          <p className="text-slate-400 text-sm">Drag & drop or <span className="text-indigo-400 underline">browse</span></p>
          <p className="text-slate-600 text-xs mt-1">JPEG or PNG</p>
          <input type="file" accept="image/jpeg,image/png,image/jpg" onChange={handleInputChange} className="hidden" />
        </label>
      )}

      {/* Loading spinner */}
      {loading && (
        <div className="flex flex-col items-center justify-center h-64 rounded-xl border border-slate-700 bg-slate-800">
          <div className="w-12 h-12 border-4 border-indigo-500 border-t-transparent rounded-full animate-spin mb-4" />
          <p className="text-slate-400 text-sm">Running YOLO detection…</p>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="rounded-lg border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-300">
          {error}
        </div>
      )}

      {/* Result */}
      {result && !loading && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Annotated image */}
          <div className="lg:col-span-2 rounded-xl overflow-hidden border border-slate-700 bg-black">
            <img
              src={`data:image/jpeg;base64,${result.annotated_image}`}
              alt="YOLO detection result"
              className="w-full h-auto object-contain"
            />
            {looping && countdown > 0 && (
              <div className="p-2 text-center text-xs text-slate-500">
                Next scan in <span className="text-indigo-400 font-semibold">{countdown}s</span>…
              </div>
            )}
          </div>

          {/* Detection summary */}
          <div className="space-y-4">
            {/* Total */}
            <div className="rounded-xl border border-slate-700 bg-slate-800 p-5 text-center">
              <p className="text-xs text-slate-400 uppercase tracking-widest">Total Vehicles</p>
              <p className="text-5xl font-bold text-white mt-2">{result.vehicle_count}</p>
              <p className="text-xs text-slate-500 mt-1">{result.mode} detection</p>
            </div>

            {/* Per category */}
            {Object.keys(result.counts_by_category).length > 0 ? (
              <div className="rounded-xl border border-slate-700 bg-slate-800 p-4 space-y-2">
                <p className="text-xs font-semibold uppercase tracking-widest text-slate-400 mb-3">By Category</p>
                {Object.entries(result.counts_by_category).map(([cat, count]) => (
                  <div
                    key={cat}
                    className={`flex items-center justify-between px-3 py-2 rounded-lg border ${categoryColors[cat] ?? 'bg-slate-700/50 text-slate-300 border-slate-600'}`}
                  >
                    <div className="flex items-center gap-2 capitalize">
                      {categoryIcons[cat] ?? <Car className="w-4 h-4" />}
                      {cat}
                    </div>
                    <span className="font-bold text-lg">{count}</span>
                  </div>
                ))}
              </div>
            ) : (
              <div className="rounded-xl border border-slate-700 bg-slate-800 p-4 text-center text-slate-500 text-sm">
                No vehicles detected
              </div>
            )}

            {/* Upload another */}
            <label className="flex items-center justify-center gap-2 w-full px-4 py-3 rounded-lg border border-dashed border-slate-600 text-slate-400 hover:border-indigo-500 hover:text-indigo-400 cursor-pointer transition-colors text-sm">
              <Upload className="w-4 h-4" />
              Upload another image
              <input type="file" accept="image/jpeg,image/png,image/jpg" onChange={handleInputChange} className="hidden" />
            </label>
          </div>
        </div>
      )}
    </div>
  )
}
