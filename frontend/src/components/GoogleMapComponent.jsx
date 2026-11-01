import React, { useEffect, useRef, useState } from 'react';
import { MapPin, Building2, ShieldCheck, Activity, AlertCircle, ExternalLink } from 'lucide-react';
import { loadGoogleMaps, getGoogleMapId } from '../utils/mapLoader';
import { decodePolyline, buildTrafficSegments, TRAFFIC_COLORS } from '../utils/polyline';

export default function GoogleMapComponent({
  mode = 'referral', // 'referral' | 'directory'
  referralType = 'RAWAT_JALAN',
  // Referral Mode Props
  originFktp,
  patientLocation = null,
  candidates = [],
  selectedHospitalCode,
  onSelectHospital,
  onMapClick,
  viewMode = 'both',
  // Directory Mode Props
  facilities = [],
  selectedFacilityId,
  onSelectFacility,
  directoryCenter,
  directoryZoom
}) {
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const markersRef = useRef([]);
  const polylinesRef = useRef([]);
  const infoWindowRef = useRef(null);
  const activeInfoWindowRef = useRef(null);
  const [mapError, setMapError] = useState(false);
  const [mapReady, setMapReady] = useState(false);

  // Helper to open an InfoWindow safely, closing any active popups
  const openInfoWindowSafely = (infoWindow, anchor, map) => {
    if (activeInfoWindowRef.current && activeInfoWindowRef.current !== infoWindow) {
      activeInfoWindowRef.current.close();
    }
    if (infoWindow && map) {
      infoWindow.open({ anchor, map });
      activeInfoWindowRef.current = infoWindow;
    }
  };

  // Close map popups when requested (e.g. Guided Tour navigation)
  useEffect(() => {
    const handleClosePopups = () => {
      if (activeInfoWindowRef.current) {
        activeInfoWindowRef.current.close();
        activeInfoWindowRef.current = null;
      }
      if (infoWindowRef.current) {
        infoWindowRef.current.close();
      }
    };
    window.addEventListener('peta-jkn:close-map-popups', handleClosePopups);
    return () => {
      window.removeEventListener('peta-jkn:close-map-popups', handleClosePopups);
    };
  }, []);

  // Handle container and mobile-tab resize events to refresh map layout
  useEffect(() => {
    const handleResize = () => {
      if (mapInstanceRef.current && window.google?.maps?.event) {
        window.google.maps.event.trigger(mapInstanceRef.current, 'resize');
      }
    };
    window.addEventListener('peta-jkn:map-resize', handleResize);
    window.addEventListener('resize', handleResize);
    return () => {
      window.removeEventListener('peta-jkn:map-resize', handleResize);
      window.removeEventListener('resize', handleResize);
    };
  }, []);

  // 1. Initialize Google Map using resilient singleton mapLoader
  useEffect(() => {
    let isMounted = true;

    loadGoogleMaps()
      .then((maps) => {
        if (!isMounted || !mapContainerRef.current) return;
        try {
          // Determine initial center
          let defaultCenter = { lat: -2.5, lng: 118.0 }; // Indonesia archipelago center
          let defaultZoom = 5;

          if (mode === 'referral') {
            defaultCenter = originFktp?.location?.coordinates 
              ? { lat: originFktp.location.coordinates[1], lng: originFktp.location.coordinates[0] }
              : patientLocation?.lat 
                ? { lat: patientLocation.lat, lng: patientLocation.lng }
                : { lat: -6.8048, lng: 110.8405 }; // Default Kudus center
            defaultZoom = 13;
          } else if (directoryCenter) {
            defaultCenter = directoryCenter;
            defaultZoom = directoryZoom || 6;
          }

          const mapId = getGoogleMapId();
          const MapConstructor = (maps && maps.Map) || (window.google?.maps?.Map);
          const InfoWindowConstructor = (maps && maps.InfoWindow) || (window.google?.maps?.InfoWindow);
          if (!MapConstructor) {
            throw new Error("Map constructor not available");
          }
          const map = new MapConstructor(mapContainerRef.current, {
            center: defaultCenter,
            zoom: defaultZoom,
            mapId: mapId,
            mapTypeControl: false,
            streetViewControl: false,
            fullscreenControl: true,
          });

          infoWindowRef.current = InfoWindowConstructor ? new InfoWindowConstructor() : null;
          mapInstanceRef.current = map;
          setMapReady(true);
        } catch (err) {
          console.warn("Google Maps init exception, switching to resilient fallback:", err);
          if (isMounted) setMapError(true);
        }
      })
      .catch((err) => {
        console.warn("Google Maps loader failed or key not configured:", err.message);
        if (isMounted) setMapError(true);
      });

    return () => {
      isMounted = false;
    };
  }, [mode]);

  // Attach onMapClick listener to map instance
  useEffect(() => {
    if (!mapReady || !mapInstanceRef.current || !onMapClick) return;
    const map = mapInstanceRef.current;
    const clickListener = map.addListener('click', (e) => {
      if (e && e.latLng) {
        onMapClick({
          lat: e.latLng.lat(),
          lng: e.latLng.lng()
        });
      }
    });

    return () => {
      if (clickListener && clickListener.remove) {
        clickListener.remove();
      } else if (window.google?.maps?.event?.removeListener) {
        window.google.maps.event.removeListener(clickListener);
      }
    };
  }, [mapReady, onMapClick]);

  // Helper to add click listener
  const addMarkerClickListener = (marker, callback) => {
    if (typeof marker.addEventListener === 'function') {
      marker.addEventListener('gmp-click', callback);
    } else if (typeof marker.addListener === 'function') {
      marker.addListener('click', callback);
    }
  };

  // Helper to add hover/pointerenter listener
  const addMarkerHoverListener = (marker, callback) => {
    if (typeof marker.addEventListener === 'function') {
      marker.addEventListener('pointerenter', callback);
    } else if (typeof marker.addListener === 'function') {
      marker.addListener('mouseover', callback);
    }
  };

  // Helper to create modern AdvancedMarkerElement or fallback to legacy Marker
  const createMapMarker = ({
    google,
    map,
    position,
    title,
    background,
    borderColor = '#FFFFFF',
    glyph = null,
    glyphColor = '#FFFFFF',
    scale = 1.0,
    isSelected = false,
    isCircle = false,
  }) => {
    const markerLib = google.maps.marker;
    if (markerLib && markerLib.AdvancedMarkerElement && markerLib.PinElement) {
      const pinOptions = {
        background,
        borderColor,
        glyphColor,
        scale,
      };
      if (glyph !== null) {
        pinOptions.glyphText = String(glyph);
      }
      const pin = new markerLib.PinElement(pinOptions);
      return new markerLib.AdvancedMarkerElement({
        map,
        position,
        title,
        content: pin,
      });
    }

    // Legacy fallback if AdvancedMarkerElement is unavailable
    if (isCircle) {
      return new google.maps.Marker({
        position,
        map,
        title,
        icon: {
          path: google.maps.SymbolPath.CIRCLE,
          scale: 9 * scale,
          fillColor: background,
          fillOpacity: 1,
          strokeColor: borderColor,
          strokeWeight: 2,
        },
        label: glyph ? {
          text: String(glyph),
          color: glyphColor,
          fontSize: '10px',
          fontWeight: 'bold',
        } : undefined,
      });
    }

    return new google.maps.Marker({
      position,
      map,
      title,
      icon: {
        path: "M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z",
        fillColor: background,
        fillOpacity: 1,
        strokeColor: borderColor,
        strokeWeight: isSelected ? 2 : 1,
        scale: (isSelected ? 1.5 : 1.25) * scale,
        anchor: new google.maps.Point(12, 22),
      },
    });
  };

  // 2. Render Markers for REFERRAL Mode
  useEffect(() => {
    if (mode !== 'referral') return;
    if (!mapReady || !mapInstanceRef.current || !window.google) return;

    const google = window.google;
    const map = mapInstanceRef.current;

    // Clear old markers & polylines
    markersRef.current.forEach(m => {
      if (m.setMap) m.setMap(null);
      m.map = null;
    });
    markersRef.current = [];
    polylinesRef.current.forEach(p => p.setMap(null));
    polylinesRef.current = [];

    const bounds = new google.maps.LatLngBounds();

    // 1. Patient Location Marker (if provided)
    let patientPos = null;
    if (patientLocation && patientLocation.lat && patientLocation.lng) {
      patientPos = { lat: patientLocation.lat, lng: patientLocation.lng };
      bounds.extend(patientPos);

      const isCentroid = patientLocation.source === 'BUILTIN_ADMINISTRATIVE_CENTROID';
      const isGeocoded = patientLocation.source === 'GOOGLE_MAPS_GEOCODER' || isCentroid;
      const patientTitle = isGeocoded
        ? `Lokasi Pasien (Perkiraan: ${patientLocation.label || 'Pusat Wilayah'})`
        : `Lokasi Pasien (GPS: ${patientLocation.label || 'Perangkat'})`;

      let statusDesc = '<span style="color: #047857; font-weight: 600;">Status: Diperoleh langsung dari sensor GPS perangkat.</span><br/>';
      if (isCentroid) {
        statusDesc = '<span style="color: #92400E; font-weight: 600;">Status: Titik perkiraan pusat wilayah administratif PETA-JKN (fallback lokal).</span><br/>';
      } else if (patientLocation.source === 'GOOGLE_MAPS_GEOCODER') {
        statusDesc = '<span style="color: #92400E; font-weight: 600;">Status: Titik perkiraan pusat wilayah hasil geocoding Google Maps, bukan lokasi presisi pasien.</span><br/>';
      }

      const patientMarker = createMapMarker({
        google,
        map,
        position: patientPos,
        title: patientTitle,
        background: "#8B5CF6", // Purple
        borderColor: "#FFFFFF",
        glyph: "P",
        glyphColor: "#FFFFFF",
        scale: 1.1,
        isCircle: true,
      });

      const pInfoWindow = new google.maps.InfoWindow({
        content: `
          <div style="padding: 6px; font-family: sans-serif; min-width: 220px;">
            <strong style="color: #7C3AED;">${patientTitle}</strong>
            <div style="font-size: 11px; color: #555; margin-top: 3px; line-height: 1.4;">
              Koordinat: ${patientLocation.lat.toFixed(4)}, ${patientLocation.lng.toFixed(4)}<br/>
              ${statusDesc}
              <span style="color: #64748B; font-style: italic;">*Titik asal rute rujukan BPJS tetap dihitung dari FKTP perujuk (atau pin simulasi), bukan dari lokasi pasien ini.</span>
            </div>
          </div>
        `
      });
      addMarkerClickListener(patientMarker, () => {
        openInfoWindowSafely(pInfoWindow, patientMarker, map);
      });
      markersRef.current.push(patientMarker);
    }

    // 2. Origin FKTP Marker (Titik Awal Rujukan Resmi atau Titik Pin Simulasi)
    let fktpPos = null;
    if (originFktp && originFktp.location?.coordinates) {
      fktpPos = {
        lat: originFktp.location.coordinates[1],
        lng: originFktp.location.coordinates[0]
      };
      bounds.extend(fktpPos);

      const isUserPin = originFktp.code === 'SIMULATED_USER_PIN' || originFktp.origin_type === 'SIMULATED_USER_PIN';
      const isAmbulance = originFktp.code === 'LOKASI_AMBULANS' || originFktp.origin_type === 'LOKASI_AMBULANS';
      const isSimMapped = originFktp.origin_type === 'SIMULATED_FROM_MAPPED_FACILITY' || originFktp.is_simulation;

      const fktpMarker = createMapMarker({
        google,
        map,
        position: fktpPos,
        title: isAmbulance ? (originFktp.name || 'Posisi Unit Ambulans') : originFktp.name,
        background: isAmbulance ? "#DC2626" : (isUserPin ? "#D97706" : (isSimMapped ? "#0284C7" : "#0066B3")),
        borderColor: "#FFFFFF",
        glyph: isAmbulance ? "🚑" : (isUserPin ? "📍" : (isSimMapped ? "S" : "F")),
        glyphColor: "#FFFFFF",
        scale: 1.25,
        isCircle: !isUserPin && !isAmbulance,
      });

      const originCategoryLabel = isAmbulance
        ? 'Titik Posisi Unit Ambulans (Asal Rute Gawat Darurat Lapangan)'
        : (isUserPin
          ? 'Titik Pin Simulasi Manual (Klik peta untuk memindahkan titik)'
          : (isSimMapped
            ? 'Faskes Simulasi Terpetakan (ODbL OSM / Data Mapped)'
            : 'Faskes Perujuk (Skenario Kudus)'));

      const infoWindow = new google.maps.InfoWindow({
        content: `
          <div style="padding: 6px; font-family: sans-serif; min-width: 210px;">
            <strong style="color: ${isAmbulance ? '#DC2626' : (isUserPin ? '#D97706' : (isSimMapped ? '#0284C7' : '#0066B3'))};">${originFktp.name || 'Titik Asal'}</strong>
            <div style="font-size: 11px; color: ${isAmbulance ? '#B91C1C' : (isUserPin ? '#B45309' : '#0284C7')}; font-weight: 600; margin-top: 2px;">
              ${originCategoryLabel}
            </div>
            <div style="font-size: 11px; color: #555; margin-top: 2px;">
              Kode: ${originFktp.code}<br/>
              Koordinat: ${fktpPos.lat.toFixed(5)}, ${fktpPos.lng.toFixed(5)}
            </div>
            ${isAmbulance ? `
              <div style="margin-top: 4px; font-size: 10px; color: #991B1B; background: #FEF2F2; padding: 4px 6px; border-radius: 4px; border: 1px solid #FECACA;">
                🚑 Titik asal rute darurat dihitung langsung dari posisi armada ambulans ini ke IGD rumah sakit rujukan.
              </div>
            ` : isUserPin ? `
              <div style="margin-top: 4px; font-size: 10px; color: #D97706; background: #FEF3C7; padding: 3px 6px; border-radius: 4px;">
                💡 Tips: Klik area mana saja pada peta untuk memindahkan titik awal simulasi.
              </div>
            ` : ''}
          </div>
        `
      });
      addMarkerClickListener(fktpMarker, () => {
        openInfoWindowSafely(infoWindow, fktpMarker, map);
      });
      markersRef.current.push(fktpMarker);

      // Draw dashed path between Patient -> FKTP (advisory approach)
      if (patientPos) {
        const patientToFktpLine = new google.maps.Polyline({
          path: [patientPos, fktpPos],
          geodesic: true,
          strokeColor: "#8B5CF6",
          strokeOpacity: 0.7,
          strokeWeight: 2,
          icons: [{
            icon: { path: "M 0,-1 0,1", strokeOpacity: 1, scale: 2 },
            offset: "0",
            repeat: "10px"
          }],
          map
        });
        polylinesRef.current.push(patientToFktpLine);
      }
    }

    // 3. Candidate Hospital Markers
    let selectedHospPos = null;
    candidates.forEach((cand) => {
      const hosp = cand.hospital || {};
      const breakdown = cand.breakdown || {};
      if (!hosp.location?.coordinates) return;

      const pos = {
        lat: hosp.location.coordinates[1],
        lng: hosp.location.coordinates[0]
      };
      bounds.extend(pos);

      const isLocked = breakdown.is_locked_by_safeguard;
      const isSelected = selectedHospitalCode === hosp.code;
      if (isSelected) {
        selectedHospPos = pos;
      }
      
      const isUnroutable = cand.rank === 0 || breakdown.safeguard_category === 'RUTE_TIDAK_TERSEDIA' || breakdown.duration_minutes == null;
      const isCatalog = isUnroutable || breakdown.capacity_status === "UNAVAILABLE" || hosp.capacity_status === "UNAVAILABLE" || breakdown.total_dws_score === null || breakdown.total_dws_score === undefined;
      const isBpjs = hosp.bpjs_contract_status === "VERIFIED";

      let pinColor = "#059669"; // Green
      if (isUnroutable) {
        pinColor = "#94A3B8"; // Slate grey for distant catalog comparison
      } else if (isCatalog) {
        pinColor = isBpjs ? "#0284C7" : "#64748B"; // Blue for verified BPJS catalog, Slate for non-BPJS
      } else if (isLocked) {
        pinColor = "#DC2626"; // Red
      } else if (breakdown.total_dws_score < 75) {
        pinColor = "#D97706"; // Amber
      }

      const marker = createMapMarker({
        google,
        map,
        position: pos,
        title: hosp.name,
        background: pinColor,
        borderColor: isSelected ? "#000000" : "#FFFFFF",
        glyphColor: "#FFFFFF",
        scale: isSelected ? 1.4 : 1.1,
        isSelected,
      });

      // Adaptive primary metric based on referralType
      let primaryMetricHtml = '';
      if (isUnroutable) {
        primaryMetricHtml = `• Status: <span style="color: #64748B; font-weight: 600;">Pembanding (&gt;250 km / luar jangkauan darat)</span>`;
      } else if (isCatalog) {
        primaryMetricHtml = `• Data: <span style="color: #64748B; font-style: italic;">Katalog Statis (Belum Terhubung)</span>`;
      } else if (referralType === 'GAWAT_DARURAT') {
        const trafficStatus = breakdown.traffic_condition || breakdown.traffic_status;
        const isHeuristic = (breakdown.route_data_provenance || breakdown.route_provenance) === 'HEURISTIC_ESTIMATE' || trafficStatus === 'ESTIMASI_SIMULASI';
        let trafficBadge = '<span style="color: #64748B; font-weight: 600;">Estimasi (Trafik Belum Tersedia)</span>';
        if (!isHeuristic) {
          if (trafficStatus === 'PADAT') {
            trafficBadge = '<span style="color: #DC2626; font-weight: 700;">Padat</span>';
          } else if (trafficStatus === 'RAMAI_LANCAR') {
            trafficBadge = '<span style="color: #D97706; font-weight: 700;">Ramai Lancar</span>';
          } else if (trafficStatus === 'LANCAR') {
            trafficBadge = '<span style="color: #2563EB; font-weight: 700;">Lancar</span>';
          }
        }
        const delayText = breakdown.traffic_delay_minutes > 0 ? ` (+${breakdown.traffic_delay_minutes} mnt macet)` : '';
        const provText = breakdown.route_data_provenance === 'LIVE_TRAFFIC_ESTIMATE'
          ? 'Live Traffic'
          : breakdown.route_data_provenance === 'CACHED_TRAFFIC_ESTIMATE'
            ? 'Cache Trafik'
            : isHeuristic
              ? 'Estimasi Jarak Lurus'
              : (breakdown.route_provenance || 'Estimasi Darurat');
        primaryMetricHtml = `• Trafik: ${trafficBadge}${delayText} (${provText})<br/>• Kesiapan IGD: <span style="color: #DC2626; font-weight: 600;">Wajib Konfirmasi Telepon RS</span> (BOR: <b>${breakdown.bor != null ? `${breakdown.bor}%` : '-'}</b>)`;
      } else if (referralType === 'RAWAT_INAP') {
        primaryMetricHtml = `• Rawat Inap: BOR <b>${breakdown.bor != null ? `${breakdown.bor}%` : '-'}</b> (${breakdown.available_beds != null ? `${breakdown.available_beds} TT Kosong` : 'Simulasi PETA-JKN'})`;
      } else {
        primaryMetricHtml = `• Rawat Jalan: Sisa <b>${breakdown.quota_remaining != null ? `${breakdown.quota_remaining} slot` : '-'}</b> (BOR: <b>${breakdown.bor != null ? `${breakdown.bor}%` : '-'}</b>)`;
      }

      const infoContent = `
        <div style="padding: 6px 8px; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; min-width: 210px; max-width: 260px;">
          <div style="display: flex; align-items: center; justify-content: space-between; gap: 6px; margin-bottom: 4px;">
            <span style="font-size: 10px; font-weight: 700; text-transform: uppercase; color: ${pinColor};">
              ${isUnroutable 
                ? 'Pembanding Katalog' 
                : isCatalog 
                  ? (isBpjs ? 'Mitra BPJS' : 'Direktori Umum')
                  : (isLocked ? 'Terkunci Safeguard' : `Peringkat #${cand.rank || '-'}`)}
            </span>
            ${!isCatalog && !isUnroutable && breakdown.total_dws_score != null ? `
              <span style="font-size: 11px; font-weight: 800; color: ${isLocked ? '#DC2626' : '#0284C7'};">
                ${isLocked ? '0.0 pt' : `${breakdown.total_dws_score.toFixed(1)} pt`}
              </span>
            ` : ''}
          </div>
          <strong style="font-size: 12px; color: #0F172A; display: block; line-height: 1.3;">${hosp.name}</strong>
          <div style="font-size: 11px; color: #475569; margin-top: 4px; line-height: 1.4;">
            <div>• Rute: <b>${isUnroutable ? 'Tidak Terhubung Rute Darat' : `${breakdown.duration_minutes != null ? `${breakdown.duration_minutes} mnt` : '-'} (${(breakdown.road_distance_km || breakdown.distance_km || 0).toFixed(1)} km)`}</b></div>
            <div>${primaryMetricHtml}</div>
          </div>
          ${(isLocked && breakdown.safeguard_reason) ? `
            <div style="margin-top: 5px; font-size: 10px; background: #FEF2F2; color: #DC2626; padding: 3px 6px; border-radius: 4px; border: 1px solid #FECACA;">
              ${breakdown.safeguard_reason}
            </div>
          ` : ''}
        </div>
      `;

      const infoWindow = new google.maps.InfoWindow({ content: infoContent });
      addMarkerClickListener(marker, () => {
        openInfoWindowSafely(infoWindow, marker, map);
        if (onSelectHospital) onSelectHospital(hosp.code);
      });
      addMarkerHoverListener(marker, () => {
        openInfoWindowSafely(infoWindow, marker, map);
      });

      if (isSelected) {
        openInfoWindowSafely(infoWindow, marker, map);
      }

      markersRef.current.push(marker);
    });

    // 4. Draw Official Referral Line from Origin (FKTP/Ambulance/Pin) -> Selected Hospital
    const selectedCand = candidates.find(r => (r.hospital?.code || r.hospital?.id) === selectedHospitalCode);
    const isSelectedUnroutable = selectedCand && (selectedCand.rank === 0 || selectedCand.breakdown?.safeguard_category === 'RUTE_TIDAK_TERSEDIA' || selectedCand.breakdown?.duration_minutes == null);

    if (fktpPos && selectedHospPos && !isSelectedUnroutable) {
      const isEmergency = referralType === 'GAWAT_DARURAT';
      const breakdown = selectedCand?.breakdown || {};
      const encodedPolyline = breakdown.encoded_polyline;
      const speedIntervals = breakdown.speed_reading_intervals;

      const drawRoute = (decodedPoints) => {
        if (!decodedPoints || decodedPoints.length < 2) return;
        if (isEmergency) {
          // White casing + traffic-coloured segments
          const emergencyCasing = new google.maps.Polyline({
            path: decodedPoints, geodesic: true,
            strokeColor: '#FFFFFF', strokeOpacity: 0.7, strokeWeight: 10, map
          });
          polylinesRef.current.push(emergencyCasing);
          const segments = buildTrafficSegments(decodedPoints, speedIntervals);
          segments.forEach((seg) => {
            const poly = new google.maps.Polyline({
              path: seg.path, geodesic: true,
              strokeColor: seg.color, strokeOpacity: 0.95, strokeWeight: 6,
              icons: [{ icon: { path: google.maps.SymbolPath.FORWARD_CLOSED_ARROW, scale: 3, fillColor: seg.color, fillOpacity: 1, strokeColor: '#FFFFFF', strokeWeight: 1 }, offset: '40px', repeat: '100px' }],
              map
            });
            polylinesRef.current.push(poly);
          });
        } else {
          // White casing + blue fill + direction arrows
          const casing = new google.maps.Polyline({
            path: decodedPoints, geodesic: true,
            strokeColor: '#FFFFFF', strokeOpacity: 0.7, strokeWeight: 10, map
          });
          polylinesRef.current.push(casing);
          const roadPoly = new google.maps.Polyline({
            path: decodedPoints, geodesic: true,
            strokeColor: '#0066B3', strokeOpacity: 0.95, strokeWeight: 6,
            icons: [{ icon: { path: google.maps.SymbolPath.FORWARD_CLOSED_ARROW, scale: 3, fillColor: '#0066B3', fillOpacity: 1, strokeColor: '#FFFFFF', strokeWeight: 1 }, offset: '40px', repeat: '100px' }],
            map
          });
          polylinesRef.current.push(roadPoly);
        }
      };

      if (encodedPolyline) {
        // Backend provided real road geometry (Routes API v2)
        drawRoute(decodePolyline(encodedPolyline));
      } else {
        // Backend routing APIs are blocked on this key.
        // 1. Draw the heuristic line IMMEDIATELY — zero latency for the user.
        // 2. Silently attempt DirectionsService in the background.
        // 3. If it succeeds → remove heuristic and replace with real road geometry.
        // 4. If denied/timeout (3 s) → heuristic stays, no visible delay.

        const lineColor = isEmergency ? '#DC2626' : '#0066B3';

        // Defined before use — draw immediately as a placeholder
        const heuristicPolylines = [];
        const drawHeuristicLine = () => {
          const casingLine = new google.maps.Polyline({
            path: [fktpPos, selectedHospPos], geodesic: true,
            strokeColor: '#FFFFFF', strokeOpacity: 0.6, strokeWeight: 8, map
          });
          polylinesRef.current.push(casingLine);
          heuristicPolylines.push(casingLine);
          const mainLine = new google.maps.Polyline({
            path: [fktpPos, selectedHospPos], geodesic: true,
            strokeColor: lineColor, strokeOpacity: 0.85, strokeWeight: 5,
            icons: [{ icon: { path: google.maps.SymbolPath.FORWARD_CLOSED_ARROW, scale: 3, fillColor: lineColor, fillOpacity: 1, strokeColor: '#FFFFFF', strokeWeight: 1 }, offset: '40px', repeat: '80px' }],
            map
          });
          polylinesRef.current.push(mainLine);
          heuristicPolylines.push(mainLine);
        };

        drawHeuristicLine(); // straight-line estimate — no routing API available with this key
      }
    }

    if (!bounds.isEmpty()) {
      const ne = bounds.getNorthEast();
      const sw = bounds.getSouthWest();
      if (ne.equals(sw)) {
        map.setCenter(bounds.getCenter());
        map.setZoom(13);
      } else {
        map.fitBounds(bounds, { top: 40, right: 40, bottom: 60, left: 40 });
      }
    } else {
      // Bounds is empty: clean recenter so old viewport doesn't freeze on previous region
      if (fktpPos) {
        map.setCenter(fktpPos);
        map.setZoom(13);
      } else if (patientPos) {
        map.setCenter(patientPos);
        map.setZoom(12);
      } else {
        map.setCenter({ lat: -2.5489, lng: 118.0149 }); // Center of Indonesia archipelago
        map.setZoom(5);
      }
    }
  }, [mode, candidates, originFktp, patientLocation, selectedHospitalCode, mapReady, referralType]);

  // 3. Render Markers for DIRECTORY Mode (National / Regional Facility Exploration)
  useEffect(() => {
    if (mode !== 'directory') return;
    if (!mapReady || !mapInstanceRef.current || !window.google) return;

    const google = window.google;
    const map = mapInstanceRef.current;

    // Clear old markers & polylines
    markersRef.current.forEach(m => {
      if (m.setMap) m.setMap(null);
      m.map = null;
    });
    markersRef.current = [];
    polylinesRef.current.forEach(p => p.setMap(null));
    polylinesRef.current = [];

    const bounds = new google.maps.LatLngBounds();
    let hasCoordsCount = 0;
    let selectedFacilityPos = null;

    facilities.forEach((fac) => {
      if (!fac.location || !fac.location.coordinates || fac.location.coordinates.length < 2) {
        return; // Skip facilities without valid coordinates for pin rendering
      }

      const lng = fac.location.coordinates[0];
      const lat = fac.location.coordinates[1];
      const pos = { lat, lng };

      hasCoordsCount++;
      bounds.extend(pos);

      const isSelected = selectedFacilityId === fac.facility_id || selectedFacilityId === fac.code;
      if (isSelected) {
        selectedFacilityPos = pos;
      }

      // Pin Color Determination
      const cap = fac.capacity_summary || {};
      const isLocked = cap.is_safeguard_locked;
      const isBPJS = fac.bpjs_contract_status === 'VERIFIED';
      const isSim = cap.data_mode === 'SIMULATION';

      let pinBg = '#10B981'; // Green (BPJS Active)
      if (isLocked) {
        pinBg = '#DC2626'; // Red (Overcapacity Locked)
      } else if (isSim) {
        pinBg = '#0066B3'; // Blue (Simulation Environment)
      } else if (!isBPJS) {
        pinBg = '#64748B'; // Slate (Non-BPJS / Unverified)
      }

      // Glyph: Hospital Class (A, B, C, D)
      const rawClass = fac.hospital_class ? fac.hospital_class.replace(/Kelas\s*/i, '').trim().toUpperCase() : 'C';
      const glyph = ['A', 'B', 'C', 'D'].includes(rawClass) ? rawClass : '+';

      const marker = createMapMarker({
        google,
        map,
        position: pos,
        title: fac.name,
        background: pinBg,
        borderColor: isSelected ? '#000000' : '#FFFFFF',
        glyph,
        glyphColor: '#FFFFFF',
        scale: isSelected ? 1.4 : 1.05,
        isSelected,
      });

      // Escape utility for safe InfoWindow HTML
      const esc = (txt) => {
        if (!txt) return '';
        return String(txt).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
      };

      const infoHtml = `
        <div style="padding: 10px; font-family: system-ui, -apple-system, sans-serif; min-width: 250px; max-width: 320px;">
          <div style="display: flex; gap: 6px; align-items: center; margin-bottom: 6px; flex-wrap: wrap;">
            <span style="font-size: 10px; font-weight: 700; background: ${pinBg}; color: white; padding: 2px 6px; border-radius: 4px;">
              KELAS ${esc(rawClass)}
            </span>
            <span style="font-size: 10px; font-weight: 600; background: ${isBPJS ? '#ECFDF5' : '#F1F5F9'}; color: ${isBPJS ? '#047857' : '#475569'}; padding: 2px 6px; border-radius: 4px; border: 1px solid ${isBPJS ? '#A7F3D0' : '#CBD5E1'};">
              ${isBPJS ? 'BPJS KESEHATAN AKTIF' : 'NON-BPJS'}
            </span>
          </div>

          <strong style="font-size: 13px; color: #0F172A; display: block; line-height: 1.3; margin-bottom: 4px;">
            ${esc(fac.name)}
          </strong>

          <div style="font-size: 11px; color: #475569; margin-bottom: 6px; line-height: 1.4;">
            ${esc(fac.address || '')}, ${esc(fac.regency_city || '')}, ${esc(fac.province || '')}
          </div>

          <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 6px; padding: 6px 8px; font-size: 11px; margin-bottom: 8px;">
            <div style="font-weight: 600; color: #1E293B; margin-bottom: 2px;">
              Data Kapasitas: <span style="color: ${isSim ? '#0284C7' : cap.data_mode === 'LIVE' ? '#059669' : '#64748B'};">
                ${cap.data_mode === 'SIMULATION' ? 'SIMULASI LOKAL PETA-JKN' : cap.data_mode === 'LIVE' ? 'DATA RESMI TERHUBUNG' : 'Katalog Statis'}
              </span>
            </div>
            ${cap.bor !== null && cap.bor !== undefined ? `
              <div>• BOR RS: <b>${cap.bor}%</b> ${isLocked ? '<span style="color: #DC2626; font-weight: 700;">(SAFEGUARD LOCKED)</span>' : ''}</div>
              <div>• Tempat Tidur: <b>${cap.occupied_beds ?? '-'} / ${cap.total_beds ?? '-'}</b> (Tersedia: ${cap.available_beds ?? '-'})</div>
            ` : `
              <div style="color: #64748B; font-style: italic;">• ${esc(cap.note || 'Data kapasitas belum terhubung ke prototipe')}</div>
            `}
          </div>

          <button
            id="btn-select-${esc(fac.facility_id)}"
            style="width: 100%; background: #0066B3; color: white; border: none; padding: 6px 12px; border-radius: 6px; font-size: 11px; font-weight: 600; cursor: pointer; text-align: center;"
          >
            Pilih &amp; Lihat Detail
          </button>
        </div>
      `;

      addMarkerClickListener(marker, () => {
        if (infoWindowRef.current) {
          infoWindowRef.current.setContent(infoHtml);
          openInfoWindowSafely(infoWindowRef.current, marker, map);

          setTimeout(() => {
            const btn = document.getElementById(`btn-select-${fac.facility_id}`);
            if (btn) {
              btn.onclick = () => {
                if (onSelectFacility) onSelectFacility(fac);
              };
            }
          }, 100);
        }
        if (onSelectFacility) onSelectFacility(fac);
      });

      markersRef.current.push(marker);
    });

    // Auto-fit or center
    if (selectedFacilityPos) {
      map.setCenter(selectedFacilityPos);
      map.setZoom(14);
    } else if (hasCoordsCount > 1) {
      map.fitBounds(bounds, { top: 40, right: 40, bottom: 60, left: 40 });
    } else if (hasCoordsCount === 1) {
      map.setCenter(bounds.getCenter());
      map.setZoom(12);
    }
  }, [mode, facilities, selectedFacilityId, mapReady]);

  const mapCardClass = `map-card ${
    viewMode === 'map'
      ? 'full-map'
      : (mode === 'referral' && candidates.length > 0) || (mode === 'directory' && facilities.length > 0)
        ? 'post-search'
        : 'pre-search'
  }`;

  return (
    <div className={mapCardClass}>
      <div 
        ref={mapContainerRef} 
        className="map-viewport" 
        style={{ display: mapError ? 'none' : 'block' }} 
      />

      {/* Fallback View when Google Maps JavaScript SDK fails or is offline */}
      {mapError && (
        <div className="map-fallback-view">
          <MapPin size={36} color="#0066B3" style={{ marginBottom: 10 }} />
          <h4 style={{ fontWeight: 700, color: '#1E293B', marginBottom: 6 }}>
            {mode === 'directory'
              ? 'Peta Direktori Fasilitas Kesehatan Nasional'
              : (originFktp ? `Peta Geospasial Rujukan (${originFktp.name})` : 'Peta Geospasial Rujukan Fasilitas Kesehatan')}
          </h4>
          <p style={{ fontSize: '0.82rem', color: '#64748B', maxWidth: 460 }}>
            {mode === 'directory'
              ? `Menampilkan ${facilities.length} fasilitas kesehatan terdaftar secara nasional dengan dukungan navigasi tabular.`
              : (candidates.length > 0
                  ? `Visualisasi rujukan dari ${originFktp ? originFktp.name : 'FKTP Asal'} ke ${candidates.length} Rumah Sakit Rujukan berbasis koordinat resmi.`
                  : 'Belum ada kandidat rumah sakit rujukan yang dipilih atau sesuai filter saat ini.')}
          </p>

          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', justifyContent: 'center', marginTop: 14, maxHeight: 220, overflowY: 'auto' }}>
            {mode === 'directory' ? (
              facilities.slice(0, 12).map((fac) => {
                const isSelected = selectedFacilityId === fac.facility_id || selectedFacilityId === fac.code;
                const isBPJS = fac.bpjs_contract_status === 'VERIFIED';
                return (
                  <div
                    key={fac.facility_id}
                    onClick={() => onSelectFacility && onSelectFacility(fac)}
                    style={{
                      padding: '8px 12px',
                      borderRadius: '8px',
                      background: isSelected ? '#EFF6FF' : 'white',
                      border: `1px solid ${isSelected ? '#3B82F6' : '#CBD5E1'}`,
                      cursor: 'pointer',
                      fontSize: '0.78rem',
                      textAlign: 'left',
                      minWidth: '180px'
                    }}
                  >
                    <div style={{ fontWeight: 700, color: '#1E293B' }}>{fac.name}</div>
                    <div style={{ color: '#64748B', fontSize: '0.72rem' }}>
                      Kelas {fac.hospital_class} • {isBPJS ? 'BPJS' : 'Non-BPJS'} • {fac.regency_city}
                    </div>
                  </div>
                );
              })
            ) : candidates.length === 0 ? (
              <div style={{ color: '#94A3B8', fontSize: '0.8rem', padding: '16px 12px', textAlign: 'center' }}>
                Belum ada kandidat faskes rujukan untuk ditampilkan pada peta.
              </div>
            ) : (
              candidates.map((c) => {
                const hosp = c.hospital || {};
                const breakdown = c.breakdown || {};
                const isLocked = breakdown.is_locked_by_safeguard;
                const isSelected = selectedHospitalCode === hosp.code;
                return (
                  <div
                    key={hosp.code}
                    onClick={() => onSelectHospital && onSelectHospital(hosp.code)}
                    style={{
                      padding: '8px 12px',
                      borderRadius: '8px',
                      background: isLocked ? '#FEF2F2' : isSelected ? '#EFF6FF' : 'white',
                      border: `1px solid ${isLocked ? '#FECACA' : isSelected ? '#3B82F6' : '#CBD5E1'}`,
                      cursor: 'pointer',
                      fontSize: '0.78rem',
                      textAlign: 'left'
                    }}
                  >
                    <div style={{ fontWeight: 700, color: isLocked ? '#DC2626' : '#1E293B' }}>
                      {hosp.name}
                    </div>
                    <div style={{ color: '#64748B', fontSize: '0.72rem' }}>
                      {breakdown.duration_minutes != null ? `${breakdown.duration_minutes} mnt` : ''}
                      {breakdown.bor != null ? ` • BOR ${breakdown.bor}%` : ' • Katalog'}
                      {isLocked && breakdown.total_dws_score != null ? ' (LOCKED)' : ''}
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
      )}

      {/* Map Legend Overlay */}
      <div className="map-legend-overlay" aria-label="Legenda Status Fasilitas Peta">
        {mode === 'referral' ? (
          <>
            {patientLocation && (
              <div className="legend-item">
                <span className="legend-dot" style={{ background: '#8B5CF6' }}></span>
                <span>{(patientLocation.source === 'GOOGLE_MAPS_GEOCODER' || patientLocation.source === 'BUILTIN_ADMINISTRATIVE_CENTROID') ? 'Pasien (Perkiraan Wilayah)' : 'Pasien (GPS)'}</span>
              </div>
            )}
            {originFktp?.code === 'LOKASI_AMBULANS' ? (
              <div className="legend-item">
                <span className="legend-dot" style={{ background: '#DC2626' }}></span>
                <span>Titik Ambulans (🚑)</span>
              </div>
            ) : originFktp?.code === 'SIMULATED_USER_PIN' ? (
              <div className="legend-item">
                <span className="legend-dot" style={{ background: '#D97706' }}></span>
                <span>Pin Manual (📍)</span>
              </div>
            ) : (
              <div className="legend-item">
                <span className="legend-dot" style={{ background: '#0066B3' }}></span>
                <span>FKTP Perujuk</span>
              </div>
            )}
            <div className="legend-item">
              <span className="legend-dot" style={{ background: '#059669' }}></span>
              <span>Skor DWS Tinggi (≥75)</span>
            </div>
            <div className="legend-item">
              <span className="legend-dot" style={{ background: '#D97706' }}></span>
              <span>Skor DWS Sedang (&lt;75)</span>
            </div>
            <div className="legend-item">
              <span className="legend-dot" style={{ background: '#DC2626' }}></span>
              <span>Terkunci Safeguard (BOR ≥85% / Kuota 0)</span>
            </div>
            <div className="legend-item">
              <span className="legend-dot" style={{ background: '#0284C7' }}></span>
              <span>Katalog Terdaftar</span>
            </div>
            <div className="legend-item">
              <span className="legend-dot" style={{ background: '#94A3B8' }}></span>
              <span>Pembanding Katalog (&gt;250 km)</span>
            </div>
            {referralType === 'GAWAT_DARURAT' && (
              <div style={{ width: '100%', marginTop: 4, paddingTop: 4, borderTop: '1px solid #E2E8F0', display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                <div className="legend-item" title="Lalu Lintas Lancar">
                  <span style={{ display: 'inline-block', width: 12, height: 4, background: '#2563EB', borderRadius: 2, marginRight: 3 }}></span>
                  <span style={{ fontSize: '0.68rem' }}>Lancar</span>
                </div>
                <div className="legend-item" title="Lalu Lintas Ramai Lancar">
                  <span style={{ display: 'inline-block', width: 12, height: 4, background: '#D97706', borderRadius: 2, marginRight: 3 }}></span>
                  <span style={{ fontSize: '0.68rem' }}>Ramai</span>
                </div>
                <div className="legend-item" title="Lalu Lintas Macet / Padat">
                  <span style={{ display: 'inline-block', width: 12, height: 4, background: '#DC2626', borderRadius: 2, marginRight: 3 }}></span>
                  <span style={{ fontSize: '0.68rem' }}>Padat</span>
                </div>
                <div className="legend-item" title="Estimasi Garis Lurus (Trafik Belum Tersedia)">
                  <span style={{ display: 'inline-block', width: 12, height: 4, borderTop: '2px dashed #64748B', marginRight: 3 }}></span>
                  <span style={{ fontSize: '0.68rem' }}>Simulasi Jarak</span>
                </div>
              </div>
            )}
          </>
        ) : (
          <>
            <div className="legend-item">
              <span className="legend-dot" style={{ background: '#10B981' }}></span>
              <span>BPJS Aktif</span>
            </div>
            <div className="legend-item">
              <span className="legend-dot" style={{ background: '#0066B3' }}></span>
              <span>Data Simulasi</span>
            </div>
            <div className="legend-item">
              <span className="legend-dot" style={{ background: '#64748B' }}></span>
              <span>Non-BPJS</span>
            </div>
            <div className="legend-item">
              <span className="legend-dot" style={{ background: '#DC2626' }}></span>
              <span>Terkunci BOR</span>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
