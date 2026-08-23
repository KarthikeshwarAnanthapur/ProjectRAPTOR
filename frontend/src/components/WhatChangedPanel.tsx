import { useEffect, useState } from 'react';
import { Minus, ArrowRight, GitCompare } from 'lucide-react';

interface WhatChangedData {
  incident_id: number;
  has_changes: boolean;
  severity_changed: boolean;
  severity_from: string | null;
  severity_to: string | null;
  confidence_changed: boolean;
  confidence_from: number | null;
  confidence_to: number | null;
  priority_changed: boolean;
  priority_from: string | null;
  priority_to: string | null;
  people_count_changed: boolean;
  people_from: number | null;
  people_to: number | null;
  new_evidence_count: number;
  new_claims_count: number;
  escalation_reason: string | null;
  ai_summary: string;
}

interface WhatChangedPanelProps {
  incidentId: number;
  apiBase: string;
}

function ChangeRow({ label, from, to }: { label: string; from: string | number | null; to: string | number | null }) {
  const increased = typeof from === 'number' && typeof to === 'number' ? to > from : false;
  return (
    <div className="flex items-center gap-3 text-xs py-2 border-b border-slate-100 last:border-0">
      <span className="text-slate-500 w-28 shrink-0">{label}</span>
      <span className="font-semibold text-slate-700">{from ?? '—'}</span>
      <ArrowRight className="w-3 h-3 text-slate-400 shrink-0" />
      <span className={`font-bold ${increased ? 'text-orange-600' : 'text-emerald-600'}`}>{to ?? '—'}</span>
    </div>
  );
}

export function WhatChangedPanel({ incidentId, apiBase }: WhatChangedPanelProps) {
  const [data, setData] = useState<WhatChangedData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetch(`${apiBase}/incidents/${incidentId}/changes`)
      .then(r => r.json())
      .then(d => { setData(d); setLoading(false); })
      .catch(() => setLoading(false));
  }, [incidentId]);

  if (loading) return (
    <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm">
      <div className="animate-pulse h-4 bg-slate-100 rounded w-1/3 mb-4" />
      <div className="h-24 bg-slate-50 rounded-xl" />
    </div>
  );

  if (!data) return null;

  return (
    <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm">
      <h3 className="font-bold text-slate-900 flex items-center gap-2 mb-4">
        <GitCompare className="w-5 h-5 text-slate-600" />
        What Changed
      </h3>

      {!data.has_changes ? (
        <div className="space-y-4">
          <div className="text-center py-5 border-2 border-dashed border-slate-100 rounded-xl bg-slate-50/50">
            <Minus className="w-6 h-6 text-slate-300 mx-auto mb-1.5" />
            <p className="text-xs font-medium text-slate-500">No delta changes detected since initial AI assessment.</p>
            <p className="text-[11px] text-slate-400 mt-0.5">Incident parameters are currently stable.</p>
          </div>

          <div className="bg-slate-50 border border-slate-100 rounded-xl p-4 space-y-2">
            <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">Current Assessed Parameters</h4>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="bg-white p-2.5 rounded-lg border border-slate-100">
                <span className="text-slate-400 block text-[10px] font-semibold uppercase">Evidence Files</span>
                <span className="font-bold text-slate-800 text-sm">{data.new_evidence_count} attached</span>
              </div>
              <div className="bg-white p-2.5 rounded-lg border border-slate-100">
                <span className="text-slate-400 block text-[10px] font-semibold uppercase">Claims Recorded</span>
                <span className="font-bold text-slate-800 text-sm">{data.new_claims_count} active</span>
              </div>
            </div>
          </div>

          {data.ai_summary && (
            <div className="text-xs text-slate-600 bg-blue-50/60 border border-blue-100 rounded-xl p-3.5 leading-relaxed">
              <strong className="text-blue-900 block mb-1">Assessment Summary:</strong>
              {data.ai_summary}
            </div>
          )}
        </div>
      ) : (
        <div className="space-y-3">
          <div className="bg-slate-50 border border-slate-100 rounded-xl p-3">
            {data.severity_changed && <ChangeRow label="Severity" from={data.severity_from} to={data.severity_to} />}
            {data.confidence_changed && (
              <ChangeRow 
                label="Confidence" 
                from={data.confidence_from !== null ? `${Math.round(data.confidence_from * 100)}%` : null}
                to={data.confidence_to !== null ? `${Math.round(data.confidence_to * 100)}%` : null}
              />
            )}
            {data.priority_changed && <ChangeRow label="Priority" from={data.priority_from} to={data.priority_to} />}
            {data.people_count_changed && <ChangeRow label="People Detected" from={data.people_from} to={data.people_to} />}
          </div>

          {data.escalation_reason && (
            <div className="bg-orange-50 border border-orange-100 rounded-xl p-3 text-xs text-orange-700">
              <strong>Escalation Reason:</strong> {data.escalation_reason}
            </div>
          )}

          {data.ai_summary && (
            <div className="text-[11px] text-slate-500 bg-slate-50 border border-slate-100 rounded-xl p-3 leading-relaxed whitespace-pre-line">
              {data.ai_summary}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
