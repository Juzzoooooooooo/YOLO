import { useEffect, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  Box,
  Camera,
  Cpu,
  Play,
  Radio,
  RefreshCw,
  Save,
  StopCircle,
  Usb,
  Zap,
} from 'lucide-react'
import { defaultHardwareStatus } from '../data/hardwareProfile'
import { hardwareAPI } from '../services/api'
import type { HardwareComponent, HardwareStatus } from '../types'

const getComponentIcon = (component: HardwareComponent) => {
  if (component.id === 'main-controller' || component.id === 'sensor-controller') return Cpu
  if (component.id === 'ultrasonic-sensors') return Radio
  if (component.id === 'webcams') return Camera
  if (component.id === 'usb-hub') return Usb
  if (component.id === 'power') return Zap
  if (component.id === 'traffic-lights') return Activity
  return Box
}

const Hardware = () => {
  const [hardware, setHardware] = useState<HardwareStatus>(defaultHardwareStatus)
  const [refreshing, setRefreshing] = useState(true)
  const [usingLocalProfile, setUsingLocalProfile] = useState(false)
  const [controllerAction, setControllerAction] = useState(false)

  // MCP23017 config form state
  const [mcpEnabled, setMcpEnabled] = useState(false)
  const [mcpBus, setMcpBus] = useState(1)
  const [mcpAddr1, setMcpAddr1] = useState('0x20')
  const [mcpAddr2, setMcpAddr2] = useState('0x21')
  const [mcpActiveHigh, setMcpActiveHigh] = useState(true)
  const [mcpSaving, setMcpSaving] = useState(false)
  const [mcpMessage, setMcpMessage] = useState<{ ok: boolean; text: string } | null>(null)

  // Pico serial config form state
  const [picoEnabled, setPicoEnabled] = useState(false)
  const [picoPort, setPicoPort] = useState('/dev/ttyACM0')
  const [picoBaud, setPicoBaud] = useState(115200)
  const [picoThreshold, setPicoThreshold] = useState(35.0)
  const [picoSaving, setPicoSaving] = useState(false)
  const [picoMessage, setPicoMessage] = useState<{ ok: boolean; text: string } | null>(null)

  const loadHardware = async (silent = false) => {
    if (!silent) setRefreshing(true)
    try {
      const response = await hardwareAPI.status()
      setHardware(response.data)
      setUsingLocalProfile(false)
    } catch (error) {
      console.error('Error loading hardware status:', error)
      setHardware(defaultHardwareStatus)
      setUsingLocalProfile(true)
    } finally {
      if (!silent) setRefreshing(false)
    }
  }

  const loadConfig = async () => {
    try {
      const response = await hardwareAPI.getConfig()
      const { mcp, pico } = response.data
      setMcpEnabled(mcp.enabled)
      setMcpBus(mcp.bus_number)
      setMcpAddr1(mcp.first_address)
      setMcpAddr2(mcp.second_address)
      setMcpActiveHigh(mcp.active_high)
      setPicoEnabled(pico.enabled)
      setPicoPort(pico.port)
      setPicoBaud(pico.baud_rate)
      setPicoThreshold(pico.presence_threshold_cm)
    } catch (error) {
      console.error('Could not load hardware config:', error)
    }
  }

  useEffect(() => {
    void loadHardware()
    void loadConfig()
    const interval = window.setInterval(() => void loadHardware(true), 1000)
    return () => window.clearInterval(interval)
  }, [])

  const saveMcpConfig = async () => {
    setMcpSaving(true)
    setMcpMessage(null)
    try {
      await hardwareAPI.saveMcpConfig({
        enabled: mcpEnabled,
        bus_number: mcpBus,
        first_address: parseInt(mcpAddr1, 16),
        second_address: parseInt(mcpAddr2, 16),
        active_high: mcpActiveHigh,
      })
      setMcpMessage({ ok: true, text: 'MCP23017 configuration saved and applied.' })
      await loadHardware(true)
    } catch (error: any) {
      const detail = error?.response?.data?.detail ?? 'Failed to save MCP23017 configuration.'
      setMcpMessage({ ok: false, text: detail })
    } finally {
      setMcpSaving(false)
    }
  }

  const savePicoConfig = async () => {
    setPicoSaving(true)
    setPicoMessage(null)
    try {
      await hardwareAPI.savePicoConfig({
        enabled: picoEnabled,
        port: picoPort,
        baud_rate: picoBaud,
        presence_threshold_cm: picoThreshold,
      })
      setPicoMessage({ ok: true, text: 'Pico serial configuration saved and applied.' })
      await loadHardware(true)
    } catch (error: any) {
      const detail = error?.response?.data?.detail ?? 'Failed to save Pico configuration.'
      setPicoMessage({ ok: false, text: detail })
    } finally {
      setPicoSaving(false)
    }
  }

  const toggleController = async () => {
    setControllerAction(true)
    try {
      if (hardware.controller.running) {
        await hardwareAPI.stopController()
      } else {
        await hardwareAPI.startController()
      }
      await loadHardware(true)
    } catch (error) {
      console.error('Unable to change controller state:', error)
    } finally {
      setControllerAction(false)
    }
  }

  const capacityCards = [
    { label: 'Ultrasonic channels', value: hardware.capacity.sensor_channels, detail: 'Pico controlled', icon: Radio },
    { label: 'Traffic lights', value: hardware.capacity.traffic_lights, detail: '3 colors each', icon: Activity },
    {
      label: 'MCP23017 outputs',
      value: `${hardware.capacity.signal_outputs_used}/${hardware.capacity.signal_outputs_available}`,
      detail: '2 outputs spare',
      icon: Box,
    },
    { label: 'Powered USB ports', value: hardware.capacity.usb_hub_ports, detail: 'For webcams', icon: Usb },
  ]

  return (
    <div className="p-4 sm:p-6 lg:p-8 space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-primary-400">Physical system</p>
          <h2 className="mt-2 text-2xl font-bold text-white">Hardware Control Center</h2>
          <p className="mt-1 text-slate-400">Device inventory, channel assignments and electrical integration</p>
        </div>
        <div className="flex items-center gap-3">
          <div className={`flex items-center gap-2 rounded-lg border px-3 py-2 ${
            hardware.controller.running
              ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
              : 'border-amber-500/30 bg-amber-500/10 text-amber-300'
          }`}>
            <span className={`h-2 w-2 rounded-full ${hardware.controller.running ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'}`} />
            <span className="text-sm font-medium">{hardware.controller.running ? 'Adaptive control running' : 'All signals stopped'}</span>
          </div>
          <button
            type="button"
            onClick={() => void toggleController()}
            disabled={controllerAction || usingLocalProfile}
            className={`flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium text-white transition-colors disabled:opacity-50 ${
              hardware.controller.running
                ? 'bg-red-600 hover:bg-red-700'
                : 'bg-primary-600 hover:bg-primary-700'
            }`}
          >
            {hardware.controller.running ? <StopCircle className="h-4 w-4" /> : <Play className="h-4 w-4" />}
            {hardware.controller.running ? 'Stop / all red' : 'Start controller'}
          </button>
          <button
            type="button"
            onClick={() => void loadHardware()}
            disabled={refreshing}
            className="rounded-lg border border-slate-700 bg-slate-800 p-2.5 text-slate-300 transition-colors hover:border-slate-600 hover:text-white disabled:opacity-50"
            aria-label="Refresh hardware status"
          >
            <RefreshCw className={`h-4 w-4 ${refreshing ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {usingLocalProfile && (
        <div className="flex items-start gap-3 rounded-lg border border-amber-500/20 bg-amber-500/10 p-4 text-sm text-amber-200">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" />
          <p>The API is offline, so the page is showing the saved hardware profile. Live telemetry will appear after the Raspberry Pi backend connects.</p>
        </div>
      )}

      <section className="rounded-xl border border-slate-700 bg-slate-800 p-5 sm:p-6">
        <div className="flex flex-col gap-5 xl:flex-row xl:items-center xl:justify-between">
          <div>
            <div className="flex items-center gap-3">
              <span className={`h-3 w-3 rounded-full ${
                hardware.controller.stage === 'GREEN' ? 'bg-green-400' :
                hardware.controller.stage === 'YELLOW' ? 'bg-yellow-400' : 'bg-red-400'
              }`} />
              <h3 className="text-lg font-semibold text-white">Central adaptive controller</h3>
            </div>
            <p className="mt-2 text-sm text-slate-400">{hardware.controller.last_transition_reason}</p>
          </div>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
            <div className="rounded-lg bg-slate-900/50 px-4 py-3">
              <p className="text-xs uppercase tracking-wide text-slate-500">Stage</p>
              <p className="mt-1 font-semibold text-white">{hardware.controller.stage.replace('_', ' ')}</p>
            </div>
            <div className="rounded-lg bg-slate-900/50 px-4 py-3">
              <p className="text-xs uppercase tracking-wide text-slate-500">Active lane</p>
              <p className="mt-1 font-semibold text-white">{hardware.controller.active_channel ?? 'None'}</p>
            </div>
            <div className="rounded-lg bg-slate-900/50 px-4 py-3">
              <p className="text-xs uppercase tracking-wide text-slate-500">Remaining</p>
              <p className="mt-1 font-semibold text-white">{hardware.controller.stage_remaining_seconds.toFixed(1)}s</p>
            </div>
            <div className="rounded-lg bg-slate-900/50 px-4 py-3">
              <p className="text-xs uppercase tracking-wide text-slate-500">Cameras</p>
              <p className="mt-1 font-semibold text-white">{hardware.cameras.active_count}/{hardware.cameras.maximum_active}</p>
            </div>
            <div className="rounded-lg bg-slate-900/50 px-4 py-3">
              <p className="text-xs uppercase tracking-wide text-slate-500">Physical output</p>
              <p className={`mt-1 font-semibold ${hardware.signal_output.connected ? 'text-green-400' : 'text-amber-400'}`}>
                {hardware.signal_output.connected ? 'Connected' : hardware.signal_output.enabled ? 'Error' : 'Safety disabled'}
              </p>
            </div>
          </div>
        </div>
        <div className="mt-4 flex flex-wrap gap-x-5 gap-y-2 border-t border-slate-700 pt-4 text-xs text-slate-400">
          <span>Policy: one non-red lane at a time</span>
          <span>Minimum green: {hardware.controller.timing.minimum_green_seconds}s</span>
          <span>Maximum green: {hardware.controller.timing.maximum_green_seconds}s</span>
          <span>Yellow: {hardware.controller.timing.yellow_seconds}s</span>
          <span>All red: {hardware.controller.timing.all_red_seconds}s</span>
        </div>
      </section>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {capacityCards.map((card) => {
          const Icon = card.icon
          return (
            <div key={card.label} className="rounded-xl border border-slate-700 bg-slate-800 p-5">
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-sm text-slate-400">{card.label}</p>
                  <p className="mt-2 text-3xl font-bold text-white">{card.value}</p>
                  <p className="mt-1 text-xs text-slate-500">{card.detail}</p>
                </div>
                <div className="rounded-lg bg-primary-500/10 p-3 text-primary-400">
                  <Icon className="h-5 w-5" />
                </div>
              </div>
            </div>
          )
        })}
      </div>

      {/* Hardware configuration forms */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">

        {/* MCP23017 config */}
        <section className="rounded-xl border border-slate-700 bg-slate-800">
          <div className="border-b border-slate-700 px-5 py-4">
            <h3 className="font-semibold text-white">MCP23017 Signal Output</h3>
            <p className="mt-1 text-sm text-slate-400">
              Saved to the database — restored automatically on every restart. No need to edit <code className="text-xs text-slate-300">.env</code>.
            </p>
          </div>
          <div className="p-5 space-y-4">
            <label className="flex items-center gap-3 cursor-pointer">
              <input type="checkbox" checked={mcpEnabled} onChange={e => setMcpEnabled(e.target.checked)}
                className="h-4 w-4 rounded border-slate-600 bg-slate-900 accent-primary-500" />
              <span className="text-sm text-slate-300">Enable physical MCP23017 output</span>
            </label>
            <div className="grid grid-cols-2 gap-4">
              <label className="text-sm text-slate-400">
                I²C bus number
                <input type="number" min={0} max={5} value={mcpBus}
                  onChange={e => setMcpBus(Number(e.target.value))}
                  className="mt-1 block w-full rounded-lg border border-slate-600 bg-slate-900 px-3 py-2 text-white outline-none focus:border-primary-500" />
              </label>
              <label className="text-sm text-slate-400">
                Active high
                <select value={mcpActiveHigh ? 'true' : 'false'} onChange={e => setMcpActiveHigh(e.target.value === 'true')}
                  className="mt-1 block w-full rounded-lg border border-slate-600 bg-slate-900 px-3 py-2 text-white outline-none focus:border-primary-500">
                  <option value="true">Yes (active high)</option>
                  <option value="false">No (active low)</option>
                </select>
              </label>
              <label className="text-sm text-slate-400">
                First expander address
                <input type="text" value={mcpAddr1} onChange={e => setMcpAddr1(e.target.value)} placeholder="0x20"
                  className="mt-1 block w-full rounded-lg border border-slate-600 bg-slate-900 px-3 py-2 text-white outline-none focus:border-primary-500" />
              </label>
              <label className="text-sm text-slate-400">
                Second expander address
                <input type="text" value={mcpAddr2} onChange={e => setMcpAddr2(e.target.value)} placeholder="0x21"
                  className="mt-1 block w-full rounded-lg border border-slate-600 bg-slate-900 px-3 py-2 text-white outline-none focus:border-primary-500" />
              </label>
            </div>
            {mcpMessage && (
              <p className={`text-sm ${mcpMessage.ok ? 'text-green-400' : 'text-red-400'}`}>{mcpMessage.text}</p>
            )}
            <button type="button" onClick={() => void saveMcpConfig()} disabled={mcpSaving || usingLocalProfile}
              className="flex items-center gap-2 rounded-lg bg-primary-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-primary-700 disabled:opacity-50">
              <Save className="h-4 w-4" />
              {mcpSaving ? 'Saving…' : 'Save & apply'}
            </button>
          </div>
        </section>

        {/* Pico serial config */}
        <section className="rounded-xl border border-slate-700 bg-slate-800">
          <div className="border-b border-slate-700 px-5 py-4">
            <h3 className="font-semibold text-white">Pico Ultrasonic Telemetry</h3>
            <p className="mt-1 text-sm text-slate-400">
              Saved to the database — restored automatically on every restart. No need to edit <code className="text-xs text-slate-300">.env</code>.
            </p>
          </div>
          <div className="p-5 space-y-4">
            <label className="flex items-center gap-3 cursor-pointer">
              <input type="checkbox" checked={picoEnabled} onChange={e => setPicoEnabled(e.target.checked)}
                className="h-4 w-4 rounded border-slate-600 bg-slate-900 accent-primary-500" />
              <span className="text-sm text-slate-300">Enable Pico USB serial reader</span>
            </label>
            <div className="grid grid-cols-2 gap-4">
              <label className="text-sm text-slate-400 col-span-2">
                Serial port
                <input type="text" value={picoPort} onChange={e => setPicoPort(e.target.value)} placeholder="/dev/ttyACM0"
                  className="mt-1 block w-full rounded-lg border border-slate-600 bg-slate-900 px-3 py-2 text-white outline-none focus:border-primary-500" />
              </label>
              <label className="text-sm text-slate-400">
                Baud rate
                <input type="number" value={picoBaud} onChange={e => setPicoBaud(Number(e.target.value))}
                  className="mt-1 block w-full rounded-lg border border-slate-600 bg-slate-900 px-3 py-2 text-white outline-none focus:border-primary-500" />
              </label>
              <label className="text-sm text-slate-400">
                Presence threshold (cm)
                <input type="number" min={1} max={400} step={0.5} value={picoThreshold}
                  onChange={e => setPicoThreshold(Number(e.target.value))}
                  className="mt-1 block w-full rounded-lg border border-slate-600 bg-slate-900 px-3 py-2 text-white outline-none focus:border-primary-500" />
              </label>
            </div>
            {picoMessage && (
              <p className={`text-sm ${picoMessage.ok ? 'text-green-400' : 'text-red-400'}`}>{picoMessage.text}</p>
            )}
            <button type="button" onClick={() => void savePicoConfig()} disabled={picoSaving || usingLocalProfile}
              className="flex items-center gap-2 rounded-lg bg-primary-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-primary-700 disabled:opacity-50">
              <Save className="h-4 w-4" />
              {picoSaving ? 'Saving…' : 'Save & apply'}
            </button>
          </div>
        </section>
      </div>

      <section className="rounded-xl border border-slate-700 bg-slate-800">
        <div className="border-b border-slate-700 px-5 py-4 sm:px-6">
          <h3 className="font-semibold text-white">Installed component profile</h3>
          <p className="mt-1 text-sm text-slate-400">The dashboard and API use this inventory as the hardware source of truth.</p>
        </div>
        <div className="grid grid-cols-1 gap-px overflow-hidden rounded-b-xl bg-slate-700 sm:grid-cols-2 xl:grid-cols-4">
          {hardware.components.map((component) => {
            const Icon = getComponentIcon(component)
            return (
              <article key={component.id} className="bg-slate-800 p-5">
                <div className="flex items-start justify-between gap-4">
                  <div className="rounded-lg bg-slate-700/70 p-2.5 text-primary-400">
                    <Icon className="h-5 w-5" />
                  </div>
                  <span className="rounded-full bg-slate-700 px-2.5 py-1 text-xs font-medium text-slate-300">
                    {component.quantity === null ? 'As connected' : `Qty ${component.quantity}`}
                  </span>
                </div>
                <h4 className="mt-4 font-semibold text-white">{component.name}</h4>
                <p className="mt-1 text-sm font-medium text-primary-400">{component.role}</p>
                <p className="mt-3 text-sm leading-6 text-slate-400">{component.detail}</p>
                <div className="mt-4 border-t border-slate-700 pt-3">
                  <p className="text-xs uppercase tracking-wide text-slate-500">Interface</p>
                  <p className="mt-1 text-sm text-slate-300">{component.interface}</p>
                </div>
              </article>
            )
          })}
        </div>
      </section>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <section className="rounded-xl border border-slate-700 bg-slate-800 xl:col-span-2">
          <div className="border-b border-slate-700 px-5 py-4 sm:px-6">
            <h3 className="font-semibold text-white">Live 10-channel demand and signal map</h3>
            <p className="mt-1 text-sm text-slate-400">Camera count, ultrasonic presence and waiting time are fused into one coordinated decision.</p>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-700 text-left text-sm">
              <thead className="bg-slate-900/40 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-5 py-3 font-medium">Channel</th>
                  <th className="px-5 py-3 font-medium">Camera</th>
                  <th className="px-5 py-3 font-medium">Ultrasonic</th>
                  <th className="px-5 py-3 font-medium">Demand</th>
                  <th className="px-5 py-3 font-medium">Signal output</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-700/70">
                {hardware.channels.map((channel) => (
                  <tr key={channel.channel} className="hover:bg-slate-700/20">
                    <td className="px-5 py-4">
                      <p className="font-semibold text-white">Lane {String(channel.channel).padStart(2, '0')}</p>
                      <p className="mt-1 text-xs text-slate-500">{channel.traffic_light_id}</p>
                    </td>
                    <td className="px-5 py-4">
                      <p className="text-lg font-semibold text-white">{channel.camera_count}</p>
                      <p className={`mt-1 text-xs ${channel.camera_fresh ? 'text-green-400' : 'text-slate-500'}`}>
                        {channel.camera_fresh ? 'Live vehicle count' : 'No fresh camera'}
                      </p>
                    </td>
                    <td className="px-5 py-4">
                      <p className={`font-medium ${channel.ultrasonic_present ? 'text-amber-300' : 'text-slate-300'}`}>
                        {channel.ultrasonic_fresh
                          ? channel.ultrasonic_present ? 'Vehicle present' : 'Clear'
                          : 'Awaiting Pico'}
                      </p>
                      <p className="mt-1 text-xs text-slate-500">
                        {channel.distance_cm === null ? channel.sensor_pins : `${channel.distance_cm.toFixed(1)} cm`}
                      </p>
                    </td>
                    <td className="px-5 py-4">
                      <p className="font-semibold text-white">Score {channel.demand_score.toFixed(1)}</p>
                      <p className="mt-1 text-xs text-slate-500">Waiting {channel.waiting_seconds.toFixed(1)}s</p>
                    </td>
                    <td className="px-5 py-4">
                      <span className={`inline-flex min-w-20 items-center justify-center rounded-full px-3 py-1 text-xs font-bold ${
                        channel.signal_phase === 'GREEN' ? 'bg-green-500/20 text-green-300' :
                        channel.signal_phase === 'YELLOW' ? 'bg-yellow-500/20 text-yellow-300' :
                        'bg-red-500/20 text-red-300'
                      }`}>
                        {channel.signal_phase}
                      </span>
                      <p className="mt-2 text-xs text-slate-500">{channel.expander_address} · {channel.light_pins}</p>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <div className="space-y-6">
          <section className="rounded-xl border border-slate-700 bg-slate-800 p-5">
            <h3 className="font-semibold text-white">System data paths</h3>
            <div className="mt-4 space-y-3">
              {hardware.data_flow.map((flow, index) => (
                <div key={flow} className="rounded-lg border border-slate-700 bg-slate-900/40 p-3">
                  <p className="text-xs font-semibold uppercase tracking-wide text-primary-400">Path {index + 1}</p>
                  <p className="mt-1 text-sm leading-6 text-slate-300">{flow}</p>
                </div>
              ))}
            </div>
          </section>

          <section className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-5">
            <div className="flex items-center gap-2 text-amber-300">
              <AlertTriangle className="h-5 w-5" />
              <h3 className="font-semibold">Electrical requirements</h3>
            </div>
            <ul className="mt-4 space-y-3">
              {hardware.safety_notes.map((note) => (
                <li key={note} className="flex gap-3 text-sm leading-6 text-slate-300">
                  <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-400" />
                  <span>{note}</span>
                </li>
              ))}
            </ul>
          </section>
        </div>
      </div>
    </div>
  )
}

export default Hardware
