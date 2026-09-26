import { FileText } from 'lucide-react'

const Reports = () => {
  return (
    <div className="p-6 space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Simulation Reports</h2>
        <p className="text-slate-400 mt-1">Generate and export simulation reports</p>
      </div>

      <div className="bg-slate-800 border border-slate-700 rounded-lg p-12">
        <div className="text-center">
          <FileText className="w-16 h-16 text-slate-600 mx-auto mb-4" />
          <h3 className="text-lg font-semibold text-white mb-2">Reports Module</h3>
          <p className="text-slate-400">
            Reports feature coming soon. You'll be able to generate and export detailed simulation reports.
          </p>
        </div>
      </div>
    </div>
  )
}

export default Reports
