import type { HardwareStatus } from '../types'

const getMcpPins = (channel: number) => {
  const localLight = channel <= 4 ? channel : channel - 4
  const outputStart = (localLight - 1) * 3

  return Array.from({ length: 3 }, (_, offset) => {
    const output = outputStart + offset
    return output < 8 ? `GPA${output}` : `GPB${output - 8}`
  }).join(' / ')
}

const defaultChannels = Array.from({ length: 8 }, (_, index) => {
  const channel = index + 1
  const gpioOffset = 2 + index * 2
  const expanderNumber = channel <= 4 ? 1 : 2

  return {
    channel,
    sensor_id: `HC-SR04-${String(channel).padStart(2, '0')}`,
    sensor_pins: `TRIG GP${gpioOffset} / ECHO GP${gpioOffset + 1}`,
    traffic_light_id: `TL-${String(channel).padStart(2, '0')}`,
    expander: `MCP23017 #${expanderNumber}`,
    expander_address: expanderNumber === 1 ? '0x20' : '0x21',
    light_pins: getMcpPins(channel),
    distance_cm: null,
    ultrasonic_present: false,
    ultrasonic_fresh: false,
    camera_count: 0,
    camera_fresh: false,
    has_demand: false,
    demand_score: 0,
    waiting_seconds: 0,
    signal_phase: 'RED',
    status: 'awaiting_telemetry',
  }
})

export const defaultHardwareStatus: HardwareStatus = {
  hardware_enabled: false,
  hardware_host: null,
  hardware_port: null,
  status: 'disconnected',
  mode: 'simulation',
  components: [
    {
      id: 'main-controller',
      name: 'Raspberry Pi 4 Model B',
      role: 'Main controller and web server',
      quantity: 1,
      interface: 'I2C, USB and network',
      status: 'configured',
      detail: 'Runs traffic logic, the API, YOLO processing and the dashboard.',
    },
    {
      id: 'sensor-controller',
      name: 'Raspberry Pi Pico / Pico 2',
      role: 'Ultrasonic sensor controller',
      quantity: 1,
      interface: 'USB serial to Pi 4',
      status: 'configured',
      detail: 'Polls eight HC-SR04 sensors without blocking the main controller.',
    },
    {
      id: 'gpio-expanders',
      name: 'MCP23017 GPIO Expanders',
      role: 'Traffic-light outputs',
      quantity: 2,
      interface: 'I2C at 0x20 and 0x21',
      status: 'configured',
      detail: 'Twenty-four outputs are assigned to eight red/yellow/green modules; eight outputs remain spare.',
    },
    {
      id: 'ultrasonic-sensors',
      name: 'HC-SR04 Ultrasonic Sensors',
      role: 'Lane occupancy detection',
      quantity: 8,
      interface: 'Pico GPIO GP2-GP17',
      status: 'configured',
      detail: 'One sensor is paired with each traffic-light channel.',
    },
    {
      id: 'traffic-lights',
      name: '3-color Traffic Light Modules',
      role: 'Physical signal heads',
      quantity: 8,
      interface: '24 MCP23017 output channels',
      status: 'configured',
      detail: 'Four modules are assigned to each MCP23017.',
    },
    {
      id: 'webcams',
      name: 'USB Webcams',
      role: 'Video and YOLO detection',
      quantity: null,
      interface: 'Powered USB hub ports 1-8',
      status: 'configured',
      detail: 'Camera indices are selected from the Vehicle Detection page.',
    },
    {
      id: 'usb-hub',
      name: '8-Port Powered USB Hub',
      role: 'Webcam connectivity and power',
      quantity: 1,
      interface: 'USB to Raspberry Pi 4',
      status: 'configured',
      detail: 'Uses its own power supply to avoid loading the Pi USB rail.',
    },
    {
      id: 'power',
      name: 'Dedicated Power Supplies',
      role: 'Pi 4 and USB hub power',
      quantity: 2,
      interface: 'Separate regulated supplies',
      status: 'configured',
      detail: 'One supply for the Raspberry Pi 4 and one for the powered USB hub.',
    },
  ],
  capacity: {
    sensor_channels: 8,
    traffic_lights: 8,
    signal_outputs_used: 24,
    signal_outputs_available: 32,
    usb_hub_ports: 8,
  },
  data_flow: [
    'HC-SR04 sensors -> Raspberry Pi Pico / Pico 2',
    'Raspberry Pi Pico / Pico 2 -> USB serial -> Raspberry Pi 4',
    'USB webcams -> powered 8-port USB hub -> Raspberry Pi 4',
    'Raspberry Pi 4 -> I2C -> two MCP23017 expanders -> traffic-light modules',
  ],
  safety_notes: [
    'Reduce every HC-SR04 ECHO signal from 5 V to 3.3 V before it reaches a Pico GPIO.',
    'Drive the traffic-light modules through suitable transistor or driver stages; do not exceed MCP23017 pin or package current limits.',
    'Connect the controller, sensor, signal-driver and power-supply grounds together.',
    'Power the webcams from the powered hub, not from the Raspberry Pi USB power rail.',
  ],
  controller: {
    running: false,
    stage: 'STOPPED',
    active_channel: null,
    next_channel: null,
    stage_elapsed_seconds: 0,
    stage_remaining_seconds: 0,
    transition_count: 0,
    last_transition_reason: 'Backend is offline',
    last_error: null,
    policy: 'single-channel-safe',
    timing: {
      minimum_green_seconds: 15,
      maximum_green_seconds: 90,
      yellow_seconds: 3,
      all_red_seconds: 2,
      seconds_per_vehicle: 2,
    },
    channels: defaultChannels.map((channel) => ({
      channel: channel.channel,
      camera_count: channel.camera_count,
      camera_fresh: channel.camera_fresh,
      ultrasonic_distance_cm: channel.distance_cm,
      ultrasonic_present: channel.ultrasonic_present,
      ultrasonic_fresh: channel.ultrasonic_fresh,
      has_demand: channel.has_demand,
      demand_score: channel.demand_score,
      waiting_seconds: channel.waiting_seconds,
      signal_phase: channel.signal_phase,
    })),
  },
  signal_output: {
    enabled: false,
    connected: false,
    bus_number: 1,
    addresses: ['0x20', '0x21'],
    active_high: true,
    last_error: null,
  },
  pico_serial: {
    enabled: false,
    connected: false,
    port: '/dev/ttyACM0',
    baud_rate: 115200,
    presence_threshold_cm: 35,
    last_packet_at: null,
    last_error: null,
  },
  cameras: {
    active_count: 0,
    maximum_active: 8,
    process_fps: 5,
    cameras: [],
  },
  channels: defaultChannels,
}
