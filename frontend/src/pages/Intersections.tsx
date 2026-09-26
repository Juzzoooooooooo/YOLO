import { useEffect, useState } from 'react'
import { MapPin } from 'lucide-react'
import { intersectionsAPI } from '../services/api'
import type { Intersection } from '../types'

const Intersections = () => {
  const [intersections, setIntersections] = useState<Intersection[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadIntersections()
  }, [])

  const loadIntersections = async () => {
    try {
      const response = await intersectionsAPI.list()
      setIntersections(response.data)
    } catch (error) {
      console.error('Error loading intersections:', error)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="p-6 space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Intersection Monitoring</h2>
        <p className="text-slate-400 mt-1">Monitor traffic conditions at Boac intersections</p>
      </div>

      {loading ? (
        <div className="text-center py-12">
          <div className="w-16 h-16 border-4 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-slate-400">Loading intersections...</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {intersections.map((intersection) => (
            <div key={intersection.id} className="bg-slate-800 border border-slate-700 rounded-lg p-6 hover:border-primary-500/50 transition-colors">
              <div className="flex items-start gap-4">
                <div className="p-3 bg-primary-500/20 rounded-lg">
                  <MapPin className="w-6 h-6 text-primary-400" />
                </div>
                <div className="flex-1">
                  <h3 className="text-lg font-semibold text-white mb-1">{intersection.name}</h3>
                  <p className="text-sm text-slate-400 mb-4">{intersection.description}</p>
                  <div className="grid grid-cols-2 gap-4 text-sm">
                    <div>
                      <span className="text-slate-500">Type:</span>
                      <span className="text-white ml-2 capitalize">{intersection.location_type}</span>
                    </div>
                    <div>
                      <span className="text-slate-500">Lanes N/S:</span>
                      <span className="text-white ml-2">{intersection.num_lanes_ns}</span>
                    </div>
                    <div>
                      <span className="text-slate-500">Lanes E/W:</span>
                      <span className="text-white ml-2">{intersection.num_lanes_ew}</span>
                    </div>
                    <div>
                      <span className="text-slate-500">Traffic Signal:</span>
                      <span className={`ml-2 ${intersection.has_traffic_signal ? 'text-green-400' : 'text-red-400'}`}>
                        {intersection.has_traffic_signal ? 'Yes' : 'No'}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export default Intersections
