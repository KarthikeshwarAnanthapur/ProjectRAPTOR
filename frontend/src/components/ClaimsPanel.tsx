import React, { useEffect, useState } from 'react';
import { ShieldCheck, ShieldX, ShieldAlert, Shield, AlertTriangle } from 'lucide-react';

interface Claim {
  id: number;
  text: string;
  status: string;
  confidence: number;
  supporting_evidence: string;
  contradicting_evidence: string;
  source_count: number;
  explanation: string | null;
}

interface ClaimsPanelProps {
  incidentId: number;
  apiBase: string;
}

const STATUS_CONFIG: Record<string, { label: string; color: string; bgColor: string; borderColor: string; icon: React.ReactNode }> = {
  SUPPORTED: {
    label: 'Supported',
    color: 'text-emerald-700',
    bgColor: 'bg-emerald-50',
    borderColor: 'border-emerald-200',
    icon: <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />
  },
  PARTIALLY_SUPPORTED: {
    label: 'Partial',
    color: 'text-yellow-700',
    bgColor: 'bg-yellow-50',
    borderColor: 'border-yellow-200',
    icon: <ShieldAlert className="w-3.5 h-3.5 text-yellow-600" />
  },
  CONFLICTING: {
    label: 'Conflicting',
    color: 'text-red-700',
    bgColor: 'bg-red-50',
    borderColor: 'border-red-200',
    icon: <ShieldX className="w-3.5 h-3.5 text-red-600" />
  },
  UNVERIFIED: {
    label: 'Unverified',
    color: 'text-slate-600',
    bgColor: 'bg-slate-50',
    borderColor: 'border-slate-200',
    icon: <Shield className="w-3.5 h-3.5 text-slate-400" />
  },
  INSUFFICIENT_EVIDENCE: {
    label: 'Insufficient',
    color: 'text-slate-500',
    bgColor: 'bg-slate-50',
    borderColor: 'border-slate-200',
    icon: <AlertTriangle className="w-3.5 h-3.5 text-slate-400" />
  }
};

export function ClaimsPanel({ incidentId, apiBase }: ClaimsPanelProps) {
  const [claims, setClaims] = useState<Claim[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetch(`${apiBase}/incidents/${incidentId}/claims`)
      .then(r => r.json())
      .then(data => { setClaims(Array.isArray(data) ? data : []); setLoading(false); })
      .catch(() => setLoading(false));
  }, [incidentId]);

  const supported = claims.filter(c => c.status === 'SUPPORTED').length;
  const conflicting = claims.filter(c => c.status === 'CONFLICTING').length;
  const partial = claims.filter(c => c.status === 'PARTIALLY_SUPPORTED').length;
  const unverified = claims.filter(c => c.status === 'UNVERIFIED' || c.status === 'INSUFFICIENT_EVIDENCE').length;

  if (loading) return (
    <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm">
      <div className="animate-pulse h-4 bg-slate-100 rounded w-1/3 mb-4" />
      <div className="space-y-2">
        {[1,2,3].map(i => <div key={i} className="h-12 bg-slate-50 rounded-xl" />)}
      </div>
    </div>
  );

  return (
    <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm">
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-bold text-slate-900 flex items-center gap-2">
          <ShieldCheck className="w-5 h-5 text-blue-600" />
          Claim-Level Verification ({claims.length})
        </h3>
        <div className="flex gap-2 text-[10px] font-bold">
          {supported > 0 && <span className="px-2 py-0.5 bg-emerald-50 text-emerald-700 border border-emerald-200 rounded-full">{supported} Supported</span>}
          {conflicting > 0 && <span className="px-2 py-0.5 bg-red-50 text-red-700 border border-red-200 rounded-full">{conflicting} Conflicting</span>}
          {partial > 0 && <span className="px-2 py-0.5 bg-yellow-50 text-yellow-700 border border-yellow-200 rounded-full">{partial} Partial</span>}
          {unverified > 0 && <span className="px-2 py-0.5 bg-slate-100 text-slate-600 border border-slate-200 rounded-full">{unverified} Unverified</span>}
        </div>
      </div>

      {claims.length === 0 ? (
        <div className="text-center py-8 border-2 border-dashed border-slate-100 rounded-xl">
          <Shield className="w-8 h-8 text-slate-200 mx-auto mb-2" />
          <p className="text-xs text-slate-400">No claims extracted yet. Upload evidence and run the pipeline.</p>
        </div>
      ) : (
        <div className="space-y-2">
          {claims.map(claim => {
            const config = STATUS_CONFIG[claim.status] || STATUS_CONFIG['UNVERIFIED'];
            let supportingList: string[] = [];
            let contradictingList: string[] = [];
            try { supportingList = JSON.parse(claim.supporting_evidence || '[]'); } catch {}
            try { contradictingList = JSON.parse(claim.contradicting_evidence || '[]'); } catch {}

            return (
              <details key={claim.id} className={`border rounded-xl text-xs group ${config.borderColor} ${config.bgColor}`}>
                <summary className="p-3 flex items-center gap-3 cursor-pointer list-none">
                  <div className="flex items-center gap-2 flex-1 min-w-0">
                    {config.icon}
                    <span className="font-semibold text-slate-800 truncate">{claim.text}</span>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <span className={`px-1.5 py-0.5 rounded text-[9px] font-black uppercase ${config.bgColor} ${config.color} border ${config.borderColor}`}>
                      {config.label}
                    </span>
                    <span className="text-[9px] font-bold text-slate-500">{Math.round(claim.confidence * 100)}% conf</span>
                    <span className="text-[10px] text-slate-400 group-open:rotate-180 transition-transform">▼</span>
                  </div>
                </summary>
                <div className="px-3 pb-3 pt-1 border-t border-current/10 space-y-2">
                  {claim.explanation && (
                    <p className="text-[11px] text-slate-600 italic">{claim.explanation}</p>
                  )}
                  {supportingList.length > 0 && (
                    <div>
                      <span className="text-[9px] uppercase font-black text-emerald-600 block mb-1">Supporting Evidence</span>
                      {supportingList.map((s, i) => (
                        <p key={i} className="text-[11px] text-emerald-700 bg-emerald-50/50 rounded px-2 py-0.5">✓ {s}</p>
                      ))}
                    </div>
                  )}
                  {contradictingList.length > 0 && (
                    <div>
                      <span className="text-[9px] uppercase font-black text-red-600 block mb-1">Contradicting Evidence</span>
                      {contradictingList.map((c, i) => (
                        <p key={i} className="text-[11px] text-red-700 bg-red-50/50 rounded px-2 py-0.5">✗ {c}</p>
                      ))}
                    </div>
                  )}
                  <p className="text-[10px] text-slate-400">{claim.source_count} source(s) referencing this claim</p>
                </div>
              </details>
            );
          })}
        </div>
      )}
    </div>
  );
}
