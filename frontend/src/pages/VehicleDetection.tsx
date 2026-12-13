import { useEffect, useState } from 'react'
import { Activity, Camera, Play, ShieldCheck, StopCircle, Usb } from 'lucide-react'
import CameraMonitorCard from '../components/CameraMonitorCard'
import { detectionAPI } from '../services/api'
import type { CameraSystemStatus } from '../types'

const emptyStatus: CameraSystemStatus = {
  active_count: 0,
  maximum_active: 8,
  process_fps: 5,
  cameras: [],
}

const VehicleDetection = () => {
  const [system, setSystem] = useState<CameraSystemStatus>(emptyStatus)
  const [cameraIndex, setCameraIndex] = useState(0)
  const [laneId, setLaneId] = useState(1)
  const [label, setLabel] = useState('')
  const [loading, setLoading] = useState(true)
  const [starting, setStarting] = useState(false)
  const [stoppingAll, setStoppingAll] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const loadStatus = async (showLoading = false) => {
    if (showLoading) setLoading(true)
    try {
      const response = await detectionAPI.status()
      setSystem(response.data)
      setError(null)
    } catch (requestError) {
      console.error('Unable to load camera status:', requestError)
      setError('The camera API is unavailable. Confirm that the FastAPI backend is running.')
    } finally {
      if (showLoading) setLoading(false)
    }
  }

  useEffect(() => {
    void loadStatus(true)
    const interval = window.setInterval(() => void loadStatus(), 3000)
    return () => window.clearInterval(interval)
  }, [])

  const startCamera = async () => {
    setStarting(true)
    setError(null)
    try {
      await detectionAPI.start(cameraIndex, laneId, label || undefined)
      await loadStatus()
    } catch (requestError) {
      console.error('Unable to start camera:', requestError)
      setError(`Camera ${cameraIndex} could not be opened. Check its Linux video index and USB connection.`)
    } finally {
      setStarting(false)
    }
  }

  const stopCamera = async (index: number) => {
    try {
      await detectionAPI.stop(index)
      await loadStatus()
    } catch (requestError) {
      console.error('Unable to stop camera:', requestError)
      setError(`Camera ${index} could not be stopped cleanly.`)
    }
  }

  const stopAll = async () => {
    setStoppingAll(true)
    try {
      await detectionAPI.stopAll()
      await loadStatus()
    } catch (requestError) {
      console.error('Unable to stop all cameras:', requestError)
      setError('The camera workers could not be stopped cleanly.')
    } finally {
      setStoppingAll(false)
    }
  }

  const activeIndices = new Set(system.cameras.map((camera) => camera.camera_index))

  return (
    <div className="space-y-6 p-4 sm:p-6 lg:p-8">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-primary-400">Live demand inputs</p>
          <h2 className="mt-2 text-2xl font-bold text-white">Multi-Camera Lane Monitoring</h2>
          <p className="mt-1 text-slate-400">Persistent camera workers continue counting vehicles even when this page is closed.</p>
        </div>
        <div className="flex items-center gap-3 rounded-lg border border-slate-700 bg-slate-800 px-4 py-2.5">
          <span className={`h-2 w-2 rounded-full ${system.active_count ? 'bg-green-400 animate-pulse' : 'bg-slate-500'}`} />
          <span className="text-sm text-slate-300">
            {system.active_count}/{system.maximum_active} cameras active · {system.process_fps} FPS processing
          </span>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-300">
          {error}
        </div>
      )}

      <section className="rounded-xl border border-slate-700 bg-slate-800 p-5">
        <div className="flex flex-col gap-5 xl:flex-row xl:items-end xl:justify-between">
          <div className="flex items-start gap-3">
            <div className="rounded-lg bg-primary-500/10 p-3 text-primary-400">
              <Usb className="h-5 w-5" />
            </div>
            <div>
              <h3 className="font-semibold text-white">Add a powered-hub camera</h3>
              <p className="mt-1 max-w-2xl text-sm leading-6 text-slate-400">
                Assign each Linux camera index to the lane it monitors. Its vehicle count is sent directly to that lane's adaptive-demand score.
              </p>
            </div>
          </div>

          <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
            <label className="text-sm text-slate-400">
              Camera index
              <select
                value={cameraIndex}
                onChange={(event) => setCameraIndex(Number(event.target.value))}
                className="mt-1 block w-full rounded-lg border border-slate-600 bg-slate-900 px-3 py-2.5 text-white outline-none focus:border-primary-500 sm:w-40"
              >
                {Array.from({ length: system.maximum_active }, (_, index) => {
                  const activeWorker = system.cameras.find(c => c.camera_index === index)
                  return (
                    <option key={index} value={index}>
                      Camera {index}{activeWorker ? ` (lane ${activeWorker.lane_id}${activeWorker.label ? ' · ' + activeWorker.label : ''})` : ''}
                    </option>
                  )
                })}
              </select>
            </label>

            <label className="text-sm text-slate-400">
              Monitored lane
              <select
                value={laneId}
                onChange={(event) => setLaneId(Number(event.target.value))}
                className="mt-1 block w-full rounded-lg border border-slate-600 bg-slate-900 px-3 py-2.5 text-white outline-none focus:border-primary-500 sm:w-40"
              >
                {Array.from({ length: 8 }, (_, index) => (
                  <option key={index + 1} value={index + 1}>Lane {index + 1}</option>
                ))}
              </select>
            </label>

            <label className="text-sm text-slate-400">
              Street / location label
              <input
                type="text"
                value={label}
                onChange={(event) => setLabel(event.target.value)}
                placeholder="e.g. Roxas St. northbound"
                className="mt-1 block w-full rounded-lg border border-slate-600 bg-slate-900 px-3 py-2.5 text-white outline-none focus:border-primary-500 sm:w-56"
              />
            </label>

            <button
              type="button"
              onClick={() => void startCamera()}
              disabled={starting}
              className="flex h-[42px] items-center justify-center gap-2 rounded-lg bg-primary-600 px-5 font-medium text-white transition-colors hover:bg-primary-700 disabled:opacity-50"
            >
              <Play className="h-4 w-4" />
              {starting ? 'Starting…' : activeIndices.has(cameraIndex) ? 'Update lane' : 'Start monitoring'}
            </button>

            {system.active_count > 0 && (
              <button
                type="button"
                onClick={() => void stopAll()}
                disabled={stoppingAll}
                className="flex h-[42px] items-center justify-center gap-2 rounded-lg border border-red-500/30 bg-red-500/10 px-4 font-medium text-red-300 transition-colors hover:bg-red-500/20 disabled:opacity-50"
              >
                <StopCircle className="h-4 w-4" />
                Stop all
              </button>
            )}
          </div>
        </div>
      </section>

      {loading ? (
        <div className="flex min-h-72 items-center justify-center rounded-xl border border-slate-700 bg-slate-800">
          <Activity className="h-8 w-8 animate-pulse text-primary-400" />
        </div>
      ) : system.cameras.length === 0 ? (
        <div className="flex min-h-72 items-center justify-center rounded-xl border border-dashed border-slate-700 bg-slate-800/50 p-8">
          <div className="max-w-md text-center">
            <Camera className="mx-auto h-14 w-14 text-slate-600" />
            <h3 className="mt-4 font-semibold text-white">No active camera workers</h3>
            <p className="mt-2 text-sm leading-6 text-slate-400">Choose an available camera index and lane, then start monitoring. The adaptive controller can also operate from ultrasonic presence alone.</p>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
          {system.cameras
            .slice()
            .sort((left, right) => left.camera_index - right.camera_index)
            .map((camera) => (
              <CameraMonitorCard key={camera.camera_index} camera={camera} onStop={stopCamera} />
            ))}
        </div>
      )}

      <section className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <div className="rounded-xl border border-slate-700 bg-slate-800 p-5">
          <Camera className="h-5 w-5 text-primary-400" />
          <h3 className="mt-3 font-semibold text-white">Camera role</h3>
          <p className="mt-2 text-sm leading-6 text-slate-400">Counts visible vehicles and estimates lane demand. Overlapping views use the highest count to avoid double-counting.</p>
        </div>
        <div className="rounded-xl border border-slate-700 bg-slate-800 p-5">
          <Activity className="h-5 w-5 text-green-400" />
          <h3 className="mt-3 font-semibold text-white">Persistent monitoring</h3>
          <p className="mt-2 text-sm leading-6 text-slate-400">Detection runs in backend workers at a controlled frame rate, independent of whether the monitoring page is open.</p>
        </div>
        <div className="rounded-xl border border-slate-700 bg-slate-800 p-5">
          <ShieldCheck className="h-5 w-5 text-amber-400" />
          <h3 className="mt-3 font-semibold text-white">Coordinated output</h3>
          <p className="mt-2 text-sm leading-6 text-slate-400">Counts only create demand. The central controller still enforces minimum green, yellow, all-red and conflict protection.</p>
        </div>
      </section>
    </div>
  )
}

export default VehicleDetection
