import React, { useState, useEffect } from 'react';
import { 
  fetchHospitalList, 
  updateCapacity, 
  fetchAuditLogs,
  fetchSiranapSimulationCatalog
} from '../api';
import { 
  BarChart3, 
  Sliders, 
  ShieldAlert, 
  ShieldCheck, 
  RefreshCw, 
  History,
  Activity,
  BedDouble,
  Search,
  Filter,
  AlertCircle,
  X,
  Loader2
} from 'lucide-react';
import InfoButton from './InfoButton';

export default function CapacityMonitor() {
  const [hospitals, setHospitals] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [siranapHospitals, setSiranapHospitals] = useState([]);
  const [siranapPage, setSiranapPage] = useState(1);
  const [siranapPageInfo, setSiranapPageInfo] = useState({ total: 0, total_pages: 1 });
  const [siranapSearchQ, setSiranapSearchQ] = useState('');
  const [siranapProvince, setSiranapProvince] = useState('');
  const [siranapAppliedQ, setSiranapAppliedQ] = useState('');
  const [siranapAppliedProvince, setSiranapAppliedProvince] = useState('');
  const [siranapAvailableProvinces, setSiranapAvailableProvinces] = useState([]);
  const [siranapLoading, setSiranapLoading] = useState(false);
  const [siranapError, setSiranapError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [updating, setUpdating] = useState(false);

  // Simulation State
  const [simHospitalCode, setSimHospitalCode] = useState('');
  const [simBor, setSimBor] = useState(50);
  const [simServiceCode, setSimServiceCode] = useState('POLI_JANTUNG');
  const [simQuota, setSimQuota] = useState(15);
  const [simSuccessMsg, setSimSuccessMsg] = useState('');
  const [simErrorMsg, setSimErrorMsg] = useState('');

  const loadRegionalData = async () => {
    setLoading(true);
    try {
      const [hList, logs] = await Promise.all([
        fetchHospitalList(),
        fetchAuditLogs()
      ]);
      setHospitals(hList || []);
      setAuditLogs(logs || []);

      if (!simHospitalCode && hList && hList.length > 0) {
        setSimHospitalCode(hList[0].code);
        setSimBor(hList[0].bor !== undefined ? hList[0].bor : (hList[0].bor_percentage || 50));
      }
    } catch (err) {
      console.error('Failed to load regional data:', err);
    } finally {
      setLoading(false);
    }
  };

  const loadSiranapCatalog = async (page = 1, q = siranapAppliedQ, prov = siranapAppliedProvince) => {
    setSiranapLoading(true);
    setSiranapError(null);
    try {
      const data = await fetchSiranapSimulationCatalog({ page, q, province: prov });
      if (data && Array.isArray(data.items)) {
        setSiranapHospitals(data.items);
        setSiranapPageInfo(data);
        if (Array.isArray(data.available_provinces) && data.available_provinces.length > 0) {
          setSiranapAvailableProvinces(data.available_provinces);
        }
      } else {
        setSiranapHospitals([]);
      }
    } catch (err) {
      console.error('Failed to load SIRANAP simulation catalog:', err);
      setSiranapError(err.message || 'Gagal memuat katalog simulasi kapasitas rumah sakit');
    } finally {
      setSiranapLoading(false);
    }
  };

  useEffect(() => {
    loadRegionalData();
  }, []);

  useEffect(() => {
    loadSiranapCatalog(siranapPage, siranapAppliedQ, siranapAppliedProvince);
  }, [siranapPage, siranapAppliedQ, siranapAppliedProvince]);

  const handleRefreshAll = async () => {
    await Promise.all([
      loadRegionalData(),
      loadSiranapCatalog(siranapPage, siranapAppliedQ, siranapAppliedProvince)
    ]);
  };

  const handleSiranapSearchSubmit = (e) => {
    e.preventDefault();
    setSiranapPage(1);
    setSiranapAppliedQ(siranapSearchQ.trim());
    setSiranapAppliedProvince(siranapProvince);
  };

  const handleSiranapReset = () => {
    setSiranapSearchQ('');
    setSiranapProvince('');
    setSiranapAppliedQ('');
    setSiranapAppliedProvince('');
    setSiranapPage(1);
  };

  const handleHospitalChange = (code) => {
    setSimHospitalCode(code);
    const h = hospitals.find(x => x.code === code);
    if (h) {
      const b = h.bor !== undefined ? h.bor : (h.bor_percentage || 50);
      setSimBor(b);
      const s = h.services?.find(sv => sv.code === simServiceCode);
      if (s) setSimQuota(s.quota_remaining);
    }
  };

  const handleApplySimulation = async (e) => {
    e.preventDefault();
    if (!simHospitalCode) return;

    setUpdating(true);
    setSimSuccessMsg('');
    setSimErrorMsg('');
    try {
      const payload = {
        hospital_code: simHospitalCode,
        bor_percentage: parseFloat(simBor),
        service_code: simServiceCode,
        quota_remaining: parseInt(simQuota, 10)
      };

      await updateCapacity(payload);
      setSimSuccessMsg(`Kapasitas ${simHospitalCode} berhasil diperbarui! BOR sekarang ${simBor}%.`);
      await loadRegionalData();
    } catch (err) {
      setSimErrorMsg('Gagal update kapasitas: ' + (err.message || 'Kesalahan jaringan'));
    } finally {
      setUpdating(false);
    }
  };

  return (
    <div>
      <div className="section-header-row" data-tour="capacity-header">
        <div>
          <h3 style={{ fontSize: '1.25rem', fontWeight: 800, color: '#1E293B', display: 'flex', alignItems: 'center', gap: 8 }}>
            <BarChart3 size={24} color="#0066B3" />
            <span>Pemantauan Kapasitas Faskes &amp; Safeguard Overcapacity</span>
            <InfoButton
              title="Pemantauan Kapasitas & Safeguard PETA-JKN"
              content="Modul ini menampilkan status keterisian tempat tidur (BOR) dan kuota layanan. Faskes dengan BOR ≥85% dikunci secara otomatis dari daftar rekomendasi rujukan untuk mencegah penumpukan pasien."
            />
          </h3>
          <p style={{ fontSize: '0.82rem', color: '#64748B' }}>
            Peran: <strong>Pengelola Kapasitas RS / Tim Monitoring Pelayanan JKN</strong> • Pantau tingkat keterisian tempat tidur (BOR) dan kuota layanan rumah sakit regional.
          </p>
        </div>

        <button className="btn btn-outline" onClick={handleRefreshAll} disabled={loading || siranapLoading} data-tour="capacity-refresh-btn">
          <RefreshCw size={16} className={(loading || siranapLoading) ? 'animate-spin' : ''} />
          <span>Segarkan Data</span>
        </button>
      </div>

      <div className="capacity-grid">
        {/* Left: Capacity Table */}
        <div className="card" style={{ padding: 0, overflow: 'hidden' }} data-tour="capacity-table">
          <div style={{ padding: '16px 20px', borderBottom: '1px solid #E2E8F0', background: '#F8FAFC', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8 }}>
            <div>
              <h4 style={{ fontSize: '0.95rem', fontWeight: 700, color: '#1E293B', margin: 0, display: 'flex', alignItems: 'center', gap: 8 }}>
                <span>Tabel 1: Data Skenario Pilot Regional Kudus (Terhubung Simulasi Rekomendasi PETA-JKN)</span>
                <InfoButton
                  title="Fasilitas Pilot Regional Kudus"
                  content="Faskes percontohan regional Kudus memiliki parameter BOR dinamis yang terhubung langsung ke algoritma DWS portal dokter dan simulasi reservasi antrean."
                />
              </h4>
              <p style={{ margin: '3px 0 0', fontSize: '0.74rem', color: '#64748B' }}>
                Fasilitas pilot terhubung langsung ke formula evaluasi DWS &amp; safeguard BOR rekomendasi rujukan.
              </p>
            </div>
            <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '3px 8px', borderRadius: 4, background: '#EFF6FF', color: '#1D4ED8', border: '1px solid #BFDBFE' }}>
              4 RS Terhubung DWS Aktif
            </span>
          </div>

          <div className="table-scroll-hint">
            <span>⇄</span> Geser tabel secara horizontal untuk melihat detail BOR, Safeguard, dan Kuota
          </div>

          <div className="table-responsive">
            <table className="data-table">
            <thead>
              <tr>
                <th>Rumah Sakit</th>
                <th>Kelas</th>
                <th>Tingkat Keterisian Tempat Tidur (BOR)</th>
                <th>Status Safeguard</th>
                <th>Sisa Kuota Poli</th>
              </tr>
            </thead>
            <tbody>
              {hospitals.map((h) => {
                const bor = h.bor !== undefined ? h.bor : (h.bor_percentage || 0);
                const isLocked = bor >= 85.0;
                const isOptimal = bor < 50.0;
                let barColor = 'yellow';
                if (isLocked) barColor = 'red';
                else if (isOptimal) barColor = 'green';

                return (
                  <tr key={h.code}>
                    <td>
                      <div style={{ fontWeight: 700, color: '#1E293B' }}>{h.name}</div>
                      <div style={{ fontSize: '0.72rem', color: '#64748B' }}>{h.code}</div>
                    </td>
                    <td>
                      <span className="hospital-class-badge">{h.hospital_class}</span>
                    </td>
                    <td style={{ minWidth: 160 }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: 4, fontWeight: 700 }}>
                        <span style={{ color: isLocked ? '#DC2626' : isOptimal ? '#059669' : '#D97706' }}>
                          {bor.toFixed(1)}%
                        </span>
                        <span style={{ color: '#64748B', fontSize: '0.72rem' }}>
                          {h.occupied_beds} / {h.total_beds} TT
                        </span>
                      </div>
                      <div className="progress-bar-bg">
                        <div 
                          className={`progress-bar-fill ${barColor}`} 
                          style={{ width: `${Math.min(bor, 100)}%` }}
                        />
                      </div>
                    </td>
                    <td>
                      {isLocked ? (
                        <span style={{ 
                          display: 'inline-flex', 
                          alignItems: 'center', 
                          gap: 4, 
                          color: '#DC2626', 
                          background: '#FEF2F2', 
                          padding: '3px 8px', 
                          borderRadius: 4, 
                          fontSize: '0.72rem', 
                          fontWeight: 700 
                        }}>
                          <ShieldAlert size={14} /> DIKUNCI (&ge;85%)
                        </span>
                      ) : (
                        <span style={{ 
                          display: 'inline-flex', 
                          alignItems: 'center', 
                          gap: 4, 
                          color: '#059669', 
                          background: '#ECFDF5', 
                          padding: '3px 8px', 
                          borderRadius: 4, 
                          fontSize: '0.72rem', 
                          fontWeight: 700 
                        }}>
                          <ShieldCheck size={14} /> TERBUKA
                        </span>
                      )}
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                        {h.services?.map(s => {
                          const code = s.code || s.service_code || '';
                          return (
                            <span 
                              key={code}
                              style={{
                                fontSize: '0.7rem',
                                padding: '2px 6px',
                                borderRadius: 4,
                                background: s.quota_remaining === 0 ? '#FEF2F2' : '#F1F5F9',
                                color: s.quota_remaining === 0 ? '#DC2626' : '#334155',
                                fontWeight: 600
                              }}
                            >
                              {code.replace('POLI_', '')}: {s.quota_remaining}/{s.quota_total}
                            </span>
                          );
                        })}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

        {/* Right: Simulation Control Box */}
        <div className="card" data-tour="capacity-safeguard">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 6 }}>
            <h4 className="card-title" style={{ margin: 0 }}>
              <Sliders size={20} color="#0066B3" />
              <span>Simulasi Ambang Batas Safeguard</span>
            </h4>
            <InfoButton
              title="Sandbox Uji Beban (BOR Safeguard)"
              content="Ubah slider BOR atau kuota faskes untuk menguji mekanisme safeguard secara interaktif. Bila BOR dinaikkan ≥85%, faskes akan terkunci di portal rekomendasi dokter."
            />
          </div>

          <p style={{ fontSize: '0.8rem', color: '#64748B', marginBottom: 16 }}>
            Uji coba dinamika sistem: Ubah nilai BOR untuk memicu proteksi overcapacity (&ge;85%) atau kuota habis secara simulasi.
          </p>

          {simSuccessMsg && (
            <div style={{ background: '#ECFDF5', color: '#065F46', padding: 10, borderRadius: 8, fontSize: '0.78rem', marginBottom: 14 }}>
              {simSuccessMsg}
            </div>
          )}

          {simErrorMsg && (
            <div style={{ background: '#FEE2E2', color: '#991B1B', border: '1px solid #FCA5A5', padding: 10, borderRadius: 8, fontSize: '0.78rem', marginBottom: 14, display: 'flex', alignItems: 'center', gap: 8 }}>
              <AlertCircle size={16} style={{ flexShrink: 0 }} />
              <span>{simErrorMsg}</span>
            </div>
          )}

          <form onSubmit={handleApplySimulation}>
            <div className="form-group">
              <label className="form-label">Pilih Rumah Sakit Target</label>
              <select
                className="form-select"
                value={simHospitalCode}
                onChange={(e) => handleHospitalChange(e.target.value)}
              >
                {hospitals.map(h => (
                  <option key={h.code} value={h.code}>{h.name}</option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                <label className="form-label" style={{ margin: 0 }}>Simulasi BOR Tempat Tidur</label>
                <span style={{ 
                  fontWeight: 800, 
                  fontSize: '0.9rem', 
                  color: simBor >= 85 ? '#DC2626' : simBor > 70 ? '#D97706' : '#059669' 
                }}>
                  {simBor}% {simBor >= 85 && '(LOCK!)'}
                </span>
              </div>
              <input
                type="range"
                min="10"
                max="98"
                step="1"
                value={simBor}
                onChange={(e) => setSimBor(e.target.value)}
                className="sim-range-input"
                aria-label="Simulasi BOR Tempat Tidur"
              />
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.72rem', color: '#94A3B8', marginTop: 4 }}>
                <span>10% (Kosong)</span>
                <span style={{ color: '#DC2626', fontWeight: 700 }}>85% (Safeguard)</span>
                <span>98% (Kritis)</span>
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Layanan / Poliklinik</label>
              <select
                className="form-select"
                value={simServiceCode}
                onChange={(e) => setSimServiceCode(e.target.value)}
              >
                <option value="POLI_JANTUNG">Poli Jantung & Pembuluh Darah</option>
                <option value="POLI_PENYAKIT_DALAM">Poli Penyakit Dalam</option>
                <option value="POLI_MATA">Poli Mata</option>
                <option value="POLI_BEDAH">Poli Bedah Umum</option>
              </select>
            </div>

            <div className="form-group">
              <label className="form-label">Sisa Kuota Slot Hari Ini</label>
              <input
                type="number"
                min="0"
                max="50"
                className="form-input"
                value={simQuota}
                onChange={(e) => setSimQuota(e.target.value)}
              />
            </div>

            <button 
              type="submit" 
              className="btn btn-primary" 
              style={{ width: '100%', marginTop: 8 }}
              disabled={updating}
            >
              <Activity size={16} />
              <span>{updating ? 'Menyimpan Perubahan...' : 'Terapkan Simulasi Dinamis'}</span>
            </button>
          </form>
        </div>
      </div>

      {/* SIRANAP Bed Inventory Section */}
      <div className="card" style={{ marginTop: 24, padding: 0, overflow: 'hidden' }} data-tour="capacity-siranap">
        <div style={{ padding: '16px 20px', borderBottom: '1px solid #E2E8F0', background: '#F0F9FF', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
          <div>
            <h4 style={{ fontSize: '0.98rem', fontWeight: 800, color: '#0369A1', display: 'flex', alignItems: 'center', gap: 8, margin: '0 0 4px', flexWrap: 'wrap' }}>
              <BedDouble size={20} color="#0284C7" />
              <span>Tabel 2: Katalog Simulasi Kapasitas Nasional (Data Sintetis Referensi Direktori)</span>
              <InfoButton
                title="Katalog Simulasi Kapasitas Nasional"
                content="Data kapasitas pada katalog nasional adalah angka sintetis berdasar estimasi kapasitas kelas RS untuk demonstrasi arsitektur sistem. PETA-JKN tidak mengklaim integrasi live API SIRANAP/SIMRS kementerian."
              />
              <span style={{
                fontSize: '0.7rem',
                fontWeight: 700,
                padding: '2px 8px',
                borderRadius: 4,
                background: '#FFF7ED',
                color: '#9A3412',
                border: '1px solid #FED7AA'
              }}>
                DATA SIMULASI — BUKAN DATA SIRANAP RESMI
              </span>
            </h4>
            <p style={{ fontSize: '0.76rem', color: '#0C4A6E', margin: 0, lineHeight: 1.4 }}>
              Angka sintetis dihitung secara deterministik untuk seluruh rumah sakit pada katalog nasional PETA-JKN. 
              Untuk rumah sakit pilot regional Kudus (seperti RSU 'Aisyiyah Kudus), angka kapasitas tersinkronisasi 100% dengan data Skenario Pilot (Tabel 1) dan kartu rekomendasi rujukan.
              <strong> Konfirmasi ketersediaan tempat tidur langsung ke rumah sakit tujuan.</strong>
            </p>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.72rem', flexWrap: 'wrap' }}>
            <span style={{
              padding: '3px 8px',
              borderRadius: 4,
              background: '#FFFFFF',
              border: '1px solid #CBD5E1',
              color: '#475569',
              fontWeight: 600
            }}>
              Mode data: <strong style={{ color: '#9A3412' }}>SIMULASI</strong>
            </span>
            <span style={{
              padding: '3px 8px',
              borderRadius: 4,
              background: '#FFFFFF',
              border: '1px solid #CBD5E1',
              color: '#475569',
              fontWeight: 600
            }}>
              Rumah sakit katalog: {siranapPageInfo.total || 0}
            </span>
          </div>
        </div>

        {/* Filter and Search Bar */}
        <div style={{ padding: '12px 20px', background: '#F8FAFC', borderBottom: '1px solid #E2E8F0' }}>
          <form onSubmit={handleSiranapSearchSubmit} style={{ display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'center' }}>
            <div style={{ position: 'relative', flex: '1 1 240px', minWidth: 200 }}>
              <Search size={16} color="#64748B" style={{ position: 'absolute', left: 10, top: '50%', transform: 'translateY(-50%)', pointerEvents: 'none' }} />
              <input
                type="text"
                placeholder="Cari nama rumah sakit atau kode..."
                className="form-input"
                style={{ paddingLeft: 34, fontSize: '0.82rem', height: 36 }}
                value={siranapSearchQ}
                onChange={(e) => setSiranapSearchQ(e.target.value)}
              />
            </div>

            <div style={{ flex: '0 1 200px', minWidth: 160 }}>
              <select
                className="form-select"
                style={{ fontSize: '0.82rem', height: 36 }}
                value={siranapProvince}
                onChange={(e) => setSiranapProvince(e.target.value)}
              >
                <option value="">Semua Provinsi</option>
                {siranapAvailableProvinces.map(p => (
                  <option key={p} value={p}>{p}</option>
                ))}
              </select>
            </div>

            <button type="submit" className="btn btn-primary" style={{ height: 36, padding: '0 14px', fontSize: '0.82rem' }} disabled={siranapLoading}>
              {siranapLoading ? <Loader2 size={15} className="spin" /> : <Search size={15} />}
              <span>Cari</span>
            </button>

            {(siranapAppliedQ || siranapAppliedProvince || siranapSearchQ || siranapProvince) && (
              <button type="button" className="btn btn-secondary" style={{ height: 36, padding: '0 12px', fontSize: '0.82rem' }} onClick={handleSiranapReset} disabled={siranapLoading}>
                <X size={15} />
                <span>Reset</span>
              </button>
            )}

            {siranapLoading && (
              <span style={{ fontSize: '0.75rem', color: '#0284C7', display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                <Loader2 size={14} className="spin" />
                <span>Memuat data simulasi...</span>
              </span>
            )}
          </form>
        </div>

        {/* Error Banner with Retry */}
        {siranapError && (
          <div style={{ padding: '12px 20px', background: '#FEF2F2', borderBottom: '1px solid #FECACA', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: '#991B1B', fontSize: '0.82rem' }}>
              <AlertCircle size={18} color="#DC2626" />
              <span>{siranapError}</span>
            </div>
            <button
              type="button"
              className="btn btn-secondary"
              style={{ padding: '4px 10px', fontSize: '0.75rem', height: 30 }}
              onClick={() => loadSiranapCatalog(siranapPage, siranapAppliedQ, siranapAppliedProvince)}
            >
              <RefreshCw size={14} />
              <span>Coba Lagi</span>
            </button>
          </div>
        )}

        {/* Table of Hospitals and Bed Classes */}
        <div className="table-scroll-hint">
          <span>⇄</span> Geser tabel secara horizontal untuk melihat rincian tempat tidur per kelas
        </div>

        <div className="table-responsive">
          <table className="data-table">
            <thead>
              <tr>
                <th>Rumah Sakit &amp; Wilayah</th>
                <th>BOR simulasi</th>
                <th>Tempat tidur kosong (simulasi)</th>
                <th>Rincian Simulasi per Kelas</th>
                <th>Status Data</th>
              </tr>
            </thead>
            <tbody>
              {siranapLoading && siranapHospitals.length === 0 ? (
                <tr>
                  <td colSpan={5} style={{ textAlign: 'center', color: '#64748B', padding: 28 }}>
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8 }}>
                      <Loader2 size={18} className="spin" color="#0284C7" />
                      <span>Memuat katalog simulasi tempat tidur...</span>
                    </div>
                  </td>
                </tr>
              ) : siranapHospitals.length === 0 ? (
                <tr>
                  <td colSpan={5} style={{ textAlign: 'center', color: '#94A3B8', padding: 28 }}>
                    Tidak ada rumah sakit yang cocok dengan pencarian atau filter wilayah.
                  </td>
                </tr>
              ) : (
                siranapHospitals.map(sh => (
                  <tr key={sh.facility_id || sh.hospital_code}>
                    <td style={{ minWidth: 220 }}>
                      <div style={{ fontWeight: 700, color: '#1E293B', fontSize: '0.88rem' }}>{sh.hospital_name}</div>
                      <div style={{ fontSize: '0.72rem', color: '#64748B', marginTop: 2 }}>
                        <span>Kode: {sh.hospital_code}</span>
                        {sh.hospital_class && <span> · Kelas {sh.hospital_class}</span>}
                        {sh.regency_city && <span> · {sh.regency_city}</span>}
                        {sh.province && <span>, {sh.province}</span>}
                      </div>
                    </td>
                    <td style={{ minWidth: 140 }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 2 }}>
                        <span style={{
                          fontWeight: 800,
                          fontSize: '0.88rem',
                          color: sh.bor >= 85 ? '#DC2626' : sh.bor > 70 ? '#D97706' : '#059669'
                        }}>
                          BOR simulasi {Number(sh.bor || 0).toFixed(1)}%
                        </span>
                      </div>
                      <div style={{ fontSize: '0.68rem', color: '#64748B' }}>
                        Simulasi sintetis PETA-JKN
                      </div>
                    </td>
                    <td style={{ minWidth: 160 }}>
                      <div style={{ fontSize: '0.78rem', color: '#1E293B', fontWeight: 600 }}>
                        <span style={{ color: '#059669', fontWeight: 700 }}>{sh.available_beds} Kosong</span> / {sh.total_beds} Total TT
                      </div>
                      <div style={{ fontSize: '0.7rem', color: '#64748B', marginTop: 2 }}>
                        Terisi: {sh.occupied_beds} TT
                      </div>
                    </td>
                    <td>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                        {sh.beds && sh.beds.map((cls, cIdx) => (
                          <div
                            key={cIdx}
                            style={{
                              fontSize: '0.7rem',
                              padding: '3px 8px',
                              borderRadius: 4,
                              background: cls.available_beds > 0 ? '#F0FDF4' : '#FEF2F2',
                              border: `1px solid ${cls.available_beds > 0 ? '#BBF7D0' : '#FECACA'}`,
                              display: 'inline-flex',
                              alignItems: 'center',
                              gap: 4
                            }}
                          >
                            <span style={{ fontWeight: 600, color: '#1E293B' }}>{cls.category_name}:</span>
                            <strong style={{ color: cls.available_beds > 0 ? '#166534' : '#991B1B' }}>
                              {cls.available_beds}
                            </strong>
                            <span style={{ color: '#64748B', fontSize: '0.65rem' }}>/{cls.total_beds}</span>
                          </div>
                        ))}
                      </div>
                    </td>
                    <td style={{ textAlign: 'center', whiteSpace: 'nowrap' }}>
                      <span style={{
                        fontSize: '0.7rem',
                        color: '#9A3412',
                        fontWeight: 700,
                        background: '#FFF7ED',
                        padding: '2px 8px',
                        borderRadius: 4,
                        border: '1px solid #FED7AA'
                      }}>
                        DATA SIMULASI
                      </span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '10px 16px', borderTop: '1px solid #E2E8F0', flexWrap: 'wrap', gap: 10 }}>
          <span style={{ fontSize: '0.75rem', color: '#64748B' }}>
            Halaman {siranapPage} dari {siranapPageInfo.total_pages || 1} · Menampilkan {siranapHospitals.length} dari {siranapPageInfo.total || 0} RS di katalog
          </span>
          <div style={{ display: 'flex', gap: 8 }}>
            <button className="btn btn-secondary" disabled={siranapPage <= 1 || siranapLoading} onClick={() => setSiranapPage(p => p - 1)}>Sebelumnya</button>
            <button className="btn btn-secondary" disabled={siranapPage >= (siranapPageInfo.total_pages || 1) || siranapLoading} onClick={() => setSiranapPage(p => p + 1)}>Berikutnya</button>
          </div>
        </div>

        <div style={{ padding: '10px 16px', background: '#F8FAFC', borderTop: '1px solid #E2E8F0', fontSize: '0.72rem', color: '#64748B', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8 }}>
          <span>
            ℹ️ <strong>Transparansi data:</strong> Seluruh angka tempat tidur dan BOR pada tabel ini adalah data sintetis buatan PETA-JKN untuk demonstrasi, bukan data dari SIRANAP Kemenkes dan bukan status aktual rumah sakit.
          </span>
          <span style={{ fontWeight: 700, color: '#9A3412' }}>Jangan gunakan untuk keputusan klinis, rujukan, atau reservasi kamar.</span>
        </div>
      </div>

      {/* Audit Logs Table */}
      <div className="card" style={{ marginTop: 24, padding: 0, overflow: 'hidden' }} data-tour="capacity-audit-trail">
        <div style={{ padding: '16px 20px', borderBottom: '1px solid #E2E8F0', background: '#F8FAFC', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h4 style={{ fontSize: '0.95rem', fontWeight: 700, color: '#1E293B', display: 'flex', alignItems: 'center', gap: 6 }}>
            <History size={18} color="#0066B3" />
            <span>Audit Trail & Log Aktivitas Penahanan Kuota Simulasi (Konsistensi Transaksi)</span>
          </h4>
          <span style={{ fontSize: '0.75rem', color: '#64748B' }}>
            Data Transaksi Terbaru (Log Aktivitas Transaksi Simulasi)
          </span>
        </div>

        <div className="table-scroll-hint">
          <span>⇄</span> Geser tabel secara horizontal untuk melihat audit log lengkap
        </div>

        <div className="table-responsive">
          <table className="data-table">
          <thead>
            <tr>
              <th>Waktu (UTC)</th>
              <th>Tindakan (Action)</th>
              <th>Entitas / Faskes</th>
              <th>Peran Aktor</th>
              <th>Detail Transaksi</th>
            </tr>
          </thead>
          <tbody>
            {auditLogs.length === 0 ? (
              <tr>
                <td colSpan={5} style={{ textAlign: 'center', color: '#94A3B8', padding: 24 }}>
                  Belum ada log aktivitas tercatat.
                </td>
              </tr>
            ) : (
              auditLogs.map((log, idx) => (
                <tr key={log._id || idx}>
                  <td style={{ fontFamily: 'monospace', fontSize: '0.75rem', color: '#64748B' }}>
                    {log.created_at ? new Date(log.created_at).toLocaleString('id-ID') : '-'}
                  </td>
                  <td>
                    <span style={{
                      display: 'inline-block',
                      padding: '2px 8px',
                      borderRadius: 4,
                      fontSize: '0.72rem',
                      fontWeight: 700,
                      background: log.action.includes('CHECK') ? '#ECFDF5' : log.action.includes('RESERV') ? '#EFF6FF' : '#F1F5F9',
                      color: log.action.includes('CHECK') ? '#059669' : log.action.includes('RESERV') ? '#2563EB' : '#334155'
                    }}>
                      {log.action}
                    </span>
                  </td>
                  <td style={{ fontWeight: 600, color: '#1E293B', fontSize: '0.8rem' }}>
                    {log.hospital_code || '-'} {log.referral_code ? `(${log.referral_code})` : ''}
                  </td>
                  <td style={{ fontSize: '0.8rem', color: '#64748B' }}>
                    {log.actor_role || log.officer_id || 'SYSTEM'}
                  </td>
                  <td style={{ fontSize: '0.78rem', color: '#475569' }}>
                    {log.service_code ? `Layanan: ${log.service_code}` : ''} {log.ticket_code ? `Tiket: ${log.ticket_code}` : ''}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
    </div>
  );
}
