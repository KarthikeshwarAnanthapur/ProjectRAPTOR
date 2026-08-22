import React, { useEffect, useState } from 'react';
import { Clock, FileText, Activity, Shield, Users, Zap, Link, Radio } from 'lucide-react';

interface TimelineEvent {
  id: number;
  event_type: string;
  title: string;
  description: string | null;
  timestamp: string;
  metadata_json: string;
}

interface IncidentTimelineProps {
  incidentId: number;
  apiBase: string;
}

const EVENT_ICONS: Record<string, React.ReactNode> = {
  report_received: <Radio className="w-3.5 h-3.5 text-blue-600" />,
  evidence_uploaded: <FileText className="w-3.5 h-3.5 text-purple-600" />,
  pipeline_analyzed: <Activity className="w-3.5 h-3.5 text-emerald-600" />,
  severity_changed: <Zap className="w-3.5 h-3.5 text-orange-600" />,
  claims_extracted: <Shield className="w-3.5 h-3.5 text-blue-600" />,
  rag_retrieved: <FileText className="w-3.5 h-3.5 text-indigo-600" />,
  operator_action: <Users className="w-3.5 h-3.5 text-slate-600" />,
  dedup_linked: <Link className="w-3.5 h-3.5 text-yellow-600" />,
};

const EVENT_COLORS: Record<string, string> = {
  report_received: 'border-blue-200 bg-blue-50',
  evidence_uploaded: 'border-purple-200 bg-purple-50',
  pipeline_analyzed: 'border-emerald-200 bg-emerald-50',
  severity_changed: 'border-orange-200 bg-orange-50',
  claims_extracted: 'border-blue-200 bg-blue-50',
  rag_retrieved: 'border-indigo-200 bg-indigo-50',
  operator_action: 'border-slate-200 bg-slate-50',
  dedup_linked: 'border-yellow-200 bg-yellow-50',
};

export function IncidentTimeline({ incidentId, apiBase }: IncidentTimelineProps) {
  const [events, setEvents] = useState<TimelineEvent[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetch(`${apiBase}/incidents/${incidentId}/timeline`)
      .then(r => r.json())
      .then(data => { setEvents(Array.isArray(data) ? data : []); setLoading(false); })
      .catch(() => setLoading(false));
  }, [incidentId]);

  if (loading) return (
    <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm">
      <div className="animate-pulse h-4 bg-slate-100 rounded w-1/3 mb-4" />
      <div className="space-y-3">
        {[1,2,3,4].map(i => <div key={i} className="h-14 bg-slate-50 rounded-xl" />)}
      </div>
    </div>
  );

  return (
    <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm">
      <h3 className="font-bold text-slate-900 flex items-center gap-2 mb-4">
        <Clock className="w-5 h-5 text-slate-600" />
        Incident Timeline ({events.length} events)
      </h3>

      {events.length === 0 ? (
        <div className="text-center py-8 border-2 border-dashed border-slate-100 rounded-xl">
          <Clock className="w-8 h-8 text-slate-200 mx-auto mb-2" />
          <p className="text-xs text-slate-400">No timeline events yet. Submit this incident to the pipeline.</p>
        </div>
      ) : (
        <div className="relative">
          {/* Vertical line */}
          <div className="absolute left-[19px] top-0 bottom-0 w-px bg-slate-100" />

          <div className="space-y-3">
            {events.map((event) => {
              const icon = EVENT_ICONS[event.event_type] || <Clock className="w-3.5 h-3.5 text-slate-400" />;
              const colorClass = EVENT_COLORS[event.event_type] || 'border-slate-200 bg-slate-50';

              return (
                <div key={event.id} className="flex gap-3 relative">
                  {/* Icon dot */}
                  <div className={`w-10 h-10 rounded-xl border flex items-center justify-center shrink-0 z-10 ${colorClass}`}>
                    {icon}
                  </div>
                  {/* Content */}
                  <div className="flex-1 min-w-0 pt-0.5">
                    <p className="text-xs font-bold text-slate-900 leading-snug">{event.title}</p>
                    {event.description && (
                      <p className="text-[11px] text-slate-500 mt-0.5 leading-relaxed">{event.description}</p>
                    )}
                    <p className="text-[10px] text-slate-400 mt-1">
                      {new Date(event.timestamp).toLocaleString([], { hour: '2-digit', minute: '2-digit', month: 'short', day: 'numeric' })}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
