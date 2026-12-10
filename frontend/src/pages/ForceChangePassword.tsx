import { useState, FormEvent } from 'react'
import { KeyRound, Loader2, ShieldAlert } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import api from '../services/api'

const ForceChangePassword = () => {
  const { username, clearMustChange } = useAuth()
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [confirm, setConfirm] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    if (next.length < 6) { setError('New password must be at least 6 characters.'); return }
    if (next !== confirm) { setError('Passwords do not match.'); return }
    if (current === next) { setError('New password must be different from current password.'); return }
    setLoading(true); setError(null)
    try {
      const res = await api.post('/api/auth/change-password', {
        current_password: current,
        new_password: next,
      })
      clearMustChange(res.data.access_token)
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? 'Failed to change password.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#0a0f1e] flex items-center justify-center px-4">
      <div className="absolute inset-0 bg-[linear-gradient(rgba(99,102,241,0.03)_1px,transparent_1px),linear-gradient(90deg,rgba(99,102,241,0.03)_1px,transparent_1px)] bg-[size:50px_50px]" />
      <div className="relative w-full max-w-md">
        <div className="bg-[#111827] border border-amber-500/30 rounded-2xl p-8 shadow-2xl">
          <div className="flex items-center gap-3 mb-6">
            <div className="w-10 h-10 rounded-xl bg-amber-500/10 border border-amber-500/20 flex items-center justify-center">
              <ShieldAlert className="w-5 h-5 text-amber-400" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-white">Change Your Password</h2>
              <p className="text-xs text-slate-500">Required before accessing the dashboard — {username}</p>
            </div>
          </div>

          <div className="bg-amber-500/10 border border-amber-500/20 rounded-xl px-4 py-3 text-sm text-amber-300 mb-5">
            You are using the default password. Please set a new password to continue.
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {[
              { label: 'Current password (admin123)', value: current, set: setCurrent },
              { label: 'New password', value: next, set: setNext },
              { label: 'Confirm new password', value: confirm, set: setConfirm },
            ].map(field => (
              <div key={field.label}>
                <label className="block text-xs text-slate-400 mb-1.5">{field.label}</label>
                <input
                  type="password"
                  value={field.value}
                  onChange={e => field.set(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-white placeholder-slate-600 outline-none focus:border-indigo-500 transition-colors"
                />
              </div>
            ))}

            {error && (
              <div className="bg-red-500/10 border border-red-500/20 rounded-xl px-4 py-3 text-sm text-red-400">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white font-semibold py-3 rounded-xl transition-colors flex items-center justify-center gap-2"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <KeyRound className="w-4 h-4" />}
              {loading ? 'Saving…' : 'Set new password'}
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}

export default ForceChangePassword
