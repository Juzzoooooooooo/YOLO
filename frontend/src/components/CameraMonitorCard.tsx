import { useEffect, useRef, useState } from 'react'
import { Activity, Camera, StopCircle } from 'lucide-react'
import { detectionAPI } from '../services/api'
import type { ManagedCameraStatus } from '../types'

interface Props {
  camera: ManagedCameraStatus
  onStop: (cameraIndex: number) => Promise<void>
}

const SNAPSHOT_INTERVAL_MS = 1000

const CameraMonitorCard = ({ camera, onStop }: Props) => {
  const [frame, setFrame] = useState<string | null>(null)
  const [vehicleCount, setVehicleCount] = useState(camera.vehicle_count)
  const [mode, setMode] = useState(camera.mode)
  const [connection, setConnection] = useState<'updating' | 'ready' | 'error'>('updating')
  const [error, setError] = useState<string | null>(camera.last_error)
  const [stopping, setStopping] = useState(false)

  const frameUrlRef = useRef<string | null>(null)
  const unmountedRef = useRef(false)

  useEffect(() => {
    unmountedRef.current = false

    const refreshSnapshot = async () => {
      try {
        const [statusResponse, snapshotResponse] = await Promise.all([
          detectionAPI.cameraStatus(camera.camera_index),
          detectionAPI.snapshot(camera.camera_index),
        ])
        if (unmountedRef.current) return

        const nextFrameUrl = URL.createObjectURL(snapshotResponse.data)
        if (frameUrlRef.current) URL.revokeObjectURL(frameUrlRef.current)
        frameUrlRef.current = nextFrameUrl
        setFrame(nextFrameUrl)
        setVehicleCount(statusResponse.data.vehicle_count)
        setMode(statusResponse.data.mode)
        setError(statusResponse.data.last_error)
        setConnection(statusResponse.data.last_error ? 'error' : 'ready')
      } catch (requestError) {
        if (unmountedRef.current) return
        console.error('Unable to refresh camera snapshot:', requestError)
        setConnection('error')
        setError('Unable to update this camera snapshot')
      } finally {
        if (!unmountedRef.current) {
          window.setTimeout(() => void refreshSnapshot(), SNAPSHOT_INTERVAL_MS)
        }
      }
    }

    void refreshSnapshot()

    return () => {
      unmountedRef.current = true
      if (frameUrlRef.current) URL.revokeObjectURL(frameUrlRef.current)
    }
  }, [camera.camera_index])

  const stop = async () => {
    setStopping(true)
    try {
      await onStop(camera.camera_index)
    } finally {
      setStopping(false)
    }
  }

  return (
    <article className="overflow-hidden rounded-xl border border-slate-700 bg-slate-800">
      <div className="relative aspect-video bg-black">
        {frame ? (
          <img
            src={frame}
            alt={`Camera ${camera.camera_index} monitoring lane ${camera.lane_id}`}
            className="h-full w-full object-contain"
          />
        ) : (
          <div className="flex h-full items-center justify-center">
            <div className="text-center text-slate-500">
              <Camera className="mx-auto h-10 w-10" />
              <p className="mt-2 text-sm">Waiting for camera frame</p>
            </div>
          </div>
        )}

        <div className={`absolute left-3 top-3 flex items-center gap-2 rounded-full px-2.5 py-1 text-xs font-semibold text-white ${
          connection === 'ready' ? 'bg-green-700' : connection === 'error' ? 'bg-amber-600' : 'bg-slate-700'
        }`}>
          <Activity className={`h-3.5 w-3.5 ${connection === 'updating' ? 'animate-pulse' : ''}`} />
          {connection === 'ready' ? 'SNAPSHOT' : connection === 'error' ? 'ERROR' : 'UPDATING'}
        </div>

        <div className="absolute right-3 top-3 rounded-full bg-slate-950/80 px-2.5 py-1 text-xs font-medium text-white backdrop-blur">
          {mode} detection
        </div>

        <div className="absolute bottom-3 left-3 rounded-lg bg-slate-950/85 px-3 py-2 text-white backdrop-blur">
          <p className="text-xs text-slate-400">Vehicles detected</p>
          <p className="text-2xl font-bold">{vehicleCount}</p>
        </div>
      </div>

      <div className="flex items-center justify-between gap-4 p-4">
        <div>
          <h3 className="font-semibold text-white">
            {camera.label ? camera.label : `Camera ${camera.camera_index}`}
          </h3>
          <p className="mt-0.5 text-sm text-slate-400">
            Camera {camera.camera_index} · Feeds adaptive lane {camera.lane_id}
          </p>
          {error && <p className="mt-1 text-xs text-amber-400">{error}</p>}
        </div>
        <button
          type="button"
          onClick={() => void stop()}
          disabled={stopping}
          className="flex items-center gap-2 rounded-lg bg-red-600 px-3 py-2 text-sm font-medium text-white transition-colors hover:bg-red-700 disabled:opacity-50"
        >
          <StopCircle className="h-4 w-4" />
          Stop
        </button>
      </div>
    </article>
  )
}

export default CameraMonitorCard
