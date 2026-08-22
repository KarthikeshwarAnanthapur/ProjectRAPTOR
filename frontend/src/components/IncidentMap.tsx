import React, { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

// Fix Leaflet's default marker icon issue in Vite builds
import iconUrl from 'leaflet/dist/images/marker-icon.png';
import shadowUrl from 'leaflet/dist/images/marker-shadow.png';

const DefaultIcon = L.icon({
  iconUrl,
  shadowUrl,
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
});

interface IncidentMapProps {
  incidents: Array<{
    id: number;
    incident_type: string;
    latitude: number;
    longitude: number;
    severity: string;
  }>;
  onSelectIncident?: (id: number) => void;
  center?: L.LatLngExpression;
  zoom?: number;
}

export const IncidentMap: React.FC<IncidentMapProps> = ({
  incidents,
  onSelectIncident,
  center = [37.7749, -122.4194] as L.LatLngExpression, // default to SF/General area
  zoom = 10,
}) => {
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);
  const markersRef = useRef<L.Marker[]>([]);

  // Initialize Map
  useEffect(() => {
    if (!mapContainerRef.current) return;

    // Create map instance
    const map = L.map(mapContainerRef.current).setView(center, zoom);
    mapRef.current = map;

    // Add OpenStreetMap tiles
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(map);

    return () => {
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
      }
    };
  }, []);

  // Update Center and Zoom if they change
  useEffect(() => {
    if (mapRef.current) {
      mapRef.current.setView(center, zoom);
    }
  }, [center, zoom]);

  // Update Markers when incidents list changes
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    // Clear previous markers
    markersRef.current.forEach((marker) => marker.remove());
    markersRef.current = [];

    // Add new markers
    incidents.forEach((inc) => {
      if (!inc.latitude || !inc.longitude) return;
      
      // Select color based on severity
      let markerColor = '#2563eb'; // blue
      if (inc.severity === 'critical') markerColor = '#dc2626'; // red
      else if (inc.severity === 'high') markerColor = '#ea580c'; // orange
      else if (inc.severity === 'medium') markerColor = '#eab308'; // yellow

      // Create a marker
      const marker = L.marker([inc.latitude, inc.longitude], { icon: DefaultIcon })
        .addTo(map)
        .bindPopup(`
          <div style="font-family: sans-serif; padding: 4px;">
            <h4 style="margin: 0 0 4px 0; font-weight: bold; text-transform: uppercase;">${inc.incident_type}</h4>
            <p style="margin: 0 0 6px 0; font-size: 11px; color: #475569;">Severity: <span style="font-weight: bold; color: ${markerColor}">${inc.severity}</span></p>
            <button id="btn-view-${inc.id}" style="background: #0f172a; color: white; border: none; padding: 4px 8px; border-radius: 4px; font-size: 11px; cursor: pointer; width: 100%;">View Details</button>
          </div>
        `);

      // Handle popup open to register button click
      marker.on('popupopen', () => {
        const btn = document.getElementById(`btn-view-${inc.id}`);
        if (btn && onSelectIncident) {
          btn.addEventListener('click', () => {
            onSelectIncident(inc.id);
            map.closePopup();
          });
        }
      });

      markersRef.current.push(marker);
    });
  }, [incidents, onSelectIncident]);

  return (
    <div className="relative w-full h-full border border-slate-200 rounded-xl overflow-hidden shadow-sm">
      <div ref={mapContainerRef} className="w-full h-full" style={{ minHeight: '350px' }} />
    </div>
  );
};
