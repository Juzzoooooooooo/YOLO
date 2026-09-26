import { Settings as SettingsIcon } from 'lucide-react'

const Settings = () => {
  return (
    <div className="p-6 space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Settings</h2>
        <p className="text-slate-400 mt-1">Configure system parameters and thresholds</p>
      </div>

      <div className="bg-slate-800 border border-slate-700 rounded-lg p-12">
        <div className="text-center">
          <SettingsIcon className="w-16 h-16 text-slate-600 mx-auto mb-4" />
          <h3 className="text-lg font-semibold text-white mb-2">Settings Module</h3>
          <p className="text-slate-400">
            Settings configuration coming soon. You'll be able to configure traffic density thresholds, 
            signal timing parameters, and system preferences.
          </p>
        </div>
      </div>
    </div>
  )
}

export default Settings
