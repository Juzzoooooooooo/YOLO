import { useState, useEffect } from 'react'
import { Shield, KeyRound, Loader2, CheckCircle2, XCircle, Timer, Info } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import api from '../services/api'
import { hardwareAPI } from '../services/api'

// ---------------------------------------------------------------------------
// Reusable field components
// ---------------------------------------------------------------------------
const FieldRow = ({
  label, hint, value, min, max, step = 1, unit = '', onChange,
}: {
  label: string; hint: string; value: number; min: number; max: number
  step?: number; unit?: string; onChange: (v: number) => void
}) => (
  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 items-start py-3 border-b border-slate-800 last:border-0">
    <div>
      <p className="text-sm font-medium text-white">{label}</p>
      <p className="text-xs text-slate-500 mt-0.5">{hint}</p>
    </div>
    <div className="flex items-center gap-2">
      <input
        type="number"
        min={min} max={max} step={step}
        value={value}
        onChange={e => onChange(Number(e.target.value))}
        className="w-28 bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white outline-none focus:border-indigo-500 transition-colors text-right"
      />
      {unit && <span className="text-xs text-slate-500">{unit}</span>}
    </div>
  </div>
)

const SectionCard = ({ icon: Icon, title, children, action }: {
  icon: any; title: string; children: React.ReactNode
  action?: React.ReactNode
}) => (
  <div className="bg-[#111827] border border-slate-800 rounded-xl overflow-hidden">
    <div className="flex items-center justify-between px-5 py-4 border-b border-slate-800">
      <div className="flex items-center gap-2">
        <Icon className="w-4 h-4 text-indigo-400" />
        <h3 className="text-sm font-semibold text-white">{title}</h3>
      </div>
      {action}
    </div>
    <div className="px-5 pb-2">{children}</div>
  </div>
)

const StatusMsg = ({ result }: { result: { ok: boolean; msg: string } | null }) =>
  result ? (
    <div className={`flex items-center gap-2 text-sm mt-3 ${result.ok ? 'text-green-400' : 'text-red-400'}`}>
      {result.ok ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <XCircle className="w-4 h-4 shrink-0" />}
      {result.msg}
    </div>
  ) : null

// ---------------------------------------------------------------------------
// Settings page
// ---------------------------------------------------------------------------
const Settings = () => {
  const { username, clearMustChange } = useAuth()

  // --- Password ---
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [confirm, setConfirm] = useState('')
  const [pwSaving, setPwSaving] = useState(false)
  const [pwResult, setPwResult] = useState<{ ok: boolean; msg: string } | null>(null)

  // --- Timing ---
  const [minGreen, setMinGreen] = useState(15)
  const [maxGreen, setMaxGreen] = useState(90)
  const [yellow, setYellow] = useState(3)
  const [allRed, setAllRed] = useState(2)
  const [spv, setSpv] = useState(2.0)
  const [ultraStale, setUltraStale] = useState(3.0)
  const [camStale, setCamStale] = useState(5.0)
  const [timingSaving, setTimingSaving] = useState(false)
  const [timingResult, setTimingResult] = useState<{ ok: boolean; msg: string } | null>(null)
  const [timingLoaded, setTimingLoaded] = useState(false)

  useEffect(() => {
    hardwareAPI.getTimingConfig().then(r => {
      const t = r.data
      setMinGreen(t.min_green)
      setMaxGreen(t.max_green)
      setYellow(t.yellow)
      setAllRed(t.all_red)
      setSpv(t.seconds_per_vehicle)
      setUltraStale(t.ultrasonic_stale_seconds)
      setCamStale(t.camera_stale_seconds)
      setTimingLoaded(true)
    }).catch(() => setTimingLoaded(true))
  }, [])

  const changePassword = async () => {
    if (next.length < 6) { setPwResult({ ok: false, msg: 'New password must be at least 6 characters.' }); return }
    if (next !== confirm) { setPwResult({ ok: false, msg: 'New passwords do not match.' }); return }
    if (current === next) { setPwResult({ ok: false, msg: 'New password must be different.' }); return }
    setPwSaving(true); setPwResult(null)
    try {
      const res = await api.post('/api/auth/change-password', { current_password: current, new_password: next })
      if (res.data.access_token) clearMustChange(res.data.access_token)
      setPwResult({ ok: true, msg: 'Password updated successfully.' })
      setCurrent(''); setNext(''); setConfirm('')
    } catch (e: any) {
      setPwResult({ ok: false, msg: e?.response?.data?.detail ?? 'Failed to update password.' })
    } finally {
      setPwSaving(false)
    }
  }

  const saveTiming = async () => {
    if (minGreen >= maxGreen) {
      setTimingResult({ ok: false, msg: 'Minimum green must be less than maximum green.' })
      return
    }
    setTimingSaving(true); setTimingResult(null)
    try {
      await hardwareAPI.saveTimingConfig({
        min_green: minGreen, max_green: maxGreen,
        yellow, all_red: allRed,
        seconds_per_vehicle: spv,
        ultrasonic_stale_seconds: ultraStale,
        camera_stale_seconds: camStale,
      })
      setTimingResult({ ok: true, msg: 'Timing saved and applied to the live controller.' })
    } catch (e: any) {
      setTimingResult({ ok: false, msg: e?.response?.data?.detail ?? 'Failed to save timing.' })
    } finally {
      setTimingSaving(false)
    }
  }

  const SaveBtn = ({ saving, onClick }: { saving: boolean; onClick: () => void }) => (
    <button
      onClick={onClick}
      disabled={saving}
      className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-xs font-medium px-3 py-1.5 rounded-lg transition-colors"
    >
      {saving ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <CheckCircle2 className="w-3.5 h-3.5" />}
      {saving ? 'Saving…' : 'Save & apply'}
    </button>
  )

  return (
    <div className="p-6 space-y-6 max-w-2xl">
      <div>
        <h2 className="text-2xl font-bold text-white">Settings</h2>
        <p className="text-slate-400 mt-1">Account credentials and traffic signal timing</p>
      </div>

      {/* Account info */}
      <div className="bg-[#111827] border border-slate-800 rounded-xl p-4 flex items-center gap-4">
        <div className="w-10 h-10 rounded-xl bg-indigo-600/20 border border-indigo-500/20 flex items-center justify-center shrink-0">
          <Shield className="w-5 h-5 text-indigo-400" />
        </div>
        <div>
          <p className="text-sm font-semibold text-white">{username}</p>
          <p className="text-xs text-slate-500">Administrator · Full access</p>
        </div>
      </div>

      {/* Signal timing */}
      <SectionCard
        icon={Timer}
        title="Traffic Signal Timing"
        action={<SaveBtn saving={timingSaving} onClick={() => void saveTiming()} />}
      >
        {!timingLoaded ? (
          <div className="py-6 flex justify-center"><Loader2 className="w-5 h-5 animate-spin text-indigo-400" /></div>
        ) : (
          <>
            <div className="flex items-start gap-2 mt-3 mb-1 px-3 py-2.5 bg-indigo-500/5 border border-indigo-500/15 rounded-lg">
              <Info className="w-3.5 h-3.5 text-indigo-400 mt-0.5 shrink-0" />
              <p className="text-xs text-slate-400">
                Changes take effect immediately on the live controller — no restart required.
                Settings are saved to the database and restored on every restart.
              </p>
            </div>

            <FieldRow
              label="Minimum green"
              hint="Shortest time a lane stays green regardless of demand"
              value={minGreen} min={5} max={120} unit="seconds"
              onChange={setMinGreen}
            />
            <FieldRow
              label="Maximum green"
              hint="Longest time a lane can hold green when other lanes are waiting"
              value={maxGreen} min={10} max={300} unit="seconds"
              onChange={setMaxGreen}
            />
            <FieldRow
              label="Yellow duration"
              hint="Time the signal shows yellow before switching to all-red"
              value={yellow} min={1} max={10} unit="seconds"
              onChange={setYellow}
            />
            <FieldRow
              label="All-red clearance"
              hint="Safety interval where all channels are red between phases"
              value={allRed} min={1} max={10} unit="seconds"
              onChange={setAllRed}
            />
            <FieldRow
              label="Seconds per vehicle"
              hint="How much extra green time each detected vehicle adds"
              value={spv} min={0.5} max={10} step={0.5} unit="sec / vehicle"
              onChange={setSpv}
            />
            <FieldRow
              label="Camera data timeout"
              hint="Camera counts older than this are ignored by the controller"
              value={camStale} min={1} max={30} step={0.5} unit="seconds"
              onChange={setCamStale}
            />
            <FieldRow
              label="Ultrasonic data timeout"
              hint="Ultrasonic readings older than this are treated as stale"
              value={ultraStale} min={1} max={30} step={0.5} unit="seconds"
              onChange={setUltraStale}
            />

            <StatusMsg result={timingResult} />
            <div className="pb-3" />
          </>
        )}
      </SectionCard>

      {/* Change password */}
      <SectionCard
        icon={KeyRound}
        title="Change Password"
        action={<SaveBtn saving={pwSaving} onClick={() => void changePassword()} />}
      >
        {[
          { label: 'Current password', value: current, set: setCurrent },
          { label: 'New password',     value: next,    set: setNext },
          { label: 'Confirm new password', value: confirm, set: setConfirm },
        ].map(field => (
          <div key={field.label} className="mt-3">
            <label className="block text-xs text-slate-400 mb-1.5">{field.label}</label>
            <input
              type="password"
              value={field.value}
              onChange={e => field.set(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2.5 text-sm text-white outline-none focus:border-indigo-500 transition-colors"
            />
          </div>
        ))}
        <StatusMsg result={pwResult} />
        <div className="pb-3" />
      </SectionCard>
    </div>
  )
}

export default Settings
