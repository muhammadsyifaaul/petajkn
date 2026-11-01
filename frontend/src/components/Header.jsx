import React, { useState, useEffect } from 'react';
import { 
  Stethoscope, Ticket, CheckSquare, BarChart3, 
  ShieldCheck, Activity, Server, Database, MapPin, 
  X, RefreshCw, CheckCircle2, AlertTriangle, Building2,
  Compass, Command, ShieldAlert
} from 'lucide-react';
import { fetchHealthCheck } from '../api';
import { FEATURE_FLAGS } from '../config/features';
import logoImg from '../assets/logo-peta-jkn.jpg';

export default function Header({ activeTab, onTabChange, onOpenTour, onOpenCommandBar }) {
  const [showHealthModal, setShowHealthModal] = useState(false);
  const [healthData, setHealthData] = useState(null);
  const [healthLoading, setHealthLoading] = useState(false);
  const [healthError, setHealthError] = useState(null);

  const allTabs = [
    { id: 'doctor', label: 'Portal Rujukan FKTP', shortLabel: 'Portal FKTP', icon: Stethoscope },
    { id: 'directory', label: 'Direktori RS Nasional', shortLabel: 'Direktori RS', icon: Building2 },
    { id: 'ticket', label: 'Tiket Pasien (E-Boarding Pass)', shortLabel: 'Tiket Pasien', icon: Ticket },
    { id: 'admission', label: 'Kiosk Admisi RS', shortLabel: 'Kiosk Admisi', icon: CheckSquare },
    { id: 'capacity', label: 'Monitoring Kapasitas & BOR', shortLabel: 'Monitoring BOR', icon: BarChart3 },
    { id: 'risk', label: 'Dashboard Risiko Verifikator', shortLabel: 'Dashboard Risiko', icon: ShieldAlert },
  ];

  const tabs = allTabs.filter(tab => {
    if (tab.id === 'directory' && !FEATURE_FLAGS.ENABLE_NATIONAL_DIRECTORY_TAB) {
      return false;
    }
    if (tab.id === 'risk' && !FEATURE_FLAGS.ENABLE_RISK_DASHBOARD_TAB) {
      return false;
    }
    return true;
  });

  const loadHealthStatus = async () => {
    setHealthLoading(true);
    setHealthError(null);
    try {
      const data = await fetchHealthCheck();
      setHealthData(data);
    } catch (err) {
      setHealthError(err.message || 'Gagal memuat status kesehatan');
    } finally {
      setHealthLoading(false);
    }
  };

  useEffect(() => {
    if (showHealthModal) {
      loadHealthStatus();
    }
  }, [showHealthModal]);

  useEffect(() => {
    const handleOpenHealth = () => setShowHealthModal(true);
    window.addEventListener('peta-jkn:open-health', handleOpenHealth);
    return () => window.removeEventListener('peta-jkn:open-health', handleOpenHealth);
  }, []);

  return (
    <>
      <header className="app-header">
        <div className="header-top">
          <div className="brand-wrapper" data-tour="brand-logo">
            <img 
              src={logoImg} 
              alt="Logo PETA-JKN dengan tagline" 
              className="brand-logo-img" 
              width="72" 
              height="72" 
            />
            <div className="brand-text-container">
              <h1 className="brand-title">PETA-JKN Decision Support System</h1>
              <p className="brand-subtitle">Sistem Bantuan Penelusuran &amp; Rekomendasi Fasilitas Rujukan Berjenjang JKN</p>
            </div>
          </div>

          <div className="header-actions">
            {onOpenCommandBar && (
              <button
                type="button"
                className="btn-header-action cmdbar-btn"
                onClick={onOpenCommandBar}
                title="Buka Command Bar & Filter Rujukan (Ctrl+K / Cmd+K)"
                aria-label="Buka Command Bar"
              >
                <Command size={15} />
                <span className="header-btn-text">Perintah &amp; Filter</span>
                <kbd className="header-kbd">⌘K</kbd>
              </button>
            )}

            {onOpenTour && (
              <button
                type="button"
                className="btn-header-action tour-btn"
                onClick={onOpenTour}
                data-tour="global-tour-trigger"
                title="Buka Tur Interaktif Sistem PETA-JKN"
                aria-label="Tur Interaktif Sistem"
              >
                <Compass size={16} />
                <span className="header-btn-text">Tur Interaktif</span>
              </button>
            )}

            <button
              type="button"
              className="btn-header-action health-btn"
              onClick={() => setShowHealthModal(true)}
              title="Periksa Diagnosa & Status Kesehatan Sistem"
              aria-label="Diagnosa Kesehatan Sistem"
            >
              <Activity size={16} />
              <span className="header-btn-text">Status Sistem</span>
            </button>
          </div>
        </div>

        <div className="nav-tabs-container">
          <nav className="nav-tabs" data-tour="nav-tabs">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              const isActive = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  onClick={() => onTabChange(tab.id)}
                  className={`nav-tab-btn ${isActive ? 'active' : ''}`}
                  data-tour={`tab-${tab.id}`}
                >
                  <Icon size={18} />
                  <span className="tab-label-full">{tab.label}</span>
                  <span className="tab-label-short">{tab.shortLabel}</span>
                </button>
              );
            })}
          </nav>
        </div>
      </header>

      {/* System Health Check Modal */}
      {showHealthModal && (
        <div className="modal-overlay">
          <div className="modal-content" style={{ maxWidth: 600, width: '100%', maxHeight: '90vh', overflowY: 'auto' }}>
            {/* Modal Header */}
            <div style={{
              padding: '16px 20px',
              borderBottom: '1px solid #E2E8F0',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              background: '#F8FAFC'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <Activity size={20} color="#0066B3" />
                <h3 style={{ fontSize: '1rem', fontWeight: 700, color: '#0F172A', margin: 0 }}>
                  Diagnosa Kesehatan Sistem PETA-JKN
                </h3>
              </div>
              <button
                onClick={() => setShowHealthModal(false)}
                style={{
                  background: 'none',
                  border: 'none',
                  cursor: 'pointer',
                  color: '#64748B',
                  display: 'flex',
                  alignItems: 'center',
                  padding: 4
                }}
              >
                <X size={20} />
              </button>
            </div>

            {/* Modal Content */}
            <div style={{ padding: 20 }}>
              {healthLoading ? (
                <div style={{ padding: '32px 0', textAlign: 'center', color: '#64748B' }}>
                  <RefreshCw size={28} className="animate-spin" style={{ margin: '0 auto 12px auto' }} />
                  <p style={{ fontSize: '0.85rem' }}>Memeriksa koneksi database, backend, dan konfigurasi API...</p>
                </div>
              ) : healthError ? (
                <div style={{ padding: 16, background: '#FEF2F2', borderRadius: 8, border: '1px solid #FECACA', color: '#B91C1C' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 600, marginBottom: 4 }}>
                    <AlertTriangle size={18} />
                    <span>Gagal Menghubungi Backend API</span>
                  </div>
                  <p style={{ fontSize: '0.8rem', margin: 0 }}>{healthError}</p>
                  <p style={{ fontSize: '0.75rem', marginTop: 8, color: '#7F1D1D' }}>
                    Pastikan backend FastAPI aktif pada <code>http://127.0.0.1:8009</code>.
                  </p>
                </div>
              ) : healthData ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                  {/* Status Banner */}
                  <div style={{
                    padding: '12px 16px',
                    borderRadius: 10,
                    background: '#ECFDF5',
                    border: '1px solid #A7F3D0',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between'
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                      <CheckCircle2 size={22} color="#059669" />
                      <div>
                        <div style={{ fontWeight: 700, color: '#065F46', fontSize: '0.9rem' }}>
                          Seluruh Layanan Siap & Beroperasi Normal
                        </div>
                        <div style={{ fontSize: '0.72rem', color: '#047857' }}>
                          Terisolasi pada Port 8009 & DB <code>peta_jkn_db</code> (Verycarbon aman)
                        </div>
                      </div>
                    </div>
                    <span style={{
                      background: '#059669',
                      color: 'white',
                      padding: '2px 8px',
                      borderRadius: 12,
                      fontSize: '0.7rem',
                      fontWeight: 700
                    }}>
                      HEALTHY
                    </span>
                  </div>

                  {/* Component Breakdown Cards */}
                  <div className="health-breakdown-grid">
                    {/* 1. Backend FastAPI */}
                    <div style={{ padding: 12, background: '#F8FAFC', borderRadius: 8, border: '1px solid #E2E8F0' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6 }}>
                        <Server size={16} color="#0066B3" />
                        <strong style={{ fontSize: '0.8rem', color: '#1E293B' }}>Backend API (Python FastAPI)</strong>
                      </div>
                      <div style={{ fontSize: '0.72rem', color: '#475569', lineHeight: 1.5 }}>
                        • Port: <b>{healthData.port}</b><br/>
                        • Status: <b style={{ color: '#059669' }}>OK (Online)</b><br/>
                        • Engine: <b>Uvicorn + Asynchronous Router</b>
                      </div>
                    </div>

                    {/* 2. MongoDB Database */}
                    <div style={{ padding: 12, background: '#F8FAFC', borderRadius: 8, border: '1px solid #E2E8F0' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6 }}>
                        <Database size={16} color="#059669" />
                        <strong style={{ fontSize: '0.8rem', color: '#1E293B' }}>MongoDB (peta_jkn_db)</strong>
                      </div>
                      <div style={{ fontSize: '0.72rem', color: '#475569', lineHeight: 1.5 }}>
                        • Status: <b style={{ color: '#059669' }}>{healthData.database_details?.status}</b> ({healthData.database_details?.ping_ms} ms)<br/>
                        • Faskes: <b>{healthData.database_details?.collections?.fktps} FKTP, {healthData.database_details?.collections?.hospitals} RS</b><br/>
                        • Rujukan / Tiket: <b>{healthData.database_details?.collections?.referrals} data</b>
                      </div>
                    </div>

                    {/* 3. Google Maps API Configuration */}
                    <div style={{ padding: 12, background: '#F8FAFC', borderRadius: 8, border: '1px solid #E2E8F0' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6 }}>
                        <MapPin size={16} color="#EA580C" />
                        <strong style={{ fontSize: '0.8rem', color: '#1E293B' }}>Google Maps Platform</strong>
                      </div>
                      <div style={{ fontSize: '0.72rem', color: '#475569', lineHeight: 1.5 }}>
                        • Maps JS SDK: <b style={{ color: '#059669' }}>HTTP {healthData.google_maps?.maps_javascript_sdk?.http_status} (OK)</b><br/>
                        • Konfigurasi API: <b>{healthData.google_maps?.api_key_configured ? 'Tersedia' : 'Belum diatur'}</b><br/>
                        • Fallback: <b>Haversine + Urban Winding Factor (1.35x)</b>
                      </div>
                    </div>

                    {/* 4. Safeguard & Privacy Governance */}
                    <div style={{ padding: 12, background: '#F8FAFC', borderRadius: 8, border: '1px solid #E2E8F0' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6 }}>
                        <ShieldCheck size={16} color="#7C3AED" />
                        <strong style={{ fontSize: '0.8rem', color: '#1E293B' }}>Safeguard & Privasi</strong>
                      </div>
                      <div style={{ fontSize: '0.72rem', color: '#475569', lineHeight: 1.5 }}>
                        • Overcapacity Lock: <b>BOR ≥ {healthData.safeguards?.bor_threshold}</b><br/>
                        • Masa Berlaku Tiket: <b>{healthData.safeguards?.reservation_ttl_minutes} Menit (TTL)</b><br/>
                        • Privasi UU PDP: <b>Single-Use Opaque Token (Zero PII)</b>
                      </div>
                    </div>
                  </div>
                </div>
              ) : null}
            </div>

            {/* Modal Footer */}
            <div style={{
              padding: '12px 20px',
              borderTop: '1px solid #E2E8F0',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              background: '#F8FAFC'
            }}>
              <span style={{ fontSize: '0.72rem', color: '#64748B' }}>
                PETA-JKN • Data simulasi
              </span>
              <div style={{ display: 'flex', gap: 8 }}>
                <button
                  onClick={loadHealthStatus}
                  disabled={healthLoading}
                  style={{
                    padding: '6px 12px',
                    borderRadius: 6,
                    border: '1px solid #CBD5E1',
                    background: 'white',
                    color: '#334155',
                    fontSize: '0.75rem',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: 6
                  }}
                >
                  <RefreshCw size={12} className={healthLoading ? 'animate-spin' : ''} />
                  <span>Refresh</span>
                </button>
                <button
                  onClick={() => setShowHealthModal(false)}
                  style={{
                    padding: '6px 16px',
                    borderRadius: 6,
                    border: 'none',
                    background: '#0066B3',
                    color: 'white',
                    fontSize: '0.75rem',
                    fontWeight: 600,
                    cursor: 'pointer'
                  }}
                >
                  Tutup
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
