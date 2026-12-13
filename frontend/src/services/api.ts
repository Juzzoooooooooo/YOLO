import axios from 'axios'
import type { Intersection, Scenario, Simulation, TrafficMetrics, AnalyticsSummary, ComparisonData, TrafficMeasurement, HardwareStatus, CameraSystemStatus, ManagedCameraStatus } from '../types'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Intersections
export const intersectionsAPI = {
  list: () => api.get<Intersection[]>('/api/intersections'),
  get: (id: number) => api.get<Intersection>(`/api/intersections/${id}`),
  create: (data: Partial<Intersection>) => api.post<Intersection>('/api/intersections', data),
  update: (id: number, data: Partial<Intersection>) => api.patch<Intersection>(`/api/intersections/${id}`, data),
  delete: (id: number) => api.delete(`/api/intersections/${id}`),
}

// Scenarios
export const scenariosAPI = {
  list: (presetOnly = false) => api.get<Scenario[]>('/api/scenarios', { params: { preset_only: presetOnly } }),
  get: (id: number) => api.get<Scenario>(`/api/scenarios/${id}`),
  create: (data: Partial<Scenario>) => api.post<Scenario>('/api/scenarios', data),
  update: (id: number, data: Partial<Scenario>) => api.patch<Scenario>(`/api/scenarios/${id}`, data),
  delete: (id: number) => api.delete(`/api/scenarios/${id}`),
}

// Simulations
export const simulationsAPI = {
  list: (status?: string) => api.get<Simulation[]>('/api/simulations', { params: { status } }),
  get: (id: number) => api.get<Simulation>(`/api/simulations/${id}`),
  create: (data: {
    intersection_id: number
    scenario_id: number
    mode?: string
    control_type?: string
    duration_seconds?: number
  }) => api.post<Simulation>('/api/simulations', data),
  start: (id: number, speed = 1.0) => api.post(`/api/simulations/${id}/start`, { speed }),
  pause: (id: number) => api.post(`/api/simulations/${id}/pause`),
  reset: (id: number) => api.post(`/api/simulations/${id}/reset`),
  getMetrics: (id: number) => api.get<TrafficMetrics>(`/api/simulations/${id}/metrics`),
}

// Analytics
export const analyticsAPI = {
  summary: (intersection_id?: number, days = 7) => 
    api.get<AnalyticsSummary>('/api/analytics/summary', { params: { intersection_id, days } }),
  comparison: (intersection_id?: number, scenario_id?: number) => 
    api.get<ComparisonData>('/api/analytics/comparison', { params: { intersection_id, scenario_id } }),
  measurements: (simulation_id: number) => 
    api.get<{ simulation_id: number; total_measurements: number; measurements: TrafficMeasurement[] }>(
      `/api/analytics/measurements/${simulation_id}`
    ),
}

// Hardware
export const hardwareAPI = {
  status: () => api.get<HardwareStatus>('/api/hardware/status'),
  startController: () => api.post('/api/hardware/controller/start'),
  stopController: () => api.post('/api/hardware/controller/stop'),
  sendUltrasonic: (sensors: Array<{ channel: number; distance_cm: number | null; present?: boolean }>) =>
    api.post('/api/hardware/ultrasonic', { sensors }),
  sendSignal: (direction: string, phase: string) =>
    api.post<{ success: boolean; message: string }>('/api/hardware/signal', null, {
      params: { direction, phase }
    }),
  getConfig: () => api.get<{
    mcp: { enabled: boolean; bus_number: number; first_address: string; second_address: string; active_high: boolean }
    pico: { enabled: boolean; port: string; baud_rate: number; presence_threshold_cm: number }
    persisted_keys: string[]
  }>('/api/hardware/config'),
  saveMcpConfig: (config: {
    enabled: boolean
    bus_number: number
    first_address: number
    second_address: number
    active_high: boolean
  }) => api.post('/api/hardware/config/mcp', config),
  savePicoConfig: (config: {
    enabled: boolean
    port: string
    baud_rate: number
    presence_threshold_cm: number
  }) => api.post('/api/hardware/config/pico', config),
  getTimingConfig: () => api.get<{
    min_green: number
    max_green: number
    yellow: number
    all_red: number
    seconds_per_vehicle: number
    ultrasonic_stale_seconds: number
    camera_stale_seconds: number
  }>('/api/hardware/config/timing'),
  saveTimingConfig: (config: {
    min_green: number
    max_green: number
    yellow: number
    all_red: number
    seconds_per_vehicle: number
    ultrasonic_stale_seconds: number
    camera_stale_seconds: number
  }) => api.post('/api/hardware/config/timing', config),
}

// Persistent multi-camera monitoring
export const detectionAPI = {
  status: () => api.get<CameraSystemStatus>('/api/detection/cameras/status'),
  cameraStatus: (cameraIndex: number) =>
    api.get<ManagedCameraStatus>('/api/detection/camera/status', { params: { camera_index: cameraIndex } }),
  snapshot: (cameraIndex: number) =>
    api.get<Blob>('/api/detection/camera/snapshot', {
      params: { camera_index: cameraIndex },
      responseType: 'blob',
    }),
  start: (cameraIndex: number, laneId: number, label?: string) =>
    api.post<{ success: boolean; message: string; camera: ManagedCameraStatus }>(
      `/api/detection/cameras/${cameraIndex}/start`,
      null,
      { params: { lane_id: laneId, ...(label ? { label } : {}) } },
    ),
  stop: (cameraIndex: number) =>
    api.post<{ success: boolean; message: string }>(`/api/detection/cameras/${cameraIndex}/stop`),
  stopAll: () => api.post('/api/detection/cameras/actions/stop-all'),
}

// WebSocket connection
export const createWebSocket = (simulationId: number): WebSocket => {
  const WS_BASE_URL = import.meta.env.VITE_WS_BASE_URL || 'ws://localhost:8000'
  return new WebSocket(`${WS_BASE_URL}/api/simulations/${simulationId}/ws`)
}

export default api
