import { useEffect, useState } from 'react'
import { FolderOpen, Car, Truck, Bike, Bus, Activity } from 'lucide-react'
import api from '../services/api'

interface SlideStatus {
  filename: string | null
  annotated_image: string | null
  vehicle_count: number
  counts_by_category: Record<string, number>
  detections: Array<{ class: string; confidence: number; bbox: number[] }>
  mode: string
  loaded_at: number | null
  delete_at: number | null
  seconds_remaining: number | null
}

const categoryColors: Record<string, string> = {
  car:        'bg-green-500/20 text-green-300 border-green-500/30',
  truck:      'bg-orange-500/20 text-orange-300 border-orange-500/30',
  bus:        'bg-pink-500/20 text-pink-300 border-pink-500/30',
  motorcycle: 'bg-cyan-500/20 text-cyan-300 border-cyan-500/30',
  bicycle:    'bg-yellow-500/20 text-yellow-300 border-yellow-500/30',
}

const categoryIcons: Record<string, React.ReactNode> = {
  car:        <Car  className="w-4 h-4" />,
  truck:      <Truck className="w-4 h-4" />,
  bus:        <Bus  className="w-4 h-4" />,
  motorcycle: <Bike className="w-4 h-4" />,
  bicycle:    <Bike className="w-4 h-4" />,
}

export default function Slideshow() {
  const [slide, setSlide] = useState<SlideStatus | null>(null)
  const [folder, setFolder] = useState<string>('')
  const [imageCount, setImageCount] = useState(0)

  useEffect(() => {
    // Poll status every 2 seconds
    const fetchStatus = async () => {
      try {
        const res = await api.get<SlideStatus>('/api/detection/slideshow/status')
        setSlide(res.data)
      } catch { /* silent */ }
    }

    const fetchFolder = async () => {
      try {
        const res = await api.get<{ folder: string; images: { name: string }[] }>('/api/detection/slideshow/folder')
        setFolder(res.data.folder)
        setImageCount(res.data.images.length)
      } catch { /* silent */ }
    }

    void fetchStatus()
    void fetchFolder()

    const statusInterval = setInterval(() => void fetchStatus(), 2000)
    const folderInterval = setInterval(() => void fetchFolder(), 5000)

    return () => {
      clearInterval(statusInterval)
      clearInterval(folderInterval)
    }
  }, [])

  const isIdle = !slide || slide.mode === 'idle' || !slide.annotated_image

  return (
    <div className="p-6 space-y-6 max-w-6xl mx-auto">
      {/* Header */}
      <div className="flex flex-col gap-1 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">Live Detection Feed</h2>
          <p className="text-slate-400 mt-1">
            Drop images into the folder below — system auto-detects and deletes after 1 minute
          </p>
        </div>
        <div className="flex items-center gap-2 mt-3 sm:mt-0 px-4 py-2 rounded-lg border border-slate-700 bg-slate-800">
          <span className={`h-2 w-2 rounded-full ${isIdle ? 'bg-slate-500' : 'bg-green-400 animate-pulse'}`} />
          <span className="text-sm text-slate-300">
            {isIdle ? 'Waiting for images…' : `Processing · ${imageCount} image${imageCount !== 1 ? 's' : ''} in queue`}
          </span>
        </div>
      </div>

      {/* Folder path info */}
      <div className="flex items-start gap-3 rounded-lg border border-indigo-500/20 bg-indigo-500/5 px-4 py-3">
        <FolderOpen className="w-5 h-5 text-indigo-400 mt-0.5 shrink-0" />
        <div>
          <p className="text-sm font-medium text-indigo-300">Drop images here:</p>
          <p className="text-sm text-slate-400 font-mono mt-0.5">{folder || 'backend/test_images/'}</p>
          <p className="text-xs text-slate-500 mt-1">Supported: JPEG, PNG, BMP, WebP · Auto-deleted after 1 minute</p>
        </div>
      </div>

      {/* Main content */}
      {isIdle ? (
        <div className="flex flex-col items-center justify-center h-72 rounded-xl border-2 border-dashed border-slate-700 bg-slate-800/50">
          <Activity className="w-12 h-12 text-slate-600 mb-3 animate-pulse" />
          <p className="text-slate-400 text-sm font-medium">Waiting for images…</p>
          <p className="text-slate-600 text-xs mt-1">Add a photo to the folder to start detection</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Annotated image */}
          <div className="lg:col-span-2 space-y-2">
            <div className="rounded-xl overflow-hidden border border-slate-700 bg-black relative">
              {/* LIVE badge */}
              <div className="absolute top-3 left-3 z-10 flex items-center gap-1.5 rounded-full bg-red-600 px-3 py-1 text-xs font-bold text-white">
                <span className="h-1.5 w-1.5 rounded-full bg-white animate-pulse" />
                LIVE
              </div>

              {/* Countdown badge */}
              {slide.seconds_remaining !== null && (
                <div className="absolute top-3 right-3 z-10 rounded-full bg-slate-900/80 px-3 py-1 text-xs font-medium text-slate-300 backdrop-blur">
                  🗑 Deletes in {slide.seconds_remaining}s
                </div>
              )}

              <img
                src={`data:image/jpeg;base64,${slide.annotated_image}`}
                alt="YOLO detection"
                className="w-full h-auto object-contain"
              />

              {/* Bottom overlay */}
              <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/80 to-transparent px-4 py-3">
                <p className="text-xs text-slate-400 truncate">{slide.filename}</p>
              </div>
            </div>

            {/* Progress bar for 1-minute countdown */}
            {slide.delete_at && slide.loaded_at && (
              <div className="w-full h-1.5 rounded-full bg-slate-700 overflow-hidden">
                <div
                  className="h-full bg-indigo-500 transition-all duration-1000"
                  style={{
                    width: `${Math.max(0, ((slide.seconds_remaining ?? 0) / 60) * 100)}%`,
                  }}
                />
              </div>
            )}
          </div>

          {/* Detection summary */}
          <div className="space-y-4">
            {/* Total */}
            <div className="rounded-xl border border-slate-700 bg-slate-800 p-5 text-center">
              <p className="text-xs text-slate-400 uppercase tracking-widest">Total Vehicles</p>
              <p className="text-5xl font-bold text-white mt-2">{slide.vehicle_count}</p>
              <p className="text-xs text-slate-500 mt-1">{slide.mode} detection</p>
            </div>

            {/* Per category */}
            <div className="rounded-xl border border-slate-700 bg-slate-800 p-4">
              <p className="text-xs font-semibold uppercase tracking-widest text-slate-400 mb-3">By Category</p>
              {Object.keys(slide.counts_by_category).length === 0 ? (
                <p className="text-sm text-slate-500 text-center py-2">No vehicles detected</p>
              ) : (
                <div className="space-y-2">
                  {Object.entries(slide.counts_by_category).map(([cat, count]) => (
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
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
