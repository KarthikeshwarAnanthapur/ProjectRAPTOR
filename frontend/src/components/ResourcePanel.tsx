import React, { useEffect, useState } from 'react';
import { Truck, AlertTriangle, CheckCircle2, Clock, Radio } from 'lucide-react';

interface ResourceSummary {
  type: string;
  total: number;
  available_count: number;
  nearest: {
    name: string;
    status: string;
    distance_km: number;
    unit_number: string;
  } | null;
  availability_status: string;
}

interface ResourcePanelProps {
  incidentId: number;
  apiBase: string;
}

const RESOURCE_ICONS: Record<string, React.ReactNode> = {
  fire_unit: <span className="text-base">🔥</span>,
  ambulance: <span className="text-base">🚑</span>,
  police: <span className="text-base">🚔</span>,
  rescue_team: <span className="text-base">⛑️</span>,
  medical_team: <span className="text-base">🏥</span>,
  hazmat: <span className="text-base">☢️</span>,
};

const RESOURCE_LABELS: Record<string, string> = {
  fire_unit: 'Fire Unit',
  ambulance: 'Ambulance',
  police: 'Police',
  rescue_team: 'Rescue Team',
  medical_team: 'Medical Team',
  hazmat: 'HazMat',
};

const STATUS_CONFIG: Record<string, { label: string; color: string; icon: React.ReactNode }> = {
  available: { label: 'Available', color: 'text-emerald-600', icon: <CheckCircle2 className="w-3 h-3" /> },
  busy: { label: 'Busy', color: 'text-orange-500', icon: <Clock className="w-3 h-3" /> },
  en_route: { label: 'En Route', color: 'text-blue-600', icon: <Radio className="w-3 h-3" /> },
  unavailable: { label: 'Unavailable', color: 'text-red-500', icon: <AlertTriangle className="w-3 h-3" /> },
};

export function ResourcePanel({ incidentId, apiBase }: ResourcePanelProps) {
  const [data, setData] = useState<{ summary: ResourceSummary[]; recommended_types: string[] } | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetch(`${apiBase}/incidents/${incidentId}/resources`)
      .then(r => r.json())
      .then(d => { setData(d); setLoading(false); })
      .catch(() => setLoading(false));
  }, [incidentId]);

  if (loading) return (
    <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm">
      <div className="animate-pulse h-4 bg-slate-100 rounded w-1/3 mb-4" />
      <div className="grid grid-cols-2 gap-3">
        {[1,2,3,4].map(i => <div key={i} className="h-20 bg-slate-50 rounded-xl" />)}
      </div>
    </div>
  );

  if (!data) return null;

  return (
    <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm">
      <h3 className="font-bold text-slate-900 flex items-center gap-2 mb-1">
        <Truck className="w-5 h-5 text-slate-600" />
        Resource Awareness
      </h3>
      <p className="text-[11px] text-slate-400 mb-4">Simulated resource pool — proximity sorted.</p>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {data.summary.map(res => {
          const statusConf = STATUS_CONFIG[res.availability_status] || STATUS_CONFIG['unavailable'];
          const icon = RESOURCE_ICONS[res.type] || <span>🚨</span>;
          const label = RESOURCE_LABELS[res.type] || res.type;

          return (
            <div key={res.type} className={`border rounded-xl p-3.5 text-xs ${res.available_count > 0 ? 'border-emerald-100 bg-emerald-50/30' : 'border-slate-100 bg-slate-50/30'}`}>
              <div className="flex items-center gap-2 mb-2">
                <span>{icon}</span>
                <span className="font-bold text-slate-900">{label}</span>
              </div>
              <div className="space-y-1">
                <div className="flex justify-between">
                  <span className="text-slate-500">Available</span>
                  <span className={`font-bold ${res.available_count > 0 ? 'text-emerald-600' : 'text-red-500'}`}>
                    {res.available_count}/{res.total}
                  </span>
                </div>
                {res.nearest && (
                  <div className="flex justify-between">
                    <span className="text-slate-500">Nearest</span>
                    <span className="font-semibold text-slate-700">{res.nearest.distance_km} km</span>
                  </div>
                )}
                <div className={`flex items-center gap-1 ${statusConf.color} font-semibold mt-1`}>
                  {statusConf.icon}
                  {res.nearest?.name || statusConf.label}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
