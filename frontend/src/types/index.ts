export interface Intersection {
  id: number
  name: string
  location_type: string
  description?: string
  latitude?: number
  longitude?: number
  num_lanes_ns: number
  num_lanes_ew: number
  has_traffic_signal: boolean
  is_active: boolean
}

export interface Scenario {
  id: number
  name: string
  description?: string
  density_level: 'LOW' | 'MODERATE' | 'HIGH' | 'VERY_HIGH'
  initial_vehicle_count: number
  vehicle_arrival_rate: number
  motorcycle_percentage: number
  car_percentage: number
  jeepney_percentage: number
  tricycle_percentage: number
  truck_percentage: number
  pedestrian_count: number
  lane_occupancy: number
  parameters?: Record<string, any>
  is_preset: boolean
}

export interface Simulation {
  id: number
  intersection_id: number
  scenario_id: number
  start_time: string
  end_time?: string
  duration_seconds: number
  status: 'created' | 'running' | 'paused' | 'completed' | 'failed'
  mode: 'simulation' | 'yolo' | 'demo'
  control_type: 'fixed' | 'adaptive'
  total_vehicles: number
  avg_vehicle_count: number
  max_vehicle_count: number
  avg_waiting_time: number
  max_waiting_time: number
  avg_queue_length: number
  max_queue_length: number
  traffic_flow_rate: number
  avg_congestion_level?: string
  signal_changes: number
  avg_green_duration: number
  vehicle_throughput: number
  metadata?: Record<string, any>
}

export interface TrafficMetrics {
  simulation_id: number
  elapsed_time: number
  vehicle_count: number
  vehicle_count_ns: number
  vehicle_count_ew: number
  traffic_density: string
  lane_occupancy: number
  avg_waiting_time: number
  max_waiting_time: number
  queue_length: number
  traffic_flow_rate: number
  congestion_level: string
  current_signal_ns: string
  current_signal_ew: string
  signal_remaining_time: number
}

export interface SignalState {
  direction: 'north_south' | 'east_west'
  phase: 'RED' | 'YELLOW' | 'GREEN'
  remaining_time: number
  duration: number
  vehicle_count: number
  waiting_vehicles: number
  traffic_density: string
}

export interface AnalyticsSummary {
  total_simulations: number
  total_vehicles: number
  avg_waiting_time: number
  avg_throughput: number
  avg_flow_rate: number
}

export interface ComparisonData {
  fixed: {
    avg_waiting_time: number
    avg_throughput: number
    avg_queue_length: number
    avg_flow_rate: number
    sample_size: number
  }
  adaptive: {
    avg_waiting_time: number
    avg_throughput: number
    avg_queue_length: number
    avg_flow_rate: number
    sample_size: number
  }
  improvement: {
    waiting_time: number
    throughput: number
    queue_length: number
    flow_rate: number
  }
}

export interface TrafficMeasurement {
  elapsed_time: number
  vehicle_count: number
  traffic_density: string
  avg_waiting_time: number
  queue_length: number
  traffic_flow_rate: number
  congestion_level: string
  signal_ns: string
  signal_ew: string
}

export interface HardwareComponent {
  id: string
  name: string
  role: string
  quantity: number | null
  interface: string
  status: string
  detail: string
}

export interface HardwareChannel {
  channel: number
  sensor_id: string
  sensor_pins: string
  traffic_light_id: string
  expander: string
  expander_address: string
  light_pins: string
  distance_cm: number | null
  ultrasonic_present: boolean
  ultrasonic_fresh: boolean
  camera_count: number
  camera_fresh: boolean
  has_demand: boolean
  demand_score: number
  waiting_seconds: number
  signal_phase: string
  status: string
}

export interface AdaptiveLaneState {
  channel: number
  camera_count: number
  camera_fresh: boolean
  ultrasonic_distance_cm: number | null
  ultrasonic_present: boolean
  ultrasonic_fresh: boolean
  has_demand: boolean
  demand_score: number
  waiting_seconds: number
  signal_phase: string
}

export interface AdaptiveControllerStatus {
  running: boolean
  stage: string
  active_channel: number | null
  next_channel: number | null
  stage_elapsed_seconds: number
  stage_remaining_seconds: number
  transition_count: number
  last_transition_reason: string
  last_error: string | null
  policy: string
  timing: {
    minimum_green_seconds: number
    maximum_green_seconds: number
    yellow_seconds: number
    all_red_seconds: number
    seconds_per_vehicle: number
  }
  channels: AdaptiveLaneState[]
}

export interface ManagedCameraStatus {
  camera_index: number
  lane_id: number
  label?: string | null
  status: string
  vehicle_count: number
  mode: string
  last_frame_at: number | null
  last_error: string | null
  frames_processed: number
  detections: Array<{
    class: string
    confidence: number
    bbox: number[]
  }>
}

export interface CameraSystemStatus {
  active_count: number
  maximum_active: number
  process_fps: number
  cameras: ManagedCameraStatus[]
}

export interface HardwareStatus {
  hardware_enabled: boolean
  hardware_host?: string | null
  hardware_port?: number | null
  status: string
  mode: string
  components: HardwareComponent[]
  capacity: {
    sensor_channels: number
    traffic_lights: number
    signal_outputs_used: number
    signal_outputs_available: number
    usb_hub_ports: number
  }
  data_flow: string[]
  safety_notes: string[]
  controller: AdaptiveControllerStatus
  signal_output: {
    enabled: boolean
    connected: boolean
    bus_number: number
    addresses: string[]
    active_high: boolean
    last_error: string | null
  }
  pico_serial: {
    enabled: boolean
    connected: boolean
    port: string
    baud_rate: number
    presence_threshold_cm: number
    last_packet_at: number | null
    last_error: string | null
  }
  cameras: CameraSystemStatus
  channels: HardwareChannel[]
}
