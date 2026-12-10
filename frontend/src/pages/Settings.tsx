import { useState, useEffect } from 'react'
import { Shield, KeyRound, Loader2, CheckCircle2, XCircle, Timer, Info, Eye, EyeOff } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import api, { hardwareAPI } from '../services/api'

// ─── small reusable pieces ───────────────────────────────────────────────────

const StatusMsg = ({ result }: { result: { ok: boolean; msg: string } | null }) =>
  result ? (
    <div className={`flex items-center gap-2 text-sm py-3 ${result.ok ? 'text-emerald-400' : 'text-red-400'}`}>
      {result.ok
        ? <CheckCircle2 className="w-4 h-4 shrink-0" />
        : <XCircle className="w-4 h-4 shrink-0" />}
      {result.msg}
    </div>
  ) : null

const TimingRow = ({
  label, hint, value, min, max, step = 1, unit = '', onChange,
}: {
  label: string; hint: string; value: number
  min: number; max: number; step?: number; unit?: string
  onChange: (v: number) => void
}) => (
  <div className="flex items-center justify-between gap-4 py-3.5 border-b border-slate-800/60 last:border-0">
    <div className="min-w-0">
      <p className="text-sm font-medium text-slate-200">{label}</p>
      <p className="text-xs text-slate-500 mt-0.5 leading-relaxed">{hint}</p>
    </div>
    <div className="flex items-center gap-2 shrink-0">
      <input
        type="number"
        min={min} max={max} step={step}
        value={value}
        onChange={e => onChange(Number(e.target.value))}
        className="w-20 bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1.5 text-sm text-white text-center outline-none focus:border-indigo-500 transition-colors"
      />
      {unit && <span className="text-xs text-slate-500 w-20">{unit}</span>}
    </div>
  </div>
)

// ─── main page ───────────────────────────────────────────────────────────────

const Settings = () => {
  const { username, clearMustChange } = useAuth()

  // password
  const [current, setCurrent]   = useState('')
  const [next, setNext]         = useState('')
  const [confirm, setConfirm]   = useState('')
  const [showPw, setShowPw]     = useState(false)
  const [pwSaving, setPwSaving] = useState(false)
  const [pwResult, setPwResult] = useState<{ ok: boolean; msg: string } | null>(null)

  // timing
  const [minGreen,   setMinGreen]   = useState(15)
  const [maxGreen,   setMaxGreen]   = useState(90)
  const [yellow,     setYellow]     = useState(3)
  const [allRed,     setAllRed]     = useState(2)
  const [spv,        setSpv]        = useState(2.0)
  const [ultraStale, setUltraStale] = useState(3.0)
  const [camStale,   setCamStale]   = useState(5.0)
  const [timingSaving, setTimingSaving] = useState(false)
  const [timingResult, setTimingResult] = useState<{ ok: boolean; msg: string } | null>(null)
  const [timingLoaded, setTimingLoaded] = useState(false)

  useEffect(() => {
    hardwareAPI.getTimingConfig()
      .then(r => {
        const t = r.data
        setMinGreen(t.min_green); setMaxGreen(t.max_green)
        setYellow(t.yellow);      setAllRed(t.all_red)
        setSpv(t.seconds_per_vehicle)
        setUltraStale(t.ultrasonic_stale_seconds)
        setCamStale(t.camera_stale_seconds)
      })
      .catch(() => {})
      .finally(() => setTimingLoaded(true))
  }, [])

  const changePassword = async () => {
    if (next.length < 6)   { setPwResult({ ok: false, msg: 'New password must be at least 6 characters.' }); return }
    if (next !== confirm)  { setPwResult({ ok: false, msg: 'Passwords do not match.' }); return }
    if (current === next)  { setPwResult({ ok: false, msg: 'New password must differ from current.' }); return }
    setPwSaving(true); setPwResult(null)
    try {
      const res = await api.post('/api/auth/change-password', { current_password: current, new_password: next })
      if (res.data.access_token) clearMustChange(res.data.access_token)
      setPwResult({ ok: true, msg: 'Password updated.' })
      setCurrent(''); setNext(''); setConfirm('')
    } catch (e: any) {
      setPwResult({ ok: false, msg: e?.response?.data?.detail ?? 'Failed to update password.' })
    } finally { setPwSaving(false) }
  }

  const saveTiming = async () => {
    if (minGreen >= maxGreen) { setTimingResult({ ok: false, msg: 'Minimum green must be less than maximum green.' }); return }
    setTimingSaving(true); setTimingResult(null)
    try {
      await hardwareAPI.saveTimingConfig({
        min_green: minGreen, max_green: maxGreen,
        yellow, all_red: allRed, seconds_per_vehicle: spv,
        ultrasonic_stale_seconds: ultraStale, camera_stale_seconds: camStale,
      })
      setTimingResult({ ok: true, msg: 'Timing saved and applied to the live controller.' })
    } catch (e: any) {
      setTimingResult({ ok: false, msg: e?.response?.data?.detail ?? 'Failed to save timing.' })
    } finally { setTimingSaving(false) }
  }

  return (
    <div className="p-6 max-w-3xl space-y-6">

      {/* ── Page header ── */}
      <div>
        <h2 className="text-2xl font-bold text-white">Settings</h2>
        <p className="text-slate-400 mt-1 text-sm">Signal timing and account security</p>
      </div>

      {/* ── Account pill ── */}
      <div className="flex items-center gap-3 bg-[#111827] border border-slate-800 rounded-xl px-5 py-3.5">
        <div className="w-9 h-9 rounded-lg bg-indigo-600/20 border border-indigo-500/20 flex items-center justify-center shrink-0">
          <Shield className="w-4 h-4 text-indigo-400" />
        </div>
        <div>
          <p className="text-sm font-semibold text-white">{username}</p>
          <p className="text-xs text-slate-500">Administrator · Full access</p>
        </div>
      </div>

      {/* ── Two-column grid on large screens ── */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6 items-start">

        {/* Signal timing card */}
        <div className="bg-[#111827] border border-slate-800 rounded-xl overflow-hidden">
          <div className="flex items-center justify-between px-5 py-4 border-b border-slate-800">
            <div className="flex items-center gap-2">
              <Timer className="w-4 h-4 text-indigo-400" />
              <span className="text-sm font-semibold text-white">Signal Timing</span>
            </div>
            <button
              onClick={() => void saveTiming()}
              disabled={timingSaving}
              className="flex items-center gap-1.5 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-xs font-medium px-3 py-1.5 rounded-lg transition-colors"
            >
              {timingSaving
                ? <Loader2 className="w-3.5 h-3.5 animate-spin" />
                : <CheckCircle2 className="w-3.5 h-3.5" />}
              {timingSaving ? 'Saving…' : 'Save & apply'}
            </button>
          </div>

          <div className="px-5">
            <div className="flex items-start gap-2 mt-4 mb-1 px-3 py-2.5 bg-indigo-500/5 border border-indigo-500/10 rounded-lg">
              <Info className="w-3.5 h-3.5 text-indigo-400 mt-0.5 shrink-0" />
              <p className="text-xs text-slate-400 leading-relaxed">
                Applied instantly to the running controller. Persisted to the database — restored on every restart.
              </p>
            </div>

            {!timingLoaded
              ? <div className="py-10 flex justify-center"><Loader2 className="w-5 h-5 animate-spin text-indigo-400" /></div>
              : <>
                  <TimingRow label="Minimum green"      hint="Shortest green phase regardless of demand"           value={minGreen}   min={5}   max={120} unit="seconds"     onChange={setMinGreen} />
                  <TimingRow label="Maximum green"      hint="Longest green phase while other lanes wait"          value={maxGreen}   min={10}  max={300} unit="seconds"     onChange={setMaxGreen} />
                  <TimingRow label="Yellow duration"    hint="Yellow phase before all-red clearance"               value={yellow}     min={1}   max={10}  unit="seconds"     onChange={setYellow} />
                  <TimingRow label="All-red clearance"  hint="Safety gap between consecutive green phases"         value={allRed}     min={1}   max={10}  unit="seconds"     onChange={setAllRed} />
                  <TimingRow label="Sec / vehicle"      hint="Extra green seconds added per detected vehicle"      value={spv}        min={0.5} max={10}  step={0.5} unit="sec / vehicle" onChange={setSpv} />
                  <TimingRow label="Camera timeout"     hint="Camera counts older than this are discarded"         value={camStale}   min={1}   max={30}  step={0.5} unit="seconds"     onChange={setCamStale} />
                  <TimingRow label="Ultrasonic timeout" hint="Sensor readings older than this are treated as stale" value={ultraStale} min={1}   max={30}  step={0.5} unit="seconds"     onChange={setUltraStale} />
                  <StatusMsg result={timingResult} />
                </>
            }
            <div className="pb-1" />
          </div>
        </div>

        {/* Change password card */}
        <div className="bg-[#111827] border border-slate-800 rounded-xl overflow-hidden">
          <div className="flex items-center justify-between px-5 py-4 border-b border-slate-800">
            <div className="flex items-center gap-2">
              <KeyRound className="w-4 h-4 text-indigo-400" />
              <span className="text-sm font-semibold text-white">Change Password</span>
            </div>
            <button
              onClick={() => void changePassword()}
              disabled={pwSaving}
              className="flex items-center gap-1.5 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-xs font-medium px-3 py-1.5 rounded-lg transition-colors"
            >
              {pwSaving
                ? <Loader2 className="w-3.5 h-3.5 animate-spin" />
                : <CheckCircle2 className="w-3.5 h-3.5" />}
              {pwSaving ? 'Saving…' : 'Update'}
            </button>
          </div>

          <div className="px-5 py-4 space-y-4">
            {([
              { label: 'Current password',     value: current, set: setCurrent },
              { label: 'New password',          value: next,    set: setNext },
              { label: 'Confirm new password',  value: confirm, set: setConfirm },
            ] as const).map(field => (
              <div key={field.label}>
                <label className="block text-xs font-medium text-slate-400 mb-1.5">{field.label}</label>
                <div className="relative">
                  <input
                    type={showPw ? 'text' : 'password'}
                    value={field.value}
                    onChange={e => field.set(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2.5 pr-10 text-sm text-white outline-none focus:border-indigo-500 transition-colors"
                  />
                  {field.label === 'Current password' && (
                    <button
                      type="button"
                      onClick={() => setShowPw(v => !v)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300"
                    >
                      {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  )}
                </div>
              </div>
            ))}
            <StatusMsg result={pwResult} />
          </div>
        </div>

      </div>
    </div>
  )
}

export default Settings
