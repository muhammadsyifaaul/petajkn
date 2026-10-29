import React, { useState, useEffect, useCallback } from 'react';
import { 
  Building2, Search, Filter, ShieldCheck, MapPin, 
  Phone, Mail, Bed, AlertTriangle, CheckCircle2, 
  ChevronLeft, ChevronRight, X, ExternalLink, 
  RefreshCw, Info, Layers, Eye, Activity
} from 'lucide-react';
import { 
  fetchDirectoryFacilities, 
  fetchFacilityDetail, 
  fetchRegions,
  fetchDirectoryStatistics 
} from '../api';
import GoogleMapComponent from './GoogleMapComponent';
import InfoButton from './InfoButton';

export default function NationalDirectory() {
  const [facilities, setFacilities] = useState([]);
  const [totalFacilities, setTotalFacilities] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const limit = 10;

  // Filter States
  const [searchQuery, setSearchQuery] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [selectedProvince, setSelectedProvince] = useState('');
  const [selectedClass, setSelectedClass] = useState('');
  const [bpjsOnly, setBpjsOnly] = useState(false);
  const [hasCoords, setHasCoords] = useState(false);

  // Aux Data
  const [provinces, setProvinces] = useState([]);
  const [regionHierarchy, setRegionHierarchy] = useState(null);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Detail Modal
  const [selectedFacility, setSelectedFacility] = useState(null);
  const [detailModalOpen, setDetailModalOpen] = useState(false);
  const [facilityDetail, setFacilityDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  // Debounce search query
  useEffect(() => {
    const handler = setTimeout(() => {
      setDebouncedSearch(searchQuery);
      setPage(1);
    }, 350);
    return () => clearTimeout(handler);
  }, [searchQuery]);

  // Load provinces and statistics on mount
  useEffect(() => {
    async function loadAux() {
      try {
        const [regionsData, statsData] = await Promise.all([
          fetchRegions().catch(() => null),
          fetchDirectoryStatistics().catch(() => null)
        ]);
        if (regionsData?.provinces) {
          setRegionHierarchy(regionsData);
          setProvinces(regionsData.provinces.map((province) => ({
            province: province.name,
            facility_count: province.regencies.reduce((sum, regency) => sum + (regency.facility_count || 0), 0),
            coverage_status: province.coverage_status
          })));
        }
        setStats(statsData);
      } catch (err) {
        console.warn("Gagal memuat data pendukung direktori:", err);
      }
    }
    loadAux();
  }, []);

  // Fetch facilities list
  const loadFacilities = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchDirectoryFacilities({
        q: debouncedSearch || undefined,
        province: selectedProvince || undefined,
        hospitalClass: selectedClass || undefined,
        bpjsOnly: bpjsOnly || undefined,
        hasCoords: hasCoords || undefined,
        page,
        limit
      });
      setFacilities(res.items || []);
      setTotalFacilities(res.total || 0);
      setTotalPages(res.total_pages || 1);
    } catch (err) {
      setError(err.message || 'Gagal memuat daftar fasilitas kesehatan');
    } finally {
      setLoading(false);
    }
  }, [debouncedSearch, selectedProvince, selectedClass, bpjsOnly, hasCoords, page]);

  useEffect(() => {
    loadFacilities();
  }, [loadFacilities]);

  // Handle facility selection for map synchronization
  const handleSelectFacility = (fac) => {
    setSelectedFacility(fac);
  };

  // Open detail modal and fetch complete data
  const handleOpenDetail = async (fac) => {
    setSelectedFacility(fac);
    setDetailModalOpen(true);
    setDetailLoading(true);
    setFacilityDetail(null);
    try {
      const data = await fetchFacilityDetail(fac.facility_id || fac.code);
      setFacilityDetail(data);
    } catch (err) {
      console.warn("Gagal mengambil detail faskes:", err);
      setFacilityDetail(fac); // Fallback to basic record
    } finally {
      setDetailLoading(false);
    }
  };

  const handleResetFilters = () => {
    setSearchQuery('');
    setDebouncedSearch('');
    setSelectedProvince('');
    setSelectedClass('');
    setBpjsOnly(false);
    setHasCoords(false);
    setPage(1);
  };

  const renderCoverageStatusBadge = (status, fac = null) => {
    switch (status) {
      case 'DEMO_SIMULATION': {
        const isKudus = fac?.regency_city?.toLowerCase().includes('kudus') || fac?.code?.startsWith('RS-KDS');
        const regencyLabel = fac?.regency_city || 'Regional';
        return (
          <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '2px 8px', borderRadius: 4, background: '#F1F5F9', color: '#475569', border: '1px solid #CBD5E1' }}>
            {isKudus ? 'Skenario Pilot: Kudus' : `Skenario Simulasi: ${regencyLabel}`}
          </span>
        );
      }
      case 'RESERVATION_ENABLED':
        return <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '2px 8px', borderRadius: 4, background: '#F1F5F9', color: '#475569', border: '1px solid #CBD5E1' }}>Simulasi Reservasi</span>;
      case 'CAPACITY_CONNECTED':
        return <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '2px 8px', borderRadius: 4, background: '#EFF6FF', color: '#1E40AF', border: '1px solid #BFDBFE' }}>Kapasitas Simulasi PETA-JKN</span>;
      case 'SERVICE_VERIFIED':
        return <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '2px 8px', borderRadius: 4, background: '#EEF2FF', color: '#4338CA', border: '1px solid #C7D2FE' }}>Layanan Tercatat di Katalog</span>;
      case 'LOCATION_VERIFIED':
        return <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '2px 8px', borderRadius: 4, background: '#F0FDFA', color: '#0F766E', border: '1px solid #99F6E4' }}>Koordinat Terdata</span>;
      case 'CATALOG_ONLY':
        return <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '2px 8px', borderRadius: 4, background: '#F1F5F9', color: '#475569', border: '1px solid #CBD5E1' }}>📋 Katalog Saja</span>;
      case 'NO_FACILITY_DATA':
      default:
        return null;
    }
  };

  return (
    <div className="directory-container" style={{ width: '100%', maxWidth: 1400, margin: '0 auto', padding: '16px' }}>
      
      {/* 1. Header & Statistics Banner */}
      <div style={{
        background: 'linear-gradient(135deg, #0066B3 0%, #003666 100%)',
        borderRadius: 12,
        padding: '24px',
        color: 'white',
        marginBottom: 20,
        boxShadow: '0 4px 12px rgba(0, 102, 179, 0.15)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 8, flexWrap: 'wrap' }}>
          <div style={{ background: 'rgba(255, 255, 255, 0.2)', padding: 8, borderRadius: 8 }}>
            <Building2 size={24} color="#FFFFFF" />
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <h2 style={{ fontSize: '1.4rem', fontWeight: 800, margin: 0, letterSpacing: '-0.02em' }}>
                Direktori Fasilitas Kesehatan Nasional
              </h2>
              <InfoButton
                title="Direktori Fasilitas Kesehatan Nasional"
                content="Katalog faskes rujukan seluruh Indonesia berisi profil, alamat, koordinat, dan kepemilikan BPJS. Faskes berjarak >250 km dari titik asal berfungsi sebagai pembanding direktori katalog dan tidak dihitung dengan formula rujukan DWS aktif."
              />
            </div>
            <p style={{ fontSize: '0.86rem', color: '#E0F2FE', margin: '4px 0 0 0' }}>
              Pencarian faskes rujukan lintas provinsi, validasi keabsahan koordinat, dan transparansi status kapasitas operasional.
            </p>
            {regionHierarchy && (
              <p style={{ fontSize: '0.72rem', color: '#DBEAFE', margin: '6px 0 0 0' }}>
                Master administratif: {regionHierarchy.total_provinces} provinsi dan {regionHierarchy.total_regencies} kabupaten/kota. Entri fasilitas hanya tersedia untuk wilayah yang memiliki catatan katalog.
              </p>
            )}
            {regionHierarchy?.source_status === 'LOCAL_FALLBACK' && (
              <p style={{ fontSize: '0.72rem', color: '#FEF3C7', margin: '6px 0 0 0' }}>
                Sumber master nasional belum tersedia; daftar wilayah yang tampil terbatas pada data lokal.
              </p>
            )}
          </div>
        </div>

        {/* Quick Stats Grid */}
        {stats && (
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))',
            gap: 12,
            marginTop: 20,
            paddingTop: 16,
            borderTop: '1px solid rgba(255, 255, 255, 0.15)'
          }}>
            <div style={{ background: 'rgba(255, 255, 255, 0.1)', padding: '10px 14px', borderRadius: 8 }}>
              <div style={{ fontSize: '0.72rem', color: '#BAE6FD', fontWeight: 600 }}>TOTAL TERDATA</div>
              <div style={{ fontSize: '1.3rem', fontWeight: 800 }}>{stats.total_facilities} Faskes</div>
            </div>
            <div style={{ background: 'rgba(255, 255, 255, 0.1)', padding: '10px 14px', borderRadius: 8 }}>
              <div style={{ fontSize: '0.72rem', color: '#A7F3D0', fontWeight: 600 }}>MITRA BPJS KESEHATAN</div>
              <div style={{ fontSize: '1.3rem', fontWeight: 800 }}>{stats.bpjs_verified} Faskes</div>
            </div>
            <div style={{ background: 'rgba(255, 255, 255, 0.1)', padding: '10px 14px', borderRadius: 8 }}>
              <div style={{ fontSize: '0.72rem', color: '#DDD6FE', fontWeight: 600 }}>KOORDINAT TERVERIFIKASI</div>
              <div style={{ fontSize: '1.3rem', fontWeight: 800 }}>{stats.coordinates?.verified || 0} Pin Peta</div>
            </div>
            <div style={{ background: 'rgba(255, 255, 255, 0.1)', padding: '10px 14px', borderRadius: 8 }}>
              <div style={{ fontSize: '0.72rem', color: '#FEF08A', fontWeight: 600 }}>PROVINSI DENGAN DATA KATALOG</div>
              <div style={{ fontSize: '1.3rem', fontWeight: 800 }}>{stats.total_provinces} Provinsi</div>
            </div>
          </div>
        )}
      </div>

      {/* 2. Filter & Search Controls */}
      <div style={{
        background: 'white',
        borderRadius: 12,
        padding: '16px 20px',
        marginBottom: 20,
        boxShadow: '0 1px 3px rgba(0, 0, 0, 0.05)',
        border: '1px solid #E2E8F0'
      }}>
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
          gap: 12,
          alignItems: 'end'
        }}>
          {/* Search Box */}
          <div style={{ gridColumn: 'span 2' }}>
            <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 700, color: '#334155', marginBottom: 6 }}>
              Pencarian Faskes (Nama, Kode, Kota, Alamat)
            </label>
            <div style={{ position: 'relative' }}>
              <Search size={16} color="#94A3B8" style={{ position: 'absolute', left: 12, top: 11 }} />
              <input
                type="text"
                placeholder="Cari RSUD, dr. Sardjito, 3319011, Jakarta..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                style={{
                  width: '100%',
                  padding: '9px 12px 9px 36px',
                  borderRadius: 8,
                  border: '1px solid #CBD5E1',
                  fontSize: '0.85rem',
                  outline: 'none'
                }}
              />
              {searchQuery && (
                <button
                  onClick={() => setSearchQuery('')}
                  style={{
                    position: 'absolute',
                    right: 10,
                    top: 10,
                    background: 'none',
                    border: 'none',
                    cursor: 'pointer'
                  }}
                >
                  <X size={15} color="#94A3B8" />
                </button>
              )}
            </div>
          </div>

          {/* Province Filter */}
          <div>
            <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 700, color: '#334155', marginBottom: 6 }}>
              Provinsi
            </label>
            <select
              value={selectedProvince}
              onChange={(e) => { setSelectedProvince(e.target.value); setPage(1); }}
              style={{
                width: '100%',
                padding: '9px 12px',
                borderRadius: 8,
                border: '1px solid #CBD5E1',
                fontSize: '0.85rem',
                outline: 'none',
                background: 'white'
              }}
            >
              <option value="">Semua Provinsi</option>
              {provinces.map((p) => (
                <option key={p.province} value={p.province}>
                  {p.province} ({p.facility_count} catatan)
                </option>
              ))}
            </select>
          </div>

          {/* Hospital Class Filter */}
          <div>
            <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 700, color: '#334155', marginBottom: 6 }}>
              Kelas Rumah Sakit
            </label>
            <select
              value={selectedClass}
              onChange={(e) => { setSelectedClass(e.target.value); setPage(1); }}
              style={{
                width: '100%',
                padding: '9px 12px',
                borderRadius: 8,
                border: '1px solid #CBD5E1',
                fontSize: '0.85rem',
                outline: 'none',
                background: 'white'
              }}
            >
              <option value="">Semua Kelas (A, B, C, D)</option>
              <option value="A">Kelas A (Rujukan Nasional / Tertier)</option>
              <option value="B">Kelas B (Rujukan Regional)</option>
              <option value="C">Kelas C (Rujukan Kabupaten)</option>
              <option value="D">Kelas D (Pratama / Transisi)</option>
            </select>
          </div>
        </div>

        {/* Toggles & Reset Row */}
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: 12,
          marginTop: 14,
          paddingTop: 12,
          borderTop: '1px solid #F1F5F9'
        }}>
          <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap', alignItems: 'center' }}>
            <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: '0.82rem', cursor: 'pointer', fontWeight: 600, color: '#1E293B' }}>
              <input
                type="checkbox"
                checked={bpjsOnly}
                onChange={(e) => { setBpjsOnly(e.target.checked); setPage(1); }}
                style={{ width: 16, height: 16, accentColor: '#0066B3' }}
              />
              <span>Hanya Mitra BPJS Kesehatan</span>
            </label>

            <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: '0.82rem', cursor: 'pointer', fontWeight: 600, color: '#1E293B' }}>
              <input
                type="checkbox"
                checked={hasCoords}
                onChange={(e) => { setHasCoords(e.target.checked); setPage(1); }}
                style={{ width: 16, height: 16, accentColor: '#0066B3' }}
              />
              <span>Hanya yang Berkoordinat Peta</span>
            </label>
          </div>

          <button
            onClick={handleResetFilters}
            style={{
              padding: '6px 14px',
              borderRadius: 6,
              background: '#F1F5F9',
              border: '1px solid #CBD5E1',
              color: '#475569',
              fontSize: '0.78rem',
              fontWeight: 600,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: 6
            }}
          >
            <RefreshCw size={13} />
            Reset Filter
          </button>
        </div>
      </div>

      {/* 3. Main Split View: Map (Left/Top) & Facilities List (Right/Bottom) */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'minmax(320px, 1fr) minmax(360px, 1.25fr)',
        gap: 20,
        alignItems: 'start'
      }} className="directory-split-grid">
        
        {/* Left Column: Interactive Map */}
        <div style={{ position: 'sticky', top: 90 }}>
          <div style={{
            background: 'white',
            borderRadius: 12,
            border: '1px solid #E2E8F0',
            overflow: 'hidden',
            boxShadow: '0 1px 3px rgba(0, 0, 0, 0.05)'
          }}>
            <div style={{
              padding: '12px 16px',
              borderBottom: '1px solid #E2E8F0',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              background: '#F8FAFC'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <MapPin size={18} color="#0066B3" />
                <strong style={{ fontSize: '0.88rem', color: '#0F172A' }}>
                  Peta Sebaran Faskes Terpilih
                </strong>
              </div>
              <span style={{ fontSize: '0.75rem', color: '#64748B', fontWeight: 600 }}>
                {facilities.filter(f => f.location?.coordinates).length} Pin Aktif
              </span>
            </div>

            <div style={{ height: 440, width: '100%', position: 'relative' }}>
              <GoogleMapComponent
                mode="directory"
                facilities={facilities}
                selectedFacilityId={selectedFacility?.facility_id}
                onSelectFacility={handleSelectFacility}
              />
            </div>
          </div>
        </div>

        {/* Right Column: Facilities List & Server-Side Pagination */}
        <div>
          <div style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            marginBottom: 12
          }}>
            <div style={{ fontSize: '0.85rem', fontWeight: 700, color: '#334155' }}>
              Menampilkan {facilities.length} dari {totalFacilities} Faskes
            </div>
            <div style={{ fontSize: '0.75rem', color: '#64748B' }}>
              Halaman {page} dari {totalPages}
            </div>
          </div>

          {loading && (
            <div style={{
              background: 'white',
              borderRadius: 12,
              padding: 40,
              textAlign: 'center',
              border: '1px solid #E2E8F0',
              color: '#64748B'
            }}>
              <Activity size={28} color="#0066B3" className="animate-spin" style={{ margin: '0 auto 12px' }} />
              <div>Memuat data fasilitas kesehatan nasional...</div>
            </div>
          )}

          {error && !loading && (
            <div style={{
              background: '#FEF2F2',
              borderRadius: 12,
              padding: 24,
              border: '1px solid #FECACA',
              color: '#DC2626',
              textAlign: 'center'
            }}>
              <AlertTriangle size={24} style={{ margin: '0 auto 8px' }} />
              <div style={{ fontWeight: 700 }}>Terjadi Kesalahan</div>
              <div style={{ fontSize: '0.82rem', marginTop: 4 }}>{error}</div>
            </div>
          )}

          {!loading && !error && facilities.length === 0 && (
            <div style={{
              background: 'white',
              borderRadius: 12,
              padding: 48,
              textAlign: 'center',
              border: '1px solid #E2E8F0'
            }}>
              <Building2 size={36} color="#94A3B8" style={{ margin: '0 auto 12px' }} />
              <h4 style={{ fontWeight: 700, color: '#334155', marginBottom: 4 }}>
                Tidak Ada Fasilitas yang Sesuai
              </h4>
              <p style={{ fontSize: '0.82rem', color: '#64748B', maxWidth: 360, margin: '0 auto 16px' }}>
                Coba sesuaikan kata kunci pencarian atau ubah filter provinsi / kelas fasilitas kesehatan.
              </p>
              <button
                onClick={handleResetFilters}
                style={{
                  padding: '8px 16px',
                  background: '#0066B3',
                  color: 'white',
                  border: 'none',
                  borderRadius: 6,
                  fontSize: '0.8rem',
                  fontWeight: 600,
                  cursor: 'pointer'
                }}
              >
                Reset Semua Filter
              </button>
            </div>
          )}

          {/* Facility Cards */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {!loading && facilities.map((fac) => {
              const cap = fac.capacity_summary || {};
              const isSelected = selectedFacility?.facility_id === fac.facility_id;
              const isBPJS = fac.bpjs_contract_status === 'VERIFIED';
              const hasCoord = fac.coordinate_status === 'VERIFIED';
              const isSim = cap.data_mode === 'SIMULATION';
              const isLocked = cap.is_safeguard_locked;

              return (
                <div
                  key={fac.facility_id}
                  onClick={() => handleSelectFacility(fac)}
                  style={{
                    background: 'white',
                    borderRadius: 12,
                    padding: '16px',
                    border: `1.5px solid ${isSelected ? '#0066B3' : '#E2E8F0'}`,
                    boxShadow: isSelected ? '0 4px 12px rgba(0, 102, 179, 0.12)' : '0 1px 3px rgba(0, 0, 0, 0.04)',
                    cursor: 'pointer',
                    transition: 'all 0.15s ease'
                  }}
                >
                  {/* Top Badges */}
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8, flexWrap: 'wrap', marginBottom: 8 }}>
                    <div style={{ display: 'flex', gap: 6, alignItems: 'center', flexWrap: 'wrap' }}>
                      <span style={{
                        fontSize: '0.72rem',
                        fontWeight: 800,
                        background: '#0066B3',
                        color: 'white',
                        padding: '2px 8px',
                        borderRadius: 4
                      }}>
                        {fac.hospital_class ? `KELAS ${fac.hospital_class.replace(/Kelas\s*/i, '')}` : 'KELAS C'}
                      </span>

                      {renderCoverageStatusBadge(fac.coverage_status, fac)}

                      <span style={{
                        fontSize: '0.72rem',
                        fontWeight: 700,
                        background: isBPJS ? '#ECFDF5' : '#F1F5F9',
                        color: isBPJS ? '#047857' : '#475569',
                        padding: '2px 8px',
                        borderRadius: 4,
                        border: `1px solid ${isBPJS ? '#A7F3D0' : '#CBD5E1'}`,
                        display: 'flex',
                        alignItems: 'center',
                        gap: 4
                      }}>
                        {isBPJS ? <CheckCircle2 size={12} color="#059669" /> : null}
                        {isBPJS ? 'MITRA BPJS AKTIF' : 'NON-BPJS'}
                      </span>

                      <span style={{
                        fontSize: '0.72rem',
                        fontWeight: 600,
                        background: hasCoord ? '#F0FDF4' : '#FFFBEB',
                        color: hasCoord ? '#166534' : '#B45309',
                        padding: '2px 8px',
                        borderRadius: 4,
                        display: 'flex',
                        alignItems: 'center',
                        gap: 4
                      }}>
                        <MapPin size={11} />
                        {hasCoord ? 'Koordinat Valid' : 'Tanpa Pin Peta'}
                      </span>
                    </div>

                    <span style={{
                      fontSize: '0.7rem',
                      fontFamily: 'monospace',
                      color: '#64748B',
                      background: '#F8FAFC',
                      padding: '2px 6px',
                      borderRadius: 4,
                      border: '1px solid #E2E8F0'
                    }}>
                      Kode: {fac.code}
                    </span>
                  </div>

                  {/* Facility Name & Administrative Region */}
                  <h4 style={{ fontSize: '1rem', fontWeight: 800, color: '#0F172A', marginBottom: 4 }}>
                    {fac.name}
                  </h4>
                  <div style={{ fontSize: '0.8rem', color: '#475569', marginBottom: 10, lineHeight: 1.4 }}>
                    {fac.address ? `${fac.address}, ` : ''}{fac.regency_city}, {fac.province}
                  </div>

                  {/* Capacity Status Box */}
                  <div style={{
                    background: isLocked ? '#FEF2F2' : isSim ? '#F0F9FF' : '#F8FAFC',
                    borderRadius: 8,
                    padding: '8px 12px',
                    border: `1px solid ${isLocked ? '#FECACA' : isSim ? '#BAE6FD' : '#E2E8F0'}`,
                    marginBottom: 12
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 6, marginBottom: 4 }}>
                      <span style={{
                        fontSize: '0.72rem',
                        fontWeight: 700,
                        color: isSim ? '#0284C7' : cap.data_mode === 'LIVE' ? '#059669' : '#64748B',
                        display: 'flex',
                        alignItems: 'center',
                        gap: 4
                      }}>
                        <Activity size={12} />
                        {isSim ? 'STATUS: DATA SIMULASI LOKAL' : cap.data_mode === 'LIVE' ? 'STATUS: DATA TERHUBUNG RESMI' : 'STATUS: DATA KAPASITAS BELUM TERHUBUNG'}
                      </span>

                      {isLocked && (
                        <span style={{ fontSize: '0.7rem', fontWeight: 800, color: '#DC2626' }}>
                          ⚠️ SAFEGUARD OVERCAPACITY LOCKED
                        </span>
                      )}
                    </div>

                    {cap.bor !== null && cap.bor !== undefined ? (
                      <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap', fontSize: '0.78rem', color: '#334155' }}>
                        <div>
                          BOR: <b>{cap.bor}%</b>
                        </div>
                        <div>
                          Tempat Tidur: <b>{cap.occupied_beds ?? '-'} / {cap.total_beds ?? '-'}</b> (Sisa: {cap.available_beds ?? '-'})
                        </div>
                        {cap.services_count ? (
                          <div>
                            Poliklinik: <b>{cap.services_count} Spesialis</b>
                          </div>
                        ) : null}
                      </div>
                    ) : (
                      <div style={{ fontSize: '0.74rem', color: '#64748B', fontStyle: 'italic' }}>
                        {cap.note || 'Data keterisian tempat tidur (BOR) dan kuota belum terhubung ke prototipe.'}
                      </div>
                    )}
                  </div>

                  {/* Actions */}
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div style={{ fontSize: '0.72rem', color: '#94A3B8' }}>
                      Sumber: {fac.source_system}
                    </div>

                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        handleOpenDetail(fac);
                      }}
                      style={{
                        padding: '6px 14px',
                        background: '#0066B3',
                        color: 'white',
                        border: 'none',
                        borderRadius: 6,
                        fontSize: '0.78rem',
                        fontWeight: 600,
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: 6
                      }}
                    >
                      <Eye size={13} />
                      Detail Faskes
                    </button>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Pagination Controls */}
          {totalPages > 1 && (
            <div style={{
              display: 'flex',
              justifyContent: 'center',
              alignItems: 'center',
              gap: 8,
              marginTop: 20
            }}>
              <button
                disabled={page <= 1}
                onClick={() => setPage(p => Math.max(1, p - 1))}
                style={{
                  padding: '8px 14px',
                  borderRadius: 6,
                  border: '1px solid #CBD5E1',
                  background: page <= 1 ? '#F1F5F9' : 'white',
                  color: page <= 1 ? '#94A3B8' : '#1E293B',
                  cursor: page <= 1 ? 'not-allowed' : 'pointer',
                  fontSize: '0.8rem',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 4
                }}
              >
                <ChevronLeft size={16} />
                Sebelumnya
              </button>

              <span style={{ fontSize: '0.8rem', color: '#475569', fontWeight: 600, padding: '0 8px' }}>
                Hal {page} dari {totalPages}
              </span>

              <button
                disabled={page >= totalPages}
                onClick={() => setPage(p => Math.min(totalPages, p + 1))}
                style={{
                  padding: '8px 14px',
                  borderRadius: 6,
                  border: '1px solid #CBD5E1',
                  background: page >= totalPages ? '#F1F5F9' : 'white',
                  color: page >= totalPages ? '#94A3B8' : '#1E293B',
                  cursor: page >= totalPages ? 'not-allowed' : 'pointer',
                  fontSize: '0.8rem',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 4
                }}
              >
                Berikutnya
                <ChevronRight size={16} />
              </button>
            </div>
          )}
        </div>
      </div>

      {/* 4. Complete Detail Modal */}
      {detailModalOpen && (
        <div className="modal-overlay" onClick={() => setDetailModalOpen(false)}>
          <div 
            className="modal-content" 
            onClick={(e) => e.stopPropagation()}
            style={{ maxWidth: 650, width: '100%', maxHeight: '90vh', overflowY: 'auto' }}
          >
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
                <Building2 size={20} color="#0066B3" />
                <h3 style={{ fontSize: '1rem', fontWeight: 700, color: '#0F172A', margin: 0 }}>
                  Informasi Lengkap Fasilitas Kesehatan
                </h3>
              </div>
              <button
                onClick={() => setDetailModalOpen(false)}
                style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#64748B' }}
              >
                <X size={18} />
              </button>
            </div>

            {/* Modal Body */}
            <div style={{ padding: '20px' }}>
              {detailLoading ? (
                <div style={{ textAlign: 'center', padding: 40, color: '#64748B' }}>
                  <Activity size={24} className="animate-spin" style={{ margin: '0 auto 8px' }} />
                  <div>Mengambil data spesifik faskes...</div>
                </div>
              ) : (
                (() => {
                  const item = facilityDetail || selectedFacility;
                  if (!item) return null;
                  const isBPJS = item.bpjs_contract_status === 'VERIFIED';
                  const cap = item.capacity_summary || {};
                  const isSim = cap.data_mode === 'SIMULATION';

                  return (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                      <div>
                        <div style={{ display: 'flex', gap: 6, marginBottom: 8, flexWrap: 'wrap' }}>
                          <span style={{
                            fontSize: '0.72rem',
                            fontWeight: 800,
                            background: '#0066B3',
                            color: 'white',
                            padding: '2px 8px',
                            borderRadius: 4
                          }}>
                            KELAS {item.hospital_class?.replace(/Kelas\s*/i, '') || 'C'}
                          </span>
                          <span style={{
                            fontSize: '0.72rem',
                            fontWeight: 700,
                            background: isBPJS ? '#ECFDF5' : '#F1F5F9',
                            color: isBPJS ? '#047857' : '#475569',
                            padding: '2px 8px',
                            borderRadius: 4,
                            border: `1px solid ${isBPJS ? '#A7F3D0' : '#CBD5E1'}`
                          }}>
                            {isBPJS ? 'KERJASAMA BPJS TERVERIFIKASI' : 'NON-BPJS / BELUM TERVERIFIKASI'}
                          </span>
                        </div>

                        <h3 style={{ fontSize: '1.2rem', fontWeight: 800, color: '#0F172A', margin: 0 }}>
                          {item.name}
                        </h3>
                        {item.official_name && item.official_name !== item.name && (
                          <div style={{ fontSize: '0.8rem', color: '#64748B', marginTop: 2 }}>
                            Nama Resmi: {item.official_name}
                          </div>
                        )}
                      </div>

                      {/* Administrative Details Table */}
                      <div style={{
                        background: '#F8FAFC',
                        borderRadius: 8,
                        padding: '12px 16px',
                        border: '1px solid #E2E8F0',
                        fontSize: '0.82rem'
                      }}>
                        <div style={{ display: 'grid', gridTemplateColumns: '130px 1fr', gap: '8px 12px' }}>
                          <span style={{ color: '#64748B' }}>Kode Faskes:</span>
                          <strong style={{ fontFamily: 'monospace' }}>{item.code}</strong>

                          <span style={{ color: '#64748B' }}>Internal ID:</span>
                          <span style={{ fontFamily: 'monospace', color: '#475569' }}>{item.facility_id}</span>

                          <span style={{ color: '#64748B' }}>Alamat:</span>
                          <span>{item.address || '-'}</span>

                          <span style={{ color: '#64748B' }}>Wilayah:</span>
                          <span>{item.regency_city}, {item.province}</span>

                          <span style={{ color: '#64748B' }}>Kontak Publik:</span>
                          <span>{item.phone || item.email || 'Belum terdata'}</span>

                          <span style={{ color: '#64748B' }}>Koordinat:</span>
                          <span>
                            {item.location?.coordinates ? (
                              <a
                                href={`https://www.google.com/maps/search/?api=1&query=${item.location.coordinates[1]},${item.location.coordinates[0]}`}
                                target="_blank"
                                rel="noopener noreferrer"
                                style={{ color: '#0066B3', display: 'inline-flex', alignItems: 'center', gap: 4 }}
                              >
                                {item.location.coordinates[1]}, {item.location.coordinates[0]}
                                <ExternalLink size={12} />
                              </a>
                            ) : (
                              <span style={{ color: '#94A3B8' }}>Koordinat tidak tersedia</span>
                            )}
                          </span>
                        </div>
                      </div>

                      {/* Capacity Status */}
                      <div style={{
                        background: isSim ? '#F0F9FF' : '#FFFFFF',
                        borderRadius: 8,
                        padding: '14px',
                        border: `1px solid ${isSim ? '#BAE6FD' : '#CBD5E1'}`
                      }}>
                        <div style={{ fontWeight: 700, fontSize: '0.85rem', color: '#0F172A', marginBottom: 6 }}>
                          Data Kapasitas &amp; Keterisian Tempat Tidur
                        </div>
                        <div style={{ fontSize: '0.8rem', color: isSim ? '#0284C7' : '#475569', fontWeight: 600, marginBottom: 8 }}>
                          Mode Data: {isSim ? 'SIMULASI LOKAL PETA-JKN' : cap.data_mode === 'LIVE' ? 'DATA RESMI TERHUBUNG' : 'Katalog Statis (Belum Terhubung)'}
                        </div>

                        {cap.bor !== null && cap.bor !== undefined ? (
                          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))', gap: 8, fontSize: '0.8rem' }}>
                            <div style={{ background: 'white', padding: 8, borderRadius: 6, border: '1px solid #E2E8F0' }}>
                              <div style={{ fontSize: '0.7rem', color: '#64748B' }}>BOR</div>
                              <div style={{ fontSize: '1.1rem', fontWeight: 800, color: cap.is_safeguard_locked ? '#DC2626' : '#059669' }}>
                                {cap.bor}%
                              </div>
                            </div>
                            <div style={{ background: 'white', padding: 8, borderRadius: 6, border: '1px solid #E2E8F0' }}>
                              <div style={{ fontSize: '0.7rem', color: '#64748B' }}>TEMPAT TIDUR</div>
                              <div style={{ fontSize: '1.1rem', fontWeight: 800 }}>
                                {cap.occupied_beds ?? '-'} / {cap.total_beds ?? '-'}
                              </div>
                            </div>
                            <div style={{ background: 'white', padding: 8, borderRadius: 6, border: '1px solid #E2E8F0' }}>
                              <div style={{ fontSize: '0.7rem', color: '#64748B' }}>STATUS LOCK</div>
                              <div style={{ fontSize: '0.9rem', fontWeight: 800, color: cap.is_safeguard_locked ? '#DC2626' : '#059669' }}>
                                {cap.is_safeguard_locked ? 'TERKUNCI' : 'TERBUKA'}
                              </div>
                            </div>
                          </div>
                        ) : (
                          <div style={{ fontSize: '0.78rem', color: '#64748B', fontStyle: 'italic' }}>
                            {cap.note || 'Data kuota dan tempat tidur belum terhubung secara langsung.'}
                          </div>
                        )}
                      </div>

                      {/* Services Catalog */}
                      {item.services && item.services.length > 0 && (
                        <div>
                          <div style={{ fontWeight: 700, fontSize: '0.85rem', color: '#0F172A', marginBottom: 8 }}>
                            Layanan Poliklinik &amp; Spesialis Terdata ({item.services.length})
                          </div>
                          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                            {item.services.map((s, idx) => (
                              <span
                                key={idx}
                                style={{
                                  fontSize: '0.75rem',
                                  padding: '4px 10px',
                                  borderRadius: 6,
                                  background: '#F1F5F9',
                                  border: '1px solid #CBD5E1',
                                  color: '#334155'
                                }}
                              >
                                {s.service_name || s.name || s.service_code}
                                {s.quota_remaining !== undefined && ` (${s.quota_remaining} slot)`}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Provenance Audit Metadata */}
                      <div style={{
                        borderTop: '1px solid #E2E8F0',
                        paddingTop: 12,
                        fontSize: '0.72rem',
                        color: '#94A3B8',
                        display: 'flex',
                        justifyContent: 'space-between',
                        flexWrap: 'wrap',
                        gap: 6
                      }}>
                        <div>Sistem Sumber: <b>{item.source_system}</b></div>
                        <div>Diimpor Pada: <b>{item.imported_at ? new Date(item.imported_at).toLocaleDateString('id-ID') : '-'}</b></div>
                      </div>
                    </div>
                  );
                })()
              )}
            </div>

            {/* Modal Footer */}
            <div style={{
              padding: '12px 20px',
              borderTop: '1px solid #E2E8F0',
              background: '#F8FAFC',
              display: 'flex',
              justifyContent: 'flex-end'
            }}>
              <button
                onClick={() => setDetailModalOpen(false)}
                style={{
                  padding: '8px 18px',
                  background: '#64748B',
                  color: 'white',
                  border: 'none',
                  borderRadius: 6,
                  fontSize: '0.82rem',
                  fontWeight: 600,
                  cursor: 'pointer'
                }}
              >
                Tutup
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}
