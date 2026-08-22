import React, { useState, useEffect } from 'react';
import { 
  AlertTriangle, 
  Layers, 
  MapPin, 
  Clock, 
  Upload, 
  Activity, 
  ShieldAlert, 
  PlusCircle, 
  Search, 
  CheckCircle2,
  HardDrive,
  Users,
  Compass,
  ArrowRight,
  RefreshCw,
  Eye,
  Edit2,
  Trash2,
  X
} from 'lucide-react';
import { IncidentMap } from './components/IncidentMap';

const API_BASE = 'http://localhost:8000/api';

// Interface definitions
interface Evidence {
  id: number;
  incident_id: number;
  type: string;
  file_path: string;
  source: string;
  analysis: string;
  confidence: number;
  created_at: string;
}

interface Incident {
  id: number;
  incident_type: string;
  description: string;
  latitude: number;
  longitude: number;
  timestamp: string;
  severity: string;
  severity_score: number;
  priority: string;
  confidence: number;
  verification_status: string;
  status: string;
  people_detected: number;
  people_reported: number;
  possible_trapped: boolean;
  verification_explanation?: string;
  confidence_explanation?: string;
  ai_observations?: string;
  recommendation?: string;
  demo_mode?: boolean;
  created_at: string;
  updated_at: string;
  evidence: Evidence[];
}

const subTypesMap: Record<string, string[]> = {
  'Fire': ['Building Fire', 'Electrical Fire', 'Industrial Fire', 'School Fire'],
  'Hazardous Spill': ['Chemical Spill', 'Toxic Gas Leak', 'Fuel Leak'],
  'Medical Emergency': ['Hospital Emergency', 'Medical Crisis / Outbreak'],
  'Vehicle Accident': ['Major Road Accident', 'Railway Accident'],
  'Civil Unrest': ['Crowd Crush / Stampede', 'Civil Unrest / Riot'],
  'Natural Disaster': ['Flash Flood', 'Tree / Road Obstruction', 'Storm Damage']
};

export default function App() {
  const [view, setView] = useState<'dashboard' | 'incidents' | 'submit'>('dashboard');
  const [selectedIncidentId, setSelectedIncidentId] = useState<number | null>(null);
  
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshingRec, setRefreshingRec] = useState(false);
  const [metricModal, setMetricModal] = useState<{
    isOpen: boolean;
    metricType: 'total' | 'critical' | 'trapped' | 'active';
  } | null>(null);

  // Form states for creating incident
  const [newIncident, setNewIncident] = useState({
    incident_type: 'Fire',
    description: '',
    latitude: 37.7749,
    longitude: -122.4194,
    timestamp: new Date().toISOString().substring(0, 16),
    demo_mode: false
  });

  // Domain selection & creation video states
  const [selectedDomain, setSelectedDomain] = useState('Fire');
  const [selectedSubType, setSelectedSubType] = useState('Building Fire');
  const [manualDomain, setManualDomain] = useState('');
  const [incidentVideo, setIncidentVideo] = useState<File | null>(null);

  // Evidence file upload states
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadSource, setUploadSource] = useState('Civilian Upload');
  const [uploading, setUploading] = useState(false);

  // Edit modal states
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [editingIncidentId, setEditingIncidentId] = useState<number | null>(null);
  const [editDomain, setEditDomain] = useState('Fire');
  const [editSubType, setEditSubType] = useState('Building Fire');
  const [editManualDomain, setEditManualDomain] = useState('');
  const [editDescription, setEditDescription] = useState('');
  const [editLatitude, setEditLatitude] = useState(37.7749);
  const [editLongitude, setEditLongitude] = useState(-122.4194);
  const [editStatus, setEditStatus] = useState('active');
  const [editPriority, setEditPriority] = useState('P2');
  const [savingEdit, setSavingEdit] = useState(false);

  const openEditModal = (inc: Incident) => {
    setEditingIncidentId(inc.id);
    setEditDescription(inc.description || '');
    setEditLatitude(inc.latitude);
    setEditLongitude(inc.longitude);
    setEditStatus(inc.status || 'active');
    setEditPriority(inc.priority || 'P2');
    
    let foundDomain = 'Other';
    let foundSub = inc.incident_type;
    for (const [dom, subs] of Object.entries(subTypesMap)) {
      if (subs.includes(inc.incident_type)) {
        foundDomain = dom;
        foundSub = inc.incident_type;
        break;
      }
    }
    if (foundDomain !== 'Other') {
      setEditDomain(foundDomain);
      setEditSubType(foundSub);
      setEditManualDomain('');
    } else {
      setEditDomain('Other');
      setEditSubType('Other');
      setEditManualDomain(inc.incident_type);
    }
    setIsEditModalOpen(true);
  };

  const handleSaveEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingIncidentId) return;
    setSavingEdit(true);
    try {
      const finalType = editDomain === 'Other' ? (editManualDomain || 'Other Incident') : editSubType;
      const payload = {
        incident_type: finalType,
        description: editDescription,
        latitude: editLatitude,
        longitude: editLongitude,
        status: editStatus,
        priority: editPriority
      };

      const res = await fetch(`${API_BASE}/incidents/${editingIncidentId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      if (!res.ok) throw new Error('Failed to update incident');
      const updatedInc: Incident = await res.json();

      setIncidents(prev => prev.map(inc => inc.id === updatedInc.id ? updatedInc : inc));
      setIsEditModalOpen(false);
      setEditingIncidentId(null);
    } catch (err: any) {
      alert(err.message || 'Error updating incident');
    } finally {
      setSavingEdit(false);
    }
  };

  const handleDeleteIncident = async (id: number, typeName: string) => {
    if (!window.confirm(`Are you sure you want to delete Incident #${id} (${typeName})? This action cannot be undone.`)) {
      return;
    }
    try {
      const res = await fetch(`${API_BASE}/incidents/${id}`, { method: 'DELETE' });
      if (!res.ok) throw new Error('Failed to delete incident');
      setIncidents(prev => prev.filter(inc => inc.id !== id));
      if (selectedIncidentId === id) {
        setSelectedIncidentId(null);
      }
    } catch (err: any) {
      alert(err.message || 'Error deleting incident');
    }
  };

  // Search & filter states
  const [searchTerm, setSearchTerm] = useState('');
  const [filterSeverity, setFilterSeverity] = useState('all');
  const [filterStatus, setFilterStatus] = useState('all');
  const [mapCenter, setMapCenter] = useState<[number, number]>([37.7749, -122.4194]);
  const [mapZoom, setMapZoom] = useState<number>(10);
  const [userLocation, setUserLocation] = useState<[number, number] | null>(null);

  // Fetch all incidents
  const fetchIncidents = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/incidents`);
      if (!res.ok) throw new Error('Failed to retrieve incidents');
      const data = await res.json();
      setIncidents(data);
      setError(null);
    } catch (err: any) {
      setError(err.message || 'Error connecting to backend API');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchIncidents();
    
    // Retrieve user GPS location to center threat map
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (position) => {
          const lat = position.coords.latitude;
          const lon = position.coords.longitude;
          setMapCenter([lat, lon]);
          setMapZoom(13);
          setUserLocation([lat, lon]);
          setNewIncident(prev => ({
            ...prev,
            latitude: lat,
            longitude: lon
          }));
        },
        (error) => {
          console.warn("Geolocation permission check failed/denied:", error);
        }
      );
    }

    // Auto-refresh incidents every 5 seconds so background seed runs update live!
    const interval = setInterval(() => {
      fetchIncidents();
    }, 5000);

    return () => clearInterval(interval);
  }, []);

  const handleCreateIncident = async (e: React.FormEvent) => {
    e.preventDefault();
    setUploading(true);
    try {
      const finalIncidentType = selectedDomain === 'Other' ? (manualDomain || 'Other Incident') : selectedSubType;
      
      const res = await fetch(`${API_BASE}/incidents`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...newIncident,
          incident_type: finalIncidentType,
          timestamp: new Date(newIncident.timestamp).toISOString()
        })
      });
      if (!res.ok) throw new Error('Failed to create incident');
      const created = await res.json();
      
      let finalCreatedIncident = created;
      if (incidentVideo) {
        const formData = new FormData();
        formData.append('file', incidentVideo);
        formData.append('source', 'Civilian Upload');
        
        const uploadRes = await fetch(`${API_BASE}/incidents/${created.id}/evidence`, {
          method: 'POST',
          body: formData
        });
        if (!uploadRes.ok) {
          console.error('Failed to upload creation video');
        } else {
          // Fetch updated incident from the database reflecting pipeline analysis
          const updatedRes = await fetch(`${API_BASE}/incidents/${created.id}`);
          if (updatedRes.ok) {
            finalCreatedIncident = await updatedRes.json();
          }
        }
      }
      
      setIncidents([finalCreatedIncident, ...incidents]);
      setView('dashboard');
      setSelectedIncidentId(finalCreatedIncident.id);
      
      // Reset form states
      setNewIncident({
        incident_type: 'Fire',
        description: '',
        latitude: 37.7749,
        longitude: -122.4194,
        timestamp: new Date().toISOString().substring(0, 16),
        demo_mode: false
      });
      setSelectedDomain('Fire');
      setSelectedSubType('Building Fire');
      setManualDomain('');
      setIncidentVideo(null);
    } catch (err: any) {
      alert(err.message || 'Error creating incident');
    } finally {
      setUploading(false);
    }
  };

  const handleUploadEvidence = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedIncidentId || !uploadFile) return;
    setUploading(true);

    const formData = new FormData();
    formData.append('file', uploadFile);
    formData.append('source', uploadSource);

    try {
      const res = await fetch(`${API_BASE}/incidents/${selectedIncidentId}/evidence`, {
        method: 'POST',
        body: formData
      });
      if (!res.ok) {
        const errorDetail = await res.json();
        throw new Error(errorDetail.detail || 'Failed to upload evidence');
      }
      // Refresh incidents to include new evidence
      await fetchIncidents();
      setUploadFile(null);
      alert('Evidence uploaded successfully!');
    } catch (err: any) {
      alert(err.message || 'Error uploading evidence');
    } finally {
      setUploading(false);
    }
  };

  const handleRefreshRecommendation = async (incidentId: number) => {
    setRefreshingRec(true);
    try {
      const res = await fetch(`${API_BASE}/incidents/${incidentId}/recommend`, {
        method: 'POST'
      });
      if (!res.ok) throw new Error('Failed to refresh recommendations');
      
      // Update selectedIncident in UI immediately by fetching fresh list
      const listRes = await fetch(`${API_BASE}/incidents`);
      if (listRes.ok) {
        const data = await listRes.json();
        setIncidents(data);
      }
      
      alert('RAG Decision Support Recommendations refreshed successfully!');
    } catch (err: any) {
      alert(err.message || 'Error refreshing recommendations');
    } finally {
      setRefreshingRec(false);
    }
  };

  const selectedIncident = incidents.find(i => i.id === selectedIncidentId);

  // Computed metrics
  const activeIncidents = incidents.filter(i => (i.status || '').toLowerCase() === 'active');
  const criticalThreats = incidents.filter(i => {
    const sev = (i.severity || '').toLowerCase();
    return sev === 'critical' || sev === 'high';
  });
  const trappedCount = incidents.filter(i => i.possible_trapped).length;
  
  // Filter incidents for table
  const filteredIncidents = incidents.filter(inc => {
    const matchesSearch = 
      inc.incident_type.toLowerCase().includes(searchTerm.toLowerCase()) ||
      (inc.description || '').toLowerCase().includes(searchTerm.toLowerCase());
    
    const matchesSeverity = filterSeverity === 'all' || inc.severity.toLowerCase() === filterSeverity.toLowerCase();
    const matchesStatus = filterStatus === 'all' || inc.status.toLowerCase() === filterStatus.toLowerCase();
    return matchesSearch && matchesSeverity && matchesStatus;
  });

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen bg-slate-50 gap-3">
        <RefreshCw className="w-8 h-8 text-red-600 animate-spin" />
        <span className="text-xs font-bold text-slate-400 uppercase tracking-widest">Loading Tactical Feeds</span>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-800 font-sans">
      {/* Sidebar navigation */}
      <aside className="w-64 bg-white border-r border-slate-200/80 flex flex-col justify-between shrink-0">
        <div>
          {/* RAPTOR Logo */}
          <div className="p-6 border-b border-slate-100 flex items-center gap-3">
            <div className="bg-slate-950 text-white p-2.5 rounded-xl shadow-sm">
              {/* Sleek Minimalist Geometric Velociraptor Dinosaur Head Profile */}
              <svg className="w-5 h-5 fill-none stroke-current" strokeWidth="2.5" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" d="M3 14c2.5-1.5 5.5-2 8.5-1.5 1.5.3 3 .8 4.5 1.5 2 1 4 2 6 .5.5-1.5.5-3.5 0-5s-2-2.5-3.5-3c-3-1-6.5-1.5-9.5-1-2 .3-4 .8-5.5 2.5C2.5 9.5 2 11.5 3 14z" />
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 7.5a1 1 0 100-2 1 1 0 000 2zM15 15.5l-4-2" />
              </svg>
            </div>
            <div>
              <h1 className="font-black text-xl tracking-wider text-slate-900 leading-none">RAPTOR</h1>
              <span className="text-[10px] text-slate-400 font-bold uppercase tracking-widest">Tactical Support</span>
            </div>
          </div>

          <nav className="p-4 space-y-1">
            <button 
              onClick={() => { setView('dashboard'); setSelectedIncidentId(null); }}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-semibold transition-all ${
                view === 'dashboard' && !selectedIncidentId
                  ? 'bg-slate-100 text-slate-900 shadow-sm' 
                  : 'text-slate-500 hover:text-slate-900 hover:bg-slate-50'
              }`}
            >
              <Activity className="w-4 h-4 text-red-600" />
              Intelligence Center
            </button>
            <button 
              onClick={() => { setView('incidents'); setSelectedIncidentId(null); }}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-semibold transition-all ${
                view === 'incidents'
                  ? 'bg-slate-100 text-slate-900 shadow-sm' 
                  : 'text-slate-500 hover:text-slate-900 hover:bg-slate-50'
              }`}
            >
              <Layers className="w-4 h-4 text-orange-600" />
              Incidents Registry
            </button>
            <button 
              onClick={() => setView('submit')}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-semibold transition-all ${
                view === 'submit'
                  ? 'bg-slate-100 text-slate-900 shadow-sm' 
                  : 'text-slate-500 hover:text-slate-900 hover:bg-slate-50'
              }`}
            >
              <PlusCircle className="w-4 h-4 text-emerald-600" />
              Create Incident
            </button>
          </nav>
        </div>

        {/* Connection status card */}
        <div className="p-4 border-t border-slate-100">
          <div className="bg-slate-50 rounded-xl p-3.5 border border-slate-200/60">
            <div className="flex items-center justify-between mb-2">
              <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">System State</span>
              <span className={`h-2 w-2 rounded-full ${error ? 'bg-red-500' : 'bg-emerald-500 animate-pulse'}`}></span>
            </div>
            <p className="text-xs font-semibold text-slate-700">
              {error ? 'API Offline' : 'Core Node Connected'}
            </p>
            <p className="text-[10px] text-slate-400 mt-1">RAPTOR v2.0 — Hackathon Build</p>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col min-w-0 overflow-y-auto">
        <header className="h-16 border-b border-slate-200 bg-white px-8 flex items-center justify-between shrink-0">
          <div className="flex items-center gap-2">
            <span className="text-xs bg-slate-100 text-slate-600 font-bold px-2 py-0.5 rounded uppercase tracking-wider">
              {view.toUpperCase()}
            </span>
            {selectedIncident && (
              <>
                <ArrowRight className="w-3 h-3 text-slate-400" />
                <span className="text-sm font-semibold text-slate-900">
                  Incident #{selectedIncident.id} ({selectedIncident.incident_type})
                </span>
              </>
            )}
          </div>
          <button 
            onClick={fetchIncidents}
            className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 border border-slate-200 text-slate-700 font-bold rounded-lg text-xs transition-all flex items-center gap-1.5"
            title="Refresh Intelligence Data"
          >
            <RefreshCw className="w-3.5 h-3.5 text-slate-600" />
            <span>Refresh Data</span>
          </button>
        </header>

        <div className="p-8 space-y-6 max-w-7xl w-full mx-auto">
          {/* Main Views Router */}
          {selectedIncident ? (() => {
            let aiObs = {
              fire_detected: false,
              smoke_detected: false,
              people_detected: 0,
              vehicles_detected: 0,
              location_details: "unknown",
              evacuation_observed: false,
              confidence_factors: [] as string[],
              verification_conflicts: [] as string[],
              group_gathering_detected: false,
              group_gathering_details: ""
            };
            try {
              if (selectedIncident.ai_observations) {
                aiObs = JSON.parse(selectedIncident.ai_observations);
              }
            } catch (e) {}

            let ragRec = {
              summary: "No recommendation generated.",
              recommendations: ["Ensure local protocols are loaded, and request manual RAG query refresh."],
              rationale: "",
              sources: [] as string[],
              retrieved_chunks: [] as Array<{ document_name: string; section: string; score: number; text: string }>
            };
            try {
              if (selectedIncident.recommendation) {
                ragRec = JSON.parse(selectedIncident.recommendation);
              }
            } catch (e) {}

            return (
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Left Column: Details & AI recommendations */}
                <div className="lg:col-span-2 space-y-6">
                  <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm">
                    <div className="flex justify-between items-start gap-4 mb-6">
                      <div>
                        <div className="flex items-center gap-3 flex-wrap">
                          <h2 className="text-2xl font-bold text-slate-900">{selectedIncident.incident_type}</h2>
                          <span className={`px-2.5 py-0.5 text-xs font-bold uppercase rounded-full ${
                            selectedIncident.severity === 'CRITICAL' ? 'bg-red-100 text-red-700 border border-red-200 animate-pulse' :
                            selectedIncident.severity === 'HIGH' ? 'bg-orange-100 text-orange-700 border border-orange-200' :
                            selectedIncident.severity === 'MEDIUM' ? 'bg-yellow-100 text-yellow-800 border border-yellow-200' :
                            'bg-blue-100 text-blue-700 border border-blue-200'
                          }`}>
                            {selectedIncident.severity}
                          </span>
                          <span className="px-2.5 py-0.5 text-xs font-bold uppercase rounded-full bg-slate-100 text-slate-700 border border-slate-200">
                            {selectedIncident.status}
                          </span>
                          {selectedIncident.demo_mode && (
                            <span className="px-2.5 py-0.5 text-xs font-black uppercase rounded-full bg-slate-950 text-white border border-slate-900 animate-pulse tracking-wide">
                              DEMO MODE ACTIVE
                            </span>
                          )}
                        </div>
                        <p className="text-xs text-slate-400 mt-1 flex items-center gap-1">
                          <Clock className="w-3.5 h-3.5" /> Registered: {new Date(selectedIncident.created_at).toLocaleString()}
                        </p>
                      </div>
                      <div className="flex flex-col items-end gap-2">
                        <button 
                          onClick={() => setSelectedIncidentId(null)}
                          className="px-4 py-2 text-xs font-bold text-slate-500 hover:text-slate-900 hover:bg-slate-100 rounded-lg transition-colors"
                        >
                          Back to Dashboard
                        </button>
                        {/* Human Operator Action Buttons */}
                        <div className="flex gap-2">
                          <button
                            onClick={async () => {
                              await fetch(`${API_BASE}/incidents/${selectedIncident.id}`, { method: 'PATCH', headers: {'Content-Type':'application/json'}, body: JSON.stringify({status:'acknowledged'}) }).catch(()=>{});
                              fetchIncidents();
                            }}
                            className="px-3 py-1.5 text-[10px] font-black uppercase tracking-wide bg-emerald-600 text-white rounded-lg hover:bg-emerald-700 transition-all"
                          >Acknowledge</button>
                          <button
                            onClick={async () => {
                              await fetch(`${API_BASE}/incidents/${selectedIncident.id}`, { method: 'PATCH', headers: {'Content-Type':'application/json'}, body: JSON.stringify({status:'escalated'}) }).catch(()=>{});
                              fetchIncidents();
                            }}
                            className="px-3 py-1.5 text-[10px] font-black uppercase tracking-wide bg-orange-500 text-white rounded-lg hover:bg-orange-600 transition-all"
                          >Escalate</button>
                          <button
                            onClick={async () => {
                              await fetch(`${API_BASE}/incidents/${selectedIncident.id}`, { method: 'PATCH', headers: {'Content-Type':'application/json'}, body: JSON.stringify({status:'resolved'}) }).catch(()=>{});
                              fetchIncidents();
                            }}
                            className="px-3 py-1.5 text-[10px] font-black uppercase tracking-wide bg-slate-900 text-white rounded-lg hover:bg-slate-700 transition-all"
                          >Resolve</button>
                          <button
                            onClick={() => openEditModal(selectedIncident)}
                            className="px-3 py-1.5 text-[10px] font-black uppercase tracking-wide bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-all flex items-center gap-1"
                          >
                            <Edit2 className="w-3 h-3" />
                            Edit
                          </button>
                          <button
                            onClick={() => handleDeleteIncident(selectedIncident.id, selectedIncident.incident_type)}
                            className="px-3 py-1.5 text-[10px] font-black uppercase tracking-wide bg-red-600 text-white rounded-lg hover:bg-red-700 transition-all flex items-center gap-1"
                          >
                            <Trash2 className="w-3 h-3" />
                            Delete
                          </button>
                        </div>
                      </div>
                    </div>

                    <div className="space-y-4">
                      <div>
                        <h4 className="text-[10px] uppercase font-bold text-slate-400 tracking-wider mb-1">Description</h4>
                        <p className="text-slate-700 bg-slate-50/80 border border-slate-100 rounded-xl p-4 text-sm leading-relaxed">
                          {selectedIncident.description || 'No description provided.'}
                        </p>
                      </div>

                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-2">
                        <div className="border border-slate-100 rounded-xl p-3 bg-slate-50/30">
                          <span className="text-[10px] text-slate-400 font-bold uppercase block mb-1">Trapped Status</span>
                          <span className={`text-xs font-bold flex items-center gap-1 ${selectedIncident.possible_trapped ? 'text-red-600' : 'text-slate-600'}`}>
                            {selectedIncident.possible_trapped ? 'Yes (Suspected)' : 'None Detected'}
                          </span>
                        </div>
                        <div className="border border-slate-100 rounded-xl p-3 bg-slate-50/30">
                          <span className="text-[10px] text-slate-400 font-bold uppercase block mb-1">People Reported</span>
                          <span className="text-xs font-bold text-slate-800">{selectedIncident.people_reported}</span>
                        </div>
                        <div className="border border-slate-100 rounded-xl p-3 bg-slate-50/30">
                          <span className="text-[10px] text-slate-400 font-bold uppercase block mb-1">AI Detected</span>
                          <span className="text-xs font-bold text-slate-800">{selectedIncident.people_detected}</span>
                        </div>
                        <div className="border border-slate-100 rounded-xl p-3 bg-slate-50/30">
                          <span className="text-[10px] text-slate-400 font-bold uppercase block mb-1">Severity Score</span>
                          <span className="text-xs font-bold text-slate-800">{selectedIncident.severity_score.toFixed(2)}</span>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* AI PIPELINE METRICS: VERIFICATION, CONFIDENCE, PRIORITY */}
                  <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm grid grid-cols-1 md:grid-cols-3 gap-6">
                    {/* Verification */}
                    <div className="space-y-2 border-r md:border-r-0 border-slate-100 md:pr-4">
                      <span className="text-[10px] text-slate-400 font-bold uppercase tracking-wider block">Verification Engine</span>
                      <span className={`px-2.5 py-1 text-xs font-bold uppercase rounded border inline-block ${
                        selectedIncident.verification_status === 'SUPPORTED' ? 'bg-emerald-50 text-emerald-700 border-emerald-200' :
                        selectedIncident.verification_status === 'PARTIALLY_VERIFIED' ? 'bg-yellow-50 text-yellow-800 border-yellow-200' :
                        selectedIncident.verification_status === 'CONFLICTING' ? 'bg-red-50 text-red-700 border-red-200 animate-pulse' :
                        selectedIncident.verification_status === 'LOW_CONFIDENCE' ? 'bg-orange-50 text-orange-700 border-orange-200' :
                        'bg-slate-50 text-slate-600 border-slate-200'
                      }`}>
                        {selectedIncident.verification_status}
                      </span>
                      <p className="text-[11px] text-slate-600 leading-relaxed mt-2 bg-slate-50/50 p-2.5 border border-slate-100 rounded-lg">
                        {selectedIncident.verification_explanation || "Pending evidence upload verification."}
                      </p>
                    </div>

                    {/* Confidence */}
                    <div className="space-y-2 border-r md:border-r-0 border-slate-100 md:pr-4">
                      <span className="text-[10px] text-slate-400 font-bold uppercase tracking-wider block">Confidence Rating</span>
                      <div className="flex items-center gap-2">
                        <div className="flex-1 bg-slate-100 h-2 rounded-full overflow-hidden">
                          <div 
                            className="bg-slate-900 h-full rounded-full transition-all duration-500" 
                            style={{ width: `${Math.round(selectedIncident.confidence * 100)}%` }}
                          />
                        </div>
                        <span className="text-sm font-bold text-slate-950">{Math.round(selectedIncident.confidence * 100)}%</span>
                      </div>
                      <p className="text-[11px] text-slate-500 leading-normal mt-1 bg-slate-50/50 p-2.5 border border-slate-100 rounded-lg">
                        {selectedIncident.confidence_explanation || "No confidence rating computed yet."}
                      </p>
                    </div>

                    {/* Dispatch Priority */}
                    <div className="space-y-2">
                      <span className="text-[10px] text-slate-400 font-bold uppercase tracking-wider block">Dispatch Priority Code</span>
                      <span className={`px-2.5 py-1 text-xs font-bold uppercase rounded border inline-block ${
                        selectedIncident.priority === 'P1' ? 'bg-red-600 text-white border-red-700 font-black' :
                        selectedIncident.priority === 'P2' ? 'bg-orange-500 text-white border-orange-600' :
                        'bg-slate-900 text-white border-slate-950'
                      }`}>
                        {selectedIncident.priority || "PENDING"}
                      </span>
                      <p className="text-[11px] text-slate-600 leading-relaxed mt-2 bg-slate-50/50 p-2.5 border border-slate-100 rounded-lg">
                        {selectedIncident.priority === 'P1' ? "Immediate dispatch: life safety threat suspected." :
                         selectedIncident.priority === 'P2' ? "High priority: deploy rapid support responders." :
                         "Routine dispatch: deploy monitor unit for situational check."}
                      </p>
                    </div>
                  </div>

                  {/* AI OBSERVATIONS FEED */}
                  <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm">
                    <h3 className="font-bold text-slate-900 mb-4 flex items-center gap-2">
                      <Compass className="w-5 h-5 text-slate-600" /> Perception Engine — Extracted Observations
                    </h3>
                    <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4 mb-4">
                      <div className="border border-slate-100 rounded-xl p-3.5 bg-slate-50/50 flex flex-col justify-between">
                        <span className="text-[10px] text-slate-400 font-bold uppercase block mb-1">Fire Status</span>
                        <span className={`text-xs font-bold ${aiObs.fire_detected ? 'text-red-600' : 'text-slate-500'}`}>
                          {aiObs.fire_detected ? "🔥 Active Flames" : "No Flames"}
                        </span>
                      </div>
                      <div className="border border-slate-100 rounded-xl p-3.5 bg-slate-50/50 flex flex-col justify-between">
                        <span className="text-[10px] text-slate-400 font-bold uppercase block mb-1">Smoke Status</span>
                        <span className={`text-xs font-bold ${aiObs.smoke_detected ? 'text-orange-600 animate-pulse' : 'text-slate-500'}`}>
                          {aiObs.smoke_detected ? "💨 Toxic Plumes" : "No Smoke"}
                        </span>
                      </div>
                      <div className="border border-slate-100 rounded-xl p-3.5 bg-slate-50/50 flex flex-col justify-between">
                        <span className="text-[10px] text-slate-400 font-bold uppercase block mb-1">Evacuation</span>
                        <span className="text-xs font-bold text-slate-800">
                          {aiObs.evacuation_observed ? "🚶 Active Evac" : "Static Scene"}
                        </span>
                      </div>
                      <div className="border border-slate-100 rounded-xl p-3.5 bg-slate-50/50 flex flex-col justify-between">
                        <span className="text-[10px] text-slate-400 font-bold uppercase block mb-1">Target Location</span>
                        <span className="text-xs font-bold text-slate-800 truncate uppercase">
                          {aiObs.location_details || "N/A"}
                        </span>
                      </div>
                      <div className="border border-slate-100 rounded-xl p-3.5 bg-slate-50/50 flex flex-col justify-between col-span-2 sm:col-span-1">
                        <span className="text-[10px] text-slate-400 font-bold uppercase block mb-1">Crowd Gathering</span>
                        <span className={`text-xs font-bold ${aiObs.group_gathering_detected ? 'text-indigo-600 animate-pulse' : 'text-slate-500'}`}>
                          {aiObs.group_gathering_detected ? "👥 Gathering Detected" : "Static Scene"}
                        </span>
                      </div>
                    </div>

                    {/* Severity Factor Breakdown */}
                    <div className="border-t border-slate-100 pt-4">
                      <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-2">Severity Factor Breakdown — {selectedIncident.severity}</span>
                      <div className="space-y-1.5">
                        {aiObs.fire_detected && (
                          <div className="flex justify-between items-center text-xs">
                            <span className="text-slate-600">🔥 Active fire / toxic smoke confirmed</span>
                            <span className="font-black text-red-600">+30 pts</span>
                          </div>
                        )}
                        {aiObs.smoke_detected && !aiObs.fire_detected && (
                          <div className="flex justify-between items-center text-xs">
                            <span className="text-slate-600">💨 Heavy smoke detected</span>
                            <span className="font-black text-orange-600">+15 pts</span>
                          </div>
                        )}
                        {selectedIncident.possible_trapped && (
                          <div className="flex justify-between items-center text-xs">
                            <span className="text-slate-600">🚨 Possible trapped individuals reported</span>
                            <span className="font-black text-red-600">+35 pts</span>
                          </div>
                        )}
                        {selectedIncident.people_detected > 5 && (
                          <div className="flex justify-between items-center text-xs">
                            <span className="text-slate-600">👥 Multiple people affected ({selectedIncident.people_detected} detected)</span>
                            <span className="font-black text-orange-500">+15 pts</span>
                          </div>
                        )}
                        {aiObs.group_gathering_detected && (
                          <div className="flex justify-between items-center text-xs">
                            <span className="text-slate-600">👥 Group gathering of members detected in video</span>
                            <span className="font-black text-indigo-600">+20 pts</span>
                          </div>
                        )}
                        {aiObs.verification_conflicts && aiObs.verification_conflicts.length > 0 && (
                          <div className="flex justify-between items-center text-xs">
                            <span className="text-slate-600">⚠️ Evidence conflicts detected ({aiObs.verification_conflicts.length})</span>
                            <span className="font-black text-yellow-600">−20 pts confidence</span>
                          </div>
                        )}
                        <div className="flex justify-between items-center text-xs border-t border-slate-100 pt-1.5 mt-1">
                          <span className="font-bold text-slate-900">Final Severity Score</span>
                          <span className="font-black text-slate-900">{(selectedIncident.severity_score * 100).toFixed(0)} / 100 → {selectedIncident.severity}</span>
                        </div>
                      </div>
                    </div>

                    {/* Group Gathering Details Alert */}
                    {aiObs.group_gathering_detected && aiObs.group_gathering_details && (
                      <div className="mt-3 border-t border-slate-100 pt-3">
                        <span className="text-[10px] uppercase font-bold text-indigo-500 tracking-wider block mb-2">👥 Group Gathering CV Analysis</span>
                        <div className="text-[11px] text-indigo-700 bg-indigo-50 border border-indigo-100 rounded-lg px-3 py-2 font-semibold">
                          {aiObs.group_gathering_details}
                        </div>
                      </div>
                    )}

                    {/* Contradiction Flags */}
                    {aiObs.verification_conflicts && aiObs.verification_conflicts.length > 0 && (
                      <div className="mt-3 border-t border-slate-100 pt-3">
                        <span className="text-[10px] uppercase font-bold text-red-500 tracking-wider block mb-2">⚠️ Detected Evidence Contradictions</span>
                        <div className="space-y-1.5">
                          {aiObs.verification_conflicts.map((conflict: string, i: number) => (
                            <div key={i} className="text-[11px] text-red-600 bg-red-50 border border-red-100 rounded-lg px-3 py-2">
                              {conflict}
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>

                  {/* AI / RAG DECISION SUPPORT PANEL */}
                  <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm space-y-5">
                    <div className="flex justify-between items-center flex-wrap gap-2 border-b border-slate-100 pb-4">
                      <div className="flex items-center gap-2">
                        <ShieldAlert className="w-5 h-5 text-red-600 animate-pulse" />
                        <h3 className="font-bold text-slate-900">RAG Decision Support Center</h3>
                      </div>
                      <button
                        onClick={() => handleRefreshRecommendation(selectedIncident.id)}
                        disabled={refreshingRec}
                        className="px-3 py-1.5 text-xs font-bold bg-slate-900 text-white rounded-lg hover:bg-slate-800 disabled:bg-slate-300 transition-all flex items-center gap-1"
                      >
                        {refreshingRec ? "Querying RAG..." : "Refresh RAG Prompt"}
                      </button>
                    </div>

                    {/* Grounded synthesis details */}
                    <div className="space-y-4">
                      <div className="bg-slate-50/80 border border-slate-200/80 rounded-xl p-4 space-y-3">
                        <div className="flex items-center gap-2">
                          <span className="text-xs bg-red-600 text-white font-extrabold px-2 py-0.5 rounded tracking-wide uppercase">Grounded SOP</span>
                          <span className="text-[11px] text-slate-500 font-bold uppercase tracking-wider">Suggested response considerations</span>
                        </div>
                        
                        <p className="text-xs text-slate-600 font-medium italic mb-2">
                          {ragRec.summary}
                        </p>

                        <ul className="space-y-2.5 text-xs text-slate-700 list-disc pl-5">
                          {ragRec.recommendations.map((rec, i) => (
                            <li key={i} className="leading-relaxed">
                              {rec}
                            </li>
                          ))}
                        </ul>

                        {ragRec.rationale && (
                          <div className="text-[11px] text-slate-500 border-t border-slate-200/50 pt-2.5 mt-2">
                            <strong>Rationale:</strong> {ragRec.rationale}
                          </div>
                        )}
                      </div>

                      {/* Retrieved Knowledge Base Chunks */}
                      <div className="space-y-2.5">
                        <h4 className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Retrieved Knowledge Base Protocols</h4>
                        {ragRec.retrieved_chunks && ragRec.retrieved_chunks.length > 0 ? (
                          <div className="space-y-2">
                            {ragRec.retrieved_chunks.map((chunk, i) => (
                              <div key={i} className="border border-slate-100 rounded-xl p-3 bg-slate-50/30 text-xs space-y-1.5">
                                <div className="flex justify-between items-center">
                                  <span className="font-bold text-slate-800">{chunk.document_name} • {chunk.section}</span>
                                  <span className="text-[10px] font-black text-emerald-600 bg-emerald-50 px-1.5 py-0.5 rounded border border-emerald-100">
                                    {chunk.score}% Relevance Match
                                  </span>
                                </div>
                                <p className="text-[11px] text-slate-500 leading-relaxed font-mono bg-white p-2 border border-slate-100 rounded-lg max-h-24 overflow-y-auto">
                                  {chunk.text}
                                </p>
                              </div>
                            ))}
                          </div>
                        ) : (
                          <div className="text-center py-4 border border-dashed border-slate-200 rounded-xl text-[11px] text-slate-400">
                            No retrieved protocol sources found. Refresh the RAG prompt to query the knowledge index.
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                </div>

                {/* Right Column: Map, Evidence Upload, Evidence list */}
                <div className="space-y-6">
                {/* Micro map container */}
                <div className="bg-white border border-slate-200/80 rounded-2xl p-4 shadow-sm h-64">
                  <IncidentMap 
                    incidents={[selectedIncident]} 
                    center={[selectedIncident.latitude, selectedIncident.longitude]}
                    zoom={14}
                  />
                </div>

                {/* Evidence Attachments Panel */}
                <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm">
                  <h3 className="font-bold text-slate-900 mb-4 flex items-center gap-2">
                    <HardDrive className="w-4.5 h-4.5 text-slate-500" /> Evidence Attachments ({selectedIncident.evidence.length})
                  </h3>

                  {selectedIncident.evidence.length === 0 ? (
                    <div className="text-center py-6 border-2 border-dashed border-slate-200 rounded-xl">
                      <span className="text-xs text-slate-400 block mb-1">No evidence attached yet</span>
                      <span className="text-[10px] text-slate-300">Upload images, video, audio or reports below.</span>
                    </div>
                  ) : (
                    <div className="space-y-2 max-h-72 overflow-y-auto mb-4">
                      {selectedIncident.evidence.map((ev) => {
                        let parsedAnalysis: Record<string, any> = { original_filename: 'File' };
                        try {
                          if (ev.analysis) parsedAnalysis = JSON.parse(ev.analysis);
                        } catch {}
                        const fname = parsedAnalysis.original_filename || ev.file_path.split('/').pop();

                        return (
                          <details key={ev.id} className="border border-slate-100 rounded-xl bg-slate-50/30 text-xs group">
                            <summary className="p-3 flex items-center justify-between gap-3 cursor-pointer list-none">
                              <div className="min-w-0 flex items-center gap-2">
                                <span className={`shrink-0 px-1.5 py-0.5 rounded text-[9px] font-black uppercase ${
                                  ev.type === 'image' ? 'bg-blue-100 text-blue-700' :
                                  ev.type === 'video' ? 'bg-purple-100 text-purple-700' :
                                  ev.type === 'audio' ? 'bg-emerald-100 text-emerald-700' :
                                  'bg-slate-100 text-slate-600'
                                }`}>{ev.type}</span>
                                <span className="font-bold text-slate-700 truncate">{fname}</span>
                              </div>
                              <div className="shrink-0 flex items-center gap-2">
                                {ev.type === 'image' && (
                                  <a href={`http://localhost:8000${ev.file_path}`} target="_blank" rel="noreferrer"
                                    className="text-blue-600 hover:text-blue-700 font-semibold flex items-center gap-0.5" onClick={e=>e.stopPropagation()}>
                                    <Eye className="w-3 h-3" /> View
                                  </a>
                                )}
                                <span className="text-[9px] font-bold text-emerald-600 bg-emerald-50 px-1.5 py-0.5 rounded">CONF {(ev.confidence * 100).toFixed(0)}%</span>
                                <span className="text-[10px] text-slate-400">▼</span>
                              </div>
                            </summary>
                            <div className="px-3 pb-3 border-t border-slate-100 mt-1 pt-2 space-y-1">
                              <span className="text-[9px] uppercase font-bold text-slate-400 block">AI Analysis</span>
                              {parsedAnalysis.people_detected !== undefined && <p className="text-slate-600">👥 People detected: <strong>{parsedAnalysis.people_detected}</strong></p>}
                              {parsedAnalysis.vehicles_detected !== undefined && <p className="text-slate-600">🚗 Vehicles detected: <strong>{parsedAnalysis.vehicles_detected}</strong></p>}
                              {parsedAnalysis.fire_detected !== undefined && <p className="text-slate-600">🔥 Fire: <strong>{parsedAnalysis.fire_detected ? 'Yes' : 'No'}</strong></p>}
                              {parsedAnalysis.smoke_detected !== undefined && <p className="text-slate-600">💨 Smoke: <strong>{parsedAnalysis.smoke_detected ? 'Yes' : 'No'}</strong></p>}
                              {parsedAnalysis.transcript && <p className="text-slate-600 italic">💬 "{parsedAnalysis.transcript}"</p>}
                              {parsedAnalysis.ai_engine_status && <p className="text-[10px] text-slate-400">Engine: {parsedAnalysis.ai_engine_status}</p>}
                              {parsedAnalysis.processing_status === 'completed' && !parsedAnalysis.people_detected && !parsedAnalysis.transcript && (
                                <p className="text-slate-400 italic">Analysis complete — no additional structured observations extracted.</p>
                              )}
                            </div>
                          </details>
                        );
                      })}
                    </div>
                  )}

                  {/* Upload Evidence Form */}
                  <form onSubmit={handleUploadEvidence} className="border-t border-slate-100 pt-4 space-y-3">
                    <h4 className="text-xs font-bold text-slate-700">Attach New Evidence</h4>
                    
                    <div>
                      <label className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-1">Source</label>
                      <select 
                        value={uploadSource} 
                        onChange={(e) => setUploadSource(e.target.value)}
                        className="w-full text-xs border border-slate-200 rounded-lg p-2 bg-white"
                      >
                        <option value="Civilian Upload">Civilian Upload</option>
                        <option value="Operator Feed">Operator Feed</option>
                        <option value="Aerial Drone">Aerial Drone</option>
                        <option value="Responder Bodycam">Responder Bodycam</option>
                      </select>
                    </div>

                    <div>
                      <label className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-1">Select File</label>
                      <input 
                        type="file" 
                        required
                        onChange={(e) => {
                          if (e.target.files && e.target.files[0]) {
                            setUploadFile(e.target.files[0]);
                          }
                        }}
                        className="w-full text-xs text-slate-500 file:mr-2 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-slate-100 file:text-slate-700 hover:file:bg-slate-200"
                      />
                    </div>

                    <button 
                      type="submit" 
                      disabled={uploading}
                      className="w-full bg-slate-900 hover:bg-slate-800 text-white py-2 px-3 rounded-lg text-xs font-bold transition-all flex items-center justify-center gap-1.5"
                    >
                      {uploading ? (
                        <>Uploading...</>
                      ) : (
                        <>
                          <Upload className="w-3.5 h-3.5" />
                          Upload Evidence
                        </>
                      )}
                    </button>
                  </form>
                </div>
              </div>
            </div>
            );
          })() : view === 'dashboard' ? (
            /* ==================================================
               INTELLIGENCE CENTER (DASHBOARD)
               ================================================== */
            <div className="space-y-6">
              {/* Metrics Grid */}
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <div 
                  onClick={() => setMetricModal({ isOpen: true, metricType: 'total' })}
                  className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-sm flex items-center gap-4 cursor-pointer hover:shadow-md hover:-translate-y-0.5 active:translate-y-0 transition-all duration-200"
                >
                  <div className="bg-blue-50 text-blue-600 p-3 rounded-xl">
                    <Layers className="w-6 h-6" />
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-400 uppercase font-bold tracking-wider">Total Reports</span>
                    <h3 className="text-2xl font-black text-slate-900">{incidents.length}</h3>
                  </div>
                </div>

                <div 
                  onClick={() => setMetricModal({ isOpen: true, metricType: 'critical' })}
                  className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-sm flex items-center gap-4 cursor-pointer hover:shadow-md hover:-translate-y-0.5 active:translate-y-0 transition-all duration-200"
                >
                  <div className="bg-red-50 text-red-600 p-3 rounded-xl">
                    <ShieldAlert className="w-6 h-6" />
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-400 uppercase font-bold tracking-wider">Critical/High Threats</span>
                    <h3 className="text-2xl font-black text-slate-900">{criticalThreats.length}</h3>
                  </div>
                </div>

                <div 
                  onClick={() => setMetricModal({ isOpen: true, metricType: 'trapped' })}
                  className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-sm flex items-center gap-4 cursor-pointer hover:shadow-md hover:-translate-y-0.5 active:translate-y-0 transition-all duration-200"
                >
                  <div className="bg-orange-50 text-orange-600 p-3 rounded-xl">
                    <Users className="w-6 h-6" />
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-400 uppercase font-bold tracking-wider">Trapped Incidents</span>
                    <h3 className="text-2xl font-black text-slate-900">{trappedCount}</h3>
                  </div>
                </div>

                <div 
                  onClick={() => setMetricModal({ isOpen: true, metricType: 'active' })}
                  className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-sm flex items-center gap-4 cursor-pointer hover:shadow-md hover:-translate-y-0.5 active:translate-y-0 transition-all duration-200"
                >
                  <div className="bg-emerald-50 text-emerald-600 p-3 rounded-xl">
                    <CheckCircle2 className="w-6 h-6" />
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-400 uppercase font-bold tracking-wider">Active Incidents</span>
                    <h3 className="text-2xl font-black text-slate-900">{activeIncidents.length}</h3>
                  </div>
                </div>
              </div>

              {/* Map & Recent Activities Split */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Left side: Interactive Map */}
                <div className="lg:col-span-2 bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm flex flex-col h-[500px]">
                  <div className="mb-4">
                    <h3 className="font-bold text-slate-900 flex items-center gap-1.5">
                      <Compass className="w-4.5 h-4.5 text-slate-600" /> Geographic Threat Assessment
                    </h3>
                    <p className="text-xs text-slate-400">Interactive situation awareness. Click markers to reveal incident actions.</p>
                  </div>
                  <div className="flex-1 min-h-0">
                    <IncidentMap 
                      incidents={incidents} 
                      onSelectIncident={(id) => setSelectedIncidentId(id)}
                      center={mapCenter}
                      zoom={mapZoom}
                      userLocation={userLocation}
                    />
                  </div>
                </div>

                {/* Right side: Urgent Notifications & Recent submissions */}
                <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm flex flex-col h-[500px]">
                  <div className="mb-4">
                    <h3 className="font-bold text-slate-900">Urgent Incident Feed</h3>
                    <p className="text-xs text-slate-400">Most recent incident reports awaiting dispatch decisions.</p>
                  </div>

                  <div className="flex-1 overflow-y-auto space-y-3 pr-1">
                    {incidents.slice(0, 5).map((inc) => (
                      <div 
                        key={inc.id}
                        onClick={() => setSelectedIncidentId(inc.id)}
                        className="p-3 border border-slate-100 rounded-xl bg-slate-50 hover:bg-slate-100/70 transition-colors cursor-pointer flex gap-3 text-xs"
                      >
                        <div className={`w-1.5 shrink-0 rounded ${
                          inc.severity === 'critical' ? 'bg-red-600' :
                          inc.severity === 'high' ? 'bg-orange-500' :
                          inc.severity === 'medium' ? 'bg-yellow-500' :
                          'bg-blue-500'
                        }`} />
                        <div className="min-w-0 flex-1">
                          <div className="flex justify-between items-center mb-0.5">
                            <div className="flex items-center gap-1.5">
                              <span className="font-bold text-slate-900">{inc.incident_type}</span>
                              {inc.demo_mode && (
                                <span className="px-1.5 py-0.5 text-[8px] font-black uppercase rounded bg-slate-950 text-white leading-none tracking-wide">DEMO</span>
                              )}
                            </div>
                            <span className="text-[10px] text-slate-400">{new Date(inc.created_at).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</span>
                          </div>
                          <p className="text-slate-600 truncate">{inc.description || 'No description'}</p>
                          <div className="flex items-center gap-2 mt-1 text-[10px] text-slate-400">
                            <span className="font-semibold text-slate-500">#{inc.id}</span>
                            <span>•</span>
                            <span className="flex items-center gap-0.5"><MapPin className="w-2.5 h-2.5" /> {inc.latitude.toFixed(2)}, {inc.longitude.toFixed(2)}</span>
                          </div>
                        </div>
                      </div>
                    ))}
                    {incidents.length === 0 && (
                      <div className="text-center py-12 text-slate-400">
                        <AlertTriangle className="w-8 h-8 text-slate-300 mx-auto mb-2" />
                        <p className="text-xs">No active reports registered.</p>
                      </div>
                    )}
                  </div>
                  
                  <button 
                    onClick={() => setView('incidents')}
                    className="w-full border border-slate-200 hover:bg-slate-50 text-slate-700 py-2.5 rounded-xl text-xs font-bold transition-all text-center mt-4"
                  >
                    View All Incidents
                  </button>
                </div>
              </div>
            </div>
          ) : view === 'incidents' ? (
            /* ==================================================
               INCIDENTS REGISTRY (LIST VIEW WITH FILTERS)
               ================================================== */
            <div className="bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm space-y-4">
              <div className="flex flex-col sm:flex-row gap-3 justify-between items-start sm:items-center">
                <div>
                  <h3 className="font-bold text-slate-900 text-lg">Incidents Registry</h3>
                  <p className="text-xs text-slate-400">Filter, search, and audit emergency response files.</p>
                </div>

                <div className="flex flex-wrap gap-2 w-full sm:w-auto">
                  <div className="relative flex-1 sm:w-64 min-w-[200px]">
                    <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                    <input 
                      type="text" 
                      placeholder="Search incident type or details..."
                      value={searchTerm}
                      onChange={(e) => setSearchTerm(e.target.value)}
                      className="w-full text-xs pl-9 pr-4 py-2 border border-slate-200 rounded-lg bg-slate-50/50"
                    />
                  </div>

                  <select 
                    value={filterSeverity} 
                    onChange={(e) => setFilterSeverity(e.target.value)}
                    className="text-xs border border-slate-200 rounded-lg px-3 py-2 bg-slate-50/50"
                  >
                    <option value="all">All Severities</option>
                    <option value="critical">Critical</option>
                    <option value="high">High</option>
                    <option value="medium">Medium</option>
                    <option value="low">Low</option>
                  </select>

                  <select 
                    value={filterStatus} 
                    onChange={(e) => setFilterStatus(e.target.value)}
                    className="text-xs border border-slate-200 rounded-lg px-3 py-2 bg-slate-50/50"
                  >
                    <option value="all">All Statuses</option>
                    <option value="active">Active</option>
                    <option value="resolved">Resolved</option>
                  </select>
                </div>
              </div>

              {/* Incidents Table */}
              <div className="overflow-x-auto border border-slate-100 rounded-xl">
                <table className="w-full border-collapse text-left text-xs">
                  <thead className="bg-slate-50/70 border-b border-slate-100 text-slate-500 font-bold">
                    <tr>
                      <th className="p-4">ID</th>
                      <th className="p-4">Incident Type</th>
                      <th className="p-4">Location</th>
                      <th className="p-4">Severity</th>
                      <th className="p-4">Priority</th>
                      <th className="p-4">Evidence</th>
                      <th className="p-4">Verification</th>
                      <th className="p-4 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {filteredIncidents.map((inc) => (
                      <tr key={inc.id} className="hover:bg-slate-50/50 transition-colors">
                        <td className="p-4 font-bold text-slate-400">#{inc.id}</td>
                        <td className="p-4">
                          <div>
                            <span className="font-bold text-slate-900 block">{inc.incident_type}</span>
                            <span className="text-[10px] text-slate-400 block truncate max-w-[200px]">{inc.description}</span>
                          </div>
                        </td>
                        <td className="p-4 text-slate-500">
                          {inc.latitude.toFixed(4)}, {inc.longitude.toFixed(4)}
                        </td>
                        <td className="p-4">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                            inc.severity === 'critical' ? 'bg-red-50 text-red-600' :
                            inc.severity === 'high' ? 'bg-orange-50 text-orange-600' :
                            inc.severity === 'medium' ? 'bg-yellow-50 text-yellow-700' :
                            'bg-blue-50 text-blue-600'
                          }`}>
                            {inc.severity}
                          </span>
                        </td>
                        <td className="p-4 font-semibold text-slate-700 capitalize">{inc.priority}</td>
                        <td className="p-4 text-slate-500">{inc.evidence.length} file(s)</td>
                        <td className="p-4">
                          <span className="text-slate-500 capitalize">{inc.verification_status}</span>
                        </td>
                        <td className="p-4 text-right flex items-center justify-end gap-1.5">
                          <button 
                            onClick={() => setSelectedIncidentId(inc.id)}
                            className="bg-slate-900 hover:bg-slate-800 text-white font-bold px-3 py-1.5 rounded-lg text-[10px] transition-colors"
                          >
                            Analyze
                          </button>
                          <button 
                            onClick={() => openEditModal(inc)}
                            className="p-1.5 border border-slate-200 hover:bg-slate-100 rounded-lg text-slate-600 transition-colors"
                            title="Edit Incident"
                          >
                            <Edit2 className="w-3.5 h-3.5" />
                          </button>
                          <button 
                            onClick={() => handleDeleteIncident(inc.id, inc.incident_type)}
                            className="p-1.5 border border-red-200 hover:bg-red-50 text-red-600 rounded-lg transition-colors"
                            title="Delete Incident"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </td>
                      </tr>
                    ))}
                    {filteredIncidents.length === 0 && (
                      <tr>
                        <td colSpan={8} className="p-8 text-center text-slate-400">
                          No matching records found.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          ) : (
            /* ==================================================
               SUBMIT INCIDENT FORM
               ================================================== */
            <div className="max-w-2xl mx-auto bg-white border border-slate-200/80 rounded-2xl p-6 shadow-sm space-y-6">
              <div>
                <h3 className="font-bold text-slate-900 text-lg">Submit Incident Dispatch Request</h3>
                <p className="text-xs text-slate-400">Initiate emergency pipeline intelligence tracking.</p>
              </div>

              <form onSubmit={handleCreateIncident} className="space-y-4 text-xs">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-1">Incident Domain</label>
                    <select 
                      value={selectedDomain}
                      onChange={(e) => {
                        const domain = e.target.value;
                        setSelectedDomain(domain);
                        if (domain !== 'Other') {
                          const subs = subTypesMap[domain];
                          setSelectedSubType(subs[0]);
                        }
                      }}
                      className="w-full border border-slate-200 rounded-lg p-2.5 bg-slate-50/50"
                    >
                      <option value="Fire">Fire / Explosion</option>
                      <option value="Hazardous Spill">Chemical / Hazardous Spill</option>
                      <option value="Medical Emergency">Medical Crisis / Outbreak</option>
                      <option value="Vehicle Accident">Severe Vehicle Crash</option>
                      <option value="Civil Unrest">Civil Unrest / Active Threat</option>
                      <option value="Natural Disaster">Storm / Earthquake / Flooding</option>
                      <option value="Other">Manual / Other Domain</option>
                    </select>
                  </div>

                  <div>
                    <label className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-1">Incident Timestamp</label>
                    <input 
                      type="datetime-local" 
                      required
                      value={newIncident.timestamp}
                      onChange={(e) => setNewIncident({...newIncident, timestamp: e.target.value})}
                      className="w-full border border-slate-200 rounded-lg p-2 bg-slate-50/50"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  {selectedDomain !== 'Other' ? (
                    <div>
                      <label className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-1">Related Option (Sub-Type)</label>
                      <select 
                        value={selectedSubType}
                        onChange={(e) => setSelectedSubType(e.target.value)}
                        className="w-full border border-slate-200 rounded-lg p-2.5 bg-slate-50/50"
                      >
                        {subTypesMap[selectedDomain]?.map((sub) => (
                          <option key={sub} value={sub}>{sub}</option>
                        ))}
                      </select>
                    </div>
                  ) : (
                    <div>
                      <label className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-1">Custom Incident Domain / Type</label>
                      <input 
                        type="text"
                        required
                        placeholder="e.g. Pipeline Structural Hazard"
                        value={manualDomain}
                        onChange={(e) => setManualDomain(e.target.value)}
                        className="w-full border border-slate-200 rounded-lg p-2 bg-slate-50/50"
                      />
                    </div>
                  )}

                  <div>
                    <label className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-1">Upload Incident Video (Optional)</label>
                    <input 
                      type="file" 
                      accept="video/*"
                      onChange={(e) => {
                        if (e.target.files && e.target.files[0]) {
                          setIncidentVideo(e.target.files[0]);
                        }
                      }}
                      className="w-full text-xs text-slate-500 file:mr-2 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-slate-100 file:text-slate-700 hover:file:bg-slate-200"
                    />
                  </div>
                </div>

                <div>
                  <label className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-1">Geographic Coordinates (Preset Options)</label>
                  <div className="grid grid-cols-3 gap-2 mb-2">
                    <button 
                      type="button"
                      onClick={() => {
                        if (userLocation) {
                          setNewIncident({...newIncident, latitude: userLocation[0], longitude: userLocation[1]});
                        } else {
                          alert("GPS location currently unavailable. Verify browser permissions.");
                        }
                      }}
                      className="border border-slate-200 hover:bg-slate-550 hover:bg-slate-50 p-2 rounded-lg text-[10px] font-semibold text-slate-600"
                    >
                      Current Location
                    </button>
                    <button 
                      type="button"
                      onClick={() => setNewIncident({...newIncident, latitude: 17.3850, longitude: 78.4867})}
                      className="border border-slate-200 hover:bg-slate-50 p-2 rounded-lg text-[10px] font-semibold text-slate-600"
                    >
                      Hyderabad
                    </button>
                    <button 
                      type="button"
                      onClick={() => setNewIncident({...newIncident, latitude: 12.9716, longitude: 77.5946})}
                      className="border border-slate-200 hover:bg-slate-50 p-2 rounded-lg text-[10px] font-semibold text-slate-600"
                    >
                      Bangalore
                    </button>
                  </div>
                  
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <span className="text-[10px] text-slate-400 block mb-0.5">Latitude</span>
                      <input 
                        type="number" 
                        step="0.000001"
                        required
                        value={newIncident.latitude}
                        onChange={(e) => setNewIncident({...newIncident, latitude: parseFloat(e.target.value)})}
                        className="w-full border border-slate-200 rounded-lg p-2 bg-slate-50/50"
                      />
                    </div>
                    <div>
                      <span className="text-[10px] text-slate-400 block mb-0.5">Longitude</span>
                      <input 
                        type="number" 
                        step="0.000001"
                        required
                        value={newIncident.longitude}
                        onChange={(e) => setNewIncident({...newIncident, longitude: parseFloat(e.target.value)})}
                        className="w-full border border-slate-200 rounded-lg p-2 bg-slate-50/50"
                      />
                    </div>
                  </div>
                </div>

                <div>
                  <label className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-1">Details & Context</label>
                  <textarea 
                    rows={4}
                    required
                    placeholder="Provide description of the scene. E.g. 'Large chemical fire, 2 people trapped near building exit. Urgent response needed.'"
                    value={newIncident.description}
                    onChange={(e) => setNewIncident({...newIncident, description: e.target.value})}
                    className="w-full border border-slate-200 rounded-lg p-2.5 bg-slate-50/50 text-sm leading-relaxed"
                  />
                  <span className="text-[10px] text-slate-400">Pro Tip: Include keywords like 'trapped', 'fire', 'explosion', 'minor' to test the simulation module's severity heuristics.</span>
                </div>

                <div className="p-3 border border-slate-200 rounded-xl bg-slate-50/50 flex items-center justify-between">
                  <div>
                    <h5 className="font-bold text-slate-900">Controlled Demo Mode</h5>
                    <p className="text-[10px] text-slate-400">Bypasses unstable external LLM/Vision APIs and loads pre-formulated tactical datasets for evaluation.</p>
                  </div>
                  <label className="relative inline-flex items-center cursor-pointer">
                    <input 
                      type="checkbox" 
                      checked={newIncident.demo_mode}
                      onChange={(e) => setNewIncident({...newIncident, demo_mode: e.target.checked})}
                      className="sr-only peer"
                    />
                    <div className="w-9 h-5 bg-slate-200 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-slate-900"></div>
                  </label>
                </div>

                <div className="pt-4 border-t border-slate-100 flex justify-end gap-3">
                  <button 
                    type="button" 
                    onClick={() => setView('dashboard')}
                    disabled={uploading}
                    className="px-4 py-2 border border-slate-200 hover:bg-slate-550 hover:bg-slate-50 text-slate-600 rounded-lg font-bold transition-all disabled:opacity-50"
                  >
                    Cancel
                  </button>
                  <button 
                    type="submit" 
                    disabled={uploading}
                    className="bg-slate-900 hover:bg-slate-800 text-white px-5 py-2 rounded-lg font-bold transition-all flex items-center gap-1.5 disabled:opacity-50 min-w-[170px] justify-center"
                  >
                    {uploading ? (
                      <>Analyzing & Dispatching...</>
                    ) : (
                      <>
                        <PlusCircle className="w-4 h-4" />
                        Submit Dispatch Call
                      </>
                    )}
                  </button>
                </div>
              </form>
            </div>
          )}
        </div>
      </main>
      {/* KPI Category Details Modal */}
      {metricModal && metricModal.isOpen && (() => {
        const modalIncidents = incidents.filter(i => {
          const type = metricModal.metricType;
          if (type === 'total') return true;
          if (type === 'critical') return (i.severity || '').toLowerCase() === 'critical' || (i.severity || '').toLowerCase() === 'high';
          if (type === 'trapped') return i.possible_trapped;
          if (type === 'active') return (i.status || '').toLowerCase() === 'active';
          return true;
        });

        const titleMap = {
          total: 'Total Registered Reports',
          critical: 'Critical & High Threats Registry',
          trapped: 'Trapped Civilians Incidents',
          active: 'Active Emergency Pipeline'
        };

        // Calculate distributions of severities in this filtered list
        const criticalCount = modalIncidents.filter(i => (i.severity || '').toLowerCase() === 'critical').length;
        const highCount = modalIncidents.filter(i => (i.severity || '').toLowerCase() === 'high').length;
        const mediumCount = modalIncidents.filter(i => (i.severity || '').toLowerCase() === 'medium').length;
        const lowCount = modalIncidents.filter(i => (i.severity || '').toLowerCase() === 'low').length;
        
        // Status distribution
        const activeCount = modalIncidents.filter(i => (i.status || '').toLowerCase() === 'active').length;
        const acknowledgedCount = modalIncidents.filter(i => (i.status || '').toLowerCase() === 'acknowledged').length;
        const escalatedCount = modalIncidents.filter(i => (i.status || '').toLowerCase() === 'escalated').length;
        const resolvedCount = modalIncidents.filter(i => (i.status || '').toLowerCase() === 'resolved').length;

        return (
          <div className="fixed inset-0 z-[1000] flex items-center justify-center bg-slate-900/60 backdrop-blur-sm p-4 sm:p-6 overflow-y-auto">
            <div className="bg-white/95 border border-slate-200/80 rounded-2xl w-full max-w-4xl shadow-2xl flex flex-col max-h-[90vh] overflow-hidden animate-in fade-in zoom-in-95 duration-200">
              
              {/* Modal Header */}
              <div className="p-6 border-b border-slate-100 flex items-center justify-between shrink-0">
                <div>
                  <h3 className="font-extrabold text-slate-900 text-lg sm:text-xl flex items-center gap-2">
                    <Activity className="w-5 h-5 text-red-600" />
                    {titleMap[metricModal.metricType]}
                  </h3>
                  <p className="text-xs text-slate-400 mt-0.5">Summary and list of incidents matching the selected metric.</p>
                </div>
                <button 
                  onClick={() => setMetricModal(null)}
                  className="p-2 hover:bg-slate-100 rounded-lg text-slate-400 hover:text-slate-700 transition-colors"
                >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth="2.5" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>

              {/* Modal Content */}
              <div className="p-6 overflow-y-auto space-y-6">
                
                {/* Visual Severity and Status Breakdown Panel */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {/* Severity Distribution */}
                  <div className="bg-slate-50/50 border border-slate-100 rounded-xl p-4 space-y-3">
                    <h4 className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Severity Threat Distribution</h4>
                    <div className="grid grid-cols-4 gap-2">
                      <div className="bg-white border border-slate-100 p-2.5 rounded-lg text-center">
                        <span className="text-[10px] text-slate-400 font-bold uppercase block mb-1">Critical</span>
                        <span className="text-sm font-black text-red-600">{criticalCount}</span>
                      </div>
                      <div className="bg-white border border-slate-100 p-2.5 rounded-lg text-center">
                        <span className="text-[10px] text-slate-400 font-bold uppercase block mb-1">High</span>
                        <span className="text-sm font-black text-orange-500">{highCount}</span>
                      </div>
                      <div className="bg-white border border-slate-100 p-2.5 rounded-lg text-center">
                        <span className="text-[10px] text-slate-400 font-bold uppercase block mb-1">Medium</span>
                        <span className="text-sm font-black text-yellow-600">{mediumCount}</span>
                      </div>
                      <div className="bg-white border border-slate-100 p-2.5 rounded-lg text-center">
                        <span className="text-[10px] text-slate-400 font-bold uppercase block mb-1">Low</span>
                        <span className="text-sm font-black text-blue-500">{lowCount}</span>
                      </div>
                    </div>

                    {/* Progress bar breakdown */}
                    <div className="h-2 w-full bg-slate-100 rounded-full overflow-hidden flex">
                      {modalIncidents.length > 0 && (
                        <>
                          <div className="bg-red-600 h-full transition-all" style={{ width: `${(criticalCount / modalIncidents.length) * 100}%` }} title="Critical" />
                          <div className="bg-orange-500 h-full transition-all" style={{ width: `${(highCount / modalIncidents.length) * 100}%` }} title="High" />
                          <div className="bg-yellow-500 h-full transition-all" style={{ width: `${(mediumCount / modalIncidents.length) * 100}%` }} title="Medium" />
                          <div className="bg-blue-500 h-full transition-all" style={{ width: `${(lowCount / modalIncidents.length) * 100}%` }} title="Low" />
                        </>
                      )}
                    </div>
                  </div>

                  {/* Status/Safety Distribution */}
                  <div className="bg-slate-50/50 border border-slate-100 rounded-xl p-4 space-y-3">
                    <h4 className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Tactical Safety Status</h4>
                    <div className="grid grid-cols-4 gap-2">
                      <div className="bg-white border border-slate-100 p-2.5 rounded-lg text-center" title="Active reporting">
                        <span className="text-[10px] text-slate-400 font-bold uppercase block mb-1">Active</span>
                        <span className="text-sm font-black text-slate-800">{activeCount}</span>
                      </div>
                      <div className="bg-white border border-slate-100 p-2.5 rounded-lg text-center" title="Acknowledged by operator">
                        <span className="text-[10px] text-slate-400 font-bold uppercase block mb-1">Acked</span>
                        <span className="text-sm font-black text-slate-800">{acknowledgedCount}</span>
                      </div>
                      <div className="bg-white border border-slate-100 p-2.5 rounded-lg text-center" title="Escalated to P1/Critical response">
                        <span className="text-[10px] text-slate-400 font-bold uppercase block mb-1">Escalated</span>
                        <span className="text-sm font-black text-slate-800">{escalatedCount}</span>
                      </div>
                      <div className="bg-white border border-emerald-100 bg-emerald-50/20 p-2.5 rounded-lg text-center" title="Resolved and declared safe">
                        <span className="text-[10px] text-emerald-600 font-bold uppercase block mb-1">Safe/Resolved</span>
                        <span className="text-sm font-black text-emerald-600">{resolvedCount}</span>
                      </div>
                    </div>

                    {/* Progress bar breakdown */}
                    <div className="h-2 w-full bg-slate-100 rounded-full overflow-hidden flex">
                      {modalIncidents.length > 0 && (
                        <>
                          <div className="bg-slate-400 h-full transition-all" style={{ width: `${(activeCount / modalIncidents.length) * 100}%` }} />
                          <div className="bg-blue-400 h-full transition-all" style={{ width: `${(acknowledgedCount / modalIncidents.length) * 100}%` }} />
                          <div className="bg-orange-400 h-full transition-all" style={{ width: `${(escalatedCount / modalIncidents.length) * 100}%` }} />
                          <div className="bg-emerald-500 h-full transition-all" style={{ width: `${(resolvedCount / modalIncidents.length) * 100}%` }} />
                        </>
                      )}
                    </div>
                  </div>
                </div>

                {/* List of matched incidents */}
                <div className="space-y-3">
                  <h4 className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Incident Registry matching this category</h4>
                  <div className="overflow-x-auto border border-slate-100 rounded-xl">
                    <table className="w-full border-collapse text-left text-xs">
                      <thead className="bg-slate-50 border-b border-slate-100 text-slate-500 font-bold">
                        <tr>
                          <th className="p-3">ID</th>
                          <th className="p-3">Incident Type</th>
                          <th className="p-3">Severity</th>
                          <th className="p-3">Priority</th>
                          <th className="p-3">Status</th>
                          <th className="p-3">Trapped</th>
                          <th className="p-3 text-right">Action</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {modalIncidents.map((inc) => (
                          <tr key={inc.id} className="hover:bg-slate-50/50 transition-colors">
                            <td className="p-3 font-bold text-slate-400">#{inc.id}</td>
                            <td className="p-3">
                              <div>
                                <span className="font-bold text-slate-900 block">{inc.incident_type}</span>
                                <span className="text-[10px] text-slate-400 block truncate max-w-[250px]">{inc.description}</span>
                              </div>
                            </td>
                            <td className="p-3">
                              <span className={`px-2 py-0.5 rounded text-[9px] font-bold uppercase ${
                                (inc.severity || '').toLowerCase() === 'critical' ? 'bg-red-50 text-red-600 border border-red-100 border-red-200 animate-pulse' :
                                (inc.severity || '').toLowerCase() === 'high' ? 'bg-orange-50 text-orange-600 border border-orange-200' :
                                (inc.severity || '').toLowerCase() === 'medium' ? 'bg-yellow-50 text-yellow-700 border border-yellow-200' :
                                'bg-blue-50 text-blue-600 border border-blue-200'
                              }`}>
                                {inc.severity}
                              </span>
                            </td>
                            <td className="p-3 font-semibold text-slate-700">{inc.priority}</td>
                            <td className="p-3">
                              <span className={`px-2 py-0.5 rounded text-[9px] font-bold uppercase ${
                                (inc.status || '').toLowerCase() === 'resolved' ? 'bg-emerald-50 text-emerald-700 border border-emerald-100' :
                                (inc.status || '').toLowerCase() === 'escalated' ? 'bg-orange-50 text-orange-700 border border-orange-100' :
                                'bg-slate-100 text-slate-600'
                              }`}>
                                {inc.status}
                              </span>
                            </td>
                            <td className="p-3">
                              <span className={`font-semibold ${inc.possible_trapped ? 'text-red-600' : 'text-slate-400'}`}>
                                {inc.possible_trapped ? '⚠️ Yes' : 'No'}
                              </span>
                            </td>
                            <td className="p-3 text-right flex items-center justify-end gap-1.5">
                              <button
                                onClick={() => {
                                  setSelectedIncidentId(inc.id);
                                  setMetricModal(null);
                                }}
                                className="bg-slate-900 hover:bg-slate-800 text-white font-bold px-3 py-1.5 rounded-lg text-[10px] transition-colors"
                              >
                                Analyze
                              </button>
                              <button
                                onClick={() => {
                                  setMetricModal(null);
                                  openEditModal(inc);
                                }}
                                className="p-1.5 border border-slate-200 hover:bg-slate-100 rounded-lg text-slate-600 transition-colors"
                                title="Edit Incident"
                              >
                                <Edit2 className="w-3.5 h-3.5" />
                              </button>
                              <button
                                onClick={() => {
                                  handleDeleteIncident(inc.id, inc.incident_type);
                                }}
                                className="p-1.5 border border-red-200 hover:bg-red-50 text-red-600 rounded-lg transition-colors"
                                title="Delete Incident"
                              >
                                <Trash2 className="w-3.5 h-3.5" />
                              </button>
                            </td>
                          </tr>
                        ))}
                        {modalIncidents.length === 0 && (
                          <tr>
                            <td colSpan={7} className="p-8 text-center text-slate-400">
                              No matching incidents found in this category.
                            </td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>
                
              </div>
              
              {/* Modal Footer */}
              <div className="p-4 border-t border-slate-100 bg-slate-50 flex justify-end shrink-0">
                <button
                  onClick={() => setMetricModal(null)}
                  className="px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white rounded-lg text-xs font-bold transition-all"
                >
                  Close Window
                </button>
              </div>
              
            </div>
          </div>
        );
      })()}

      {/* Edit Incident Modal */}
      {isEditModalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white border border-slate-200 rounded-2xl p-6 max-w-xl w-full shadow-2xl space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex justify-between items-center border-b border-slate-100 pb-3">
              <div>
                <h3 className="font-bold text-slate-900 text-lg flex items-center gap-2">
                  <Edit2 className="w-5 h-5 text-blue-600" />
                  Edit Incident #{editingIncidentId}
                </h3>
                <p className="text-xs text-slate-400">Modify information and automatically re-evaluate threat intelligence.</p>
              </div>
              <button 
                onClick={() => setIsEditModalOpen(false)}
                className="p-1 hover:bg-slate-100 rounded-lg text-slate-400 hover:text-slate-700"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSaveEdit} className="space-y-4 text-xs">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-1">Incident Domain</label>
                  <select 
                    value={editDomain}
                    onChange={(e) => {
                      const domain = e.target.value;
                      setEditDomain(domain);
                      if (domain !== 'Other') {
                        const subs = subTypesMap[domain];
                        setEditSubType(subs[0]);
                      }
                    }}
                    className="w-full border border-slate-200 rounded-lg p-2.5 bg-slate-50/50"
                  >
                    <option value="Fire">Fire / Explosion</option>
                    <option value="Hazardous Spill">Chemical / Hazardous Spill</option>
                    <option value="Medical Emergency">Medical Crisis / Outbreak</option>
                    <option value="Vehicle Accident">Severe Vehicle Crash</option>
                    <option value="Civil Unrest">Civil Unrest / Active Threat</option>
                    <option value="Natural Disaster">Storm / Earthquake / Flooding</option>
                    <option value="Other">Manual / Other Domain</option>
                  </select>
                </div>

                <div>
                  {editDomain !== 'Other' ? (
                    <div>
                      <label className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-1">Sub-Type</label>
                      <select 
                        value={editSubType}
                        onChange={(e) => setEditSubType(e.target.value)}
                        className="w-full border border-slate-200 rounded-lg p-2.5 bg-slate-50/50"
                      >
                        {subTypesMap[editDomain]?.map((sub) => (
                          <option key={sub} value={sub}>{sub}</option>
                        ))}
                      </select>
                    </div>
                  ) : (
                    <div>
                      <label className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-1">Custom Type</label>
                      <input 
                        type="text"
                        required
                        value={editManualDomain}
                        onChange={(e) => setEditManualDomain(e.target.value)}
                        className="w-full border border-slate-200 rounded-lg p-2 bg-slate-50/50"
                      />
                    </div>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-1">Status</label>
                  <select 
                    value={editStatus}
                    onChange={(e) => setEditStatus(e.target.value)}
                    className="w-full border border-slate-200 rounded-lg p-2.5 bg-slate-50/50"
                  >
                    <option value="active">Active</option>
                    <option value="acknowledged">Acknowledged</option>
                    <option value="escalated">Escalated</option>
                    <option value="resolved">Resolved</option>
                  </select>
                </div>

                <div>
                  <label className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-1">Dispatch Priority</label>
                  <select 
                    value={editPriority}
                    onChange={(e) => setEditPriority(e.target.value)}
                    className="w-full border border-slate-200 rounded-lg p-2.5 bg-slate-50/50"
                  >
                    <option value="P1">P1 (Immediate)</option>
                    <option value="P2">P2 (High Support)</option>
                    <option value="P3">P3 (Standard Monitor)</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-1">Geographic Coordinates</label>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <span className="text-[10px] text-slate-400 block mb-0.5">Latitude</span>
                    <input 
                      type="number" 
                      step="0.000001"
                      required
                      value={editLatitude}
                      onChange={(e) => setEditLatitude(parseFloat(e.target.value))}
                      className="w-full border border-slate-200 rounded-lg p-2 bg-slate-50/50"
                    />
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-400 block mb-0.5">Longitude</span>
                    <input 
                      type="number" 
                      step="0.000001"
                      required
                      value={editLongitude}
                      onChange={(e) => setEditLongitude(parseFloat(e.target.value))}
                      className="w-full border border-slate-200 rounded-lg p-2 bg-slate-50/50"
                    />
                  </div>
                </div>
              </div>

              <div>
                <label className="text-[10px] uppercase font-bold text-slate-400 tracking-wider block mb-1">Details & Context</label>
                <textarea 
                  rows={4}
                  required
                  value={editDescription}
                  onChange={(e) => setEditDescription(e.target.value)}
                  className="w-full border border-slate-200 rounded-lg p-2.5 bg-slate-50/50 text-sm leading-relaxed"
                />
              </div>

              <div className="pt-3 border-t border-slate-100 flex justify-end gap-3">
                <button 
                  type="button" 
                  onClick={() => setIsEditModalOpen(false)}
                  disabled={savingEdit}
                  className="px-4 py-2 border border-slate-200 text-slate-600 rounded-lg font-bold hover:bg-slate-50 transition-all disabled:opacity-50"
                >
                  Cancel
                </button>
                <button 
                  type="submit" 
                  disabled={savingEdit}
                  className="bg-blue-600 hover:bg-blue-700 text-white px-5 py-2 rounded-lg font-bold transition-all flex items-center gap-1.5 disabled:opacity-50 min-w-[160px] justify-center"
                >
                  {savingEdit ? "Updating & Re-Analyzing..." : "Save & Re-Analyze"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
