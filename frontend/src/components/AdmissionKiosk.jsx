import React, { useState, useEffect } from 'react';
import { 
  Scan, 
  CheckCircle2, 
  XCircle, 
  Building2, 
  UserCheck, 
  ShieldAlert, 
  Clock, 
  RefreshCw,
  MapPin,
  ArrowRight,
  AlertCircle,
  X
} from 'lucide-react';
import { fetchHospitalList, checkinTicket, fetchTicket, rejectReferral } from '../api';
import InfoButton from './InfoButton';

export default function AdmissionKiosk({ initialToken, initialHospitalCode, onCheckinComplete }) {
  const [hospitals, setHospitals] = useState([]);
  const [selectedHospital, setSelectedHospital] = useState(initialHospitalCode || '');
  const [tokenInput, setTokenInput] = useState(initialToken || '');
  const [staffId, setStaffId] = useState('ADM-LOBBY-01');

  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [errorMsg, setErrorMsg] = useState('');
  const [detectedTicket, setDetectedTicket] = useState(null);

  const [showRejectModal, setShowRejectModal] = useState(false);
  const [rejectReason, setRejectReason] = useState('Kapasitas tempat tidur/poli penuh mendadak');
  const [customRejectReason, setCustomRejectReason] = useState('');
  const [rejectLoading, setRejectLoading] = useState(false);
  const [rejectResult, setRejectResult] = useState(null);
  const [rejectError, setRejectError] = useState('');

  useEffect(() => {
    async function loadHospitals() {
      try {
        const data = await fetchHospitalList();
        setHospitals(data);
        if (!selectedHospital && data.length > 0) {
          const preferred = initialHospitalCode 
            ? data.find(h => h.code === initialHospitalCode)
            : data.find(h => h.code.includes('AISYIYAH'));
          setSelectedHospital(preferred ? preferred.code : data[0].code);
        }
      } catch (err) {
        console.error(err);
      }
    }
    loadHospitals();
  }, []);

  useEffect(() => {
    if (initialToken) setTokenInput(initialToken);
    if (initialHospitalCode) setSelectedHospital(initialHospitalCode);
  }, [initialToken, initialHospitalCode]);

  // Live ticket preview detection when token/code is entered
  useEffect(() => {
    let isSubscribed = true;
    const cleanToken = tokenInput.trim();
    if (cleanToken.length >= 6) {
      fetchTicket(cleanToken)
        .then(data => {
          if (isSubscribed) {
            setDetectedTicket(data);
            if (data.hospital_code) {
              setSelectedHospital(data.hospital_code);
            }
          }
        })
        .catch(() => {
          if (isSubscribed) setDetectedTicket(null);
        });
    } else {
      setDetectedTicket(null);
    }
    return () => {
      isSubscribed = false;
    };
  }, [tokenInput]);

  const handleValidateAndCheckin = async (e, overrideHospital) => {
    if (e && e.preventDefault) e.preventDefault();
    const hospToUse = overrideHospital || (detectedTicket?.hospital_code) || selectedHospital;
    if (!tokenInput.trim() || !hospToUse) return;

    if (hospToUse !== selectedHospital) {
      setSelectedHospital(hospToUse);
    }

    setLoading(true);
    setErrorMsg('');
    setResult(null);

    try {
      const res = await checkinTicket(tokenInput.trim(), hospToUse, staffId);
      setResult(res);
      if (detectedTicket) {
        setDetectedTicket(prev => ({
          ...prev,
          status: 'USED',
          checked_in_at: res.checked_in_at
        }));
      }
      if (onCheckinComplete) {
        onCheckinComplete(res);
      }
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setTokenInput('');
    setResult(null);
    setErrorMsg('');
    setRejectResult(null);
    setDetectedTicket(null);
  };

  const handleReject = async () => {
    const finalReason = rejectReason === 'Lainnya' ? customRejectReason.trim() : rejectReason;
    if (!finalReason) {
      setRejectError('Mohon cantumkan alasan penolakan rujukan.');
      return;
    }
    setRejectLoading(true);
    setRejectError('');
    try {
      const codeToReject = detectedTicket?.referral_code || tokenInput.trim();
      const res = await rejectReferral(codeToReject, {
        hospital_code: selectedHospital,
        rejection_reason: finalReason,
        officer_id: staffId
      });
      setRejectResult(res);
      setShowRejectModal(false);
      setResult(null);
      setErrorMsg('');
      setDetectedTicket(null);
      setTokenInput('');
    } catch (err) {
      setRejectError('Gagal menolak rujukan: ' + (err.message || 'Kesalahan sistem'));
    } finally {
      setRejectLoading(false);
    }
  };

  // Extract target hospital from error message if mismatch occurs
  const mismatchMatch = errorMsg && errorMsg.match(/dialokasikan untuk RS ([A-Za-z0-9_-]+)(?: \(([^)]+)\))?/i);
  const targetHospitalCode = mismatchMatch ? mismatchMatch[1] : null;
  const targetHospitalName = mismatchMatch ? (mismatchMatch[2] || targetHospitalCode) : null;

  return (
    <div className="kiosk-container">
      <div className="card" style={{ marginBottom: 20 }}>
        {/* Simulation Demo Banner */}
        <div style={{
          padding: '8px 14px',
          background: '#EFF6FF',
          borderBottom: '1px solid #BFDBFE',
          borderRadius: '8px 8px 0 0',
          margin: '-16px -16px 14px -16px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          fontSize: '0.8rem',
          color: '#1E40AF'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontWeight: 700 }}>
            <span>KIOSK ADMISI MANDIRI (MODE SIMULASI DEMO)</span>
          </div>
          <InfoButton
            title="Fast-Track Admission Kiosk RS"
            content="Simulasi terminal mandiri di lobi rumah sakit untuk memvalidasi kedatangan pasien rujukan. Petugas atau pasien memindai token QR untuk check-in instan tanpa antre manual di loket berkas pendaftaran fisik."
          />
        </div>

        <div className="section-header-row kiosk-header-row" style={{ marginBottom: 0 }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <h3 className="card-title" style={{ marginBottom: 4 }}>
                <Scan size={22} color="#0066B3" />
                <span>Fast-Track Admission Scanner Kiosk</span>
              </h3>
              <InfoButton
                title="Pemeriksaan Keabsahan Tiket Rujukan"
                content="Kiosk memeriksa kode token atau QR untuk mencocokkan faskes tujuan, status pengesahan DPJP, tanggal reservasi, dan sisa masa berlaku tiket."
              />
            </div>
            <p style={{ fontSize: '0.82rem', color: '#64748B' }}>
              Validasi kedatangan tiket rujukan digital simulasi (Kode Token Perantara / Kode Tiket).
            </p>
          </div>

          <div className="kiosk-hospital-select-container" data-tour="kiosk-hospital-select">
            <Building2 size={16} color="#64748B" style={{ flexShrink: 0 }} />
            <select
              className="form-select kiosk-hospital-select"
              value={selectedHospital}
              onChange={(e) => setSelectedHospital(e.target.value)}
              aria-label="Pilih Terminal Rumah Sakit"
            >
              {hospitals.map(h => (
                <option key={h.code} value={h.code}>{h.name} ({h.code})</option>
              ))}
            </select>
          </div>
        </div>

        {/* Role & Governance Banner */}
        <div style={{
          marginTop: 12,
          padding: '8px 12px',
          background: '#F1F5F9',
          borderRadius: 6,
          border: '1px solid #CBD5E1',
          fontSize: '0.8rem',
          color: '#334155',
          display: 'flex',
          alignItems: 'center',
          gap: 8
        }}>
          <UserCheck size={16} color="#0066B3" style={{ flexShrink: 0 }} />
          <span><strong>Peran: Petugas Admisi RS</strong> — Verifikasi kedatangan pasien rujukan JKN, validasi check-in tiket kuota, atau penolakan dengan alasan administratif/klinis ke FKTP perujuk (tanpa auto-reroute).</span>
        </div>
      </div>

      <div className="card">
        <form onSubmit={handleValidateAndCheckin}>
          <div className="kiosk-scanner-box" data-tour="kiosk-scanner-box">
            <Scan size={48} color="#0066B3" style={{ margin: '0 auto 12px' }} />
            <h4 style={{ fontSize: '1.1rem', fontWeight: 700, color: '#1E293B' }}>
              Pindai QR Code atau Masukkan Token / Kode Tiket Pasien
            </h4>
            <p style={{ fontSize: '0.82rem', color: '#64748B', maxWidth: 480, margin: '6px auto 18px' }}>
              Arahkan scanner ke QR tiket atau masukkan Kode Token Perantara (PETA-...), Kode Tiket (TKT-...), atau ID Rujukan (REF-...).
            </p>

            <div style={{ maxWidth: 520, width: '100%', boxSizing: 'border-box', margin: '0 auto' }}>
              <input
                type="text"
                className="form-input"
                style={{ textAlign: 'center', fontFamily: 'monospace', fontWeight: 600, fontSize: '0.95rem' }}
                placeholder="Contoh: PETA-... (Opaque Token), TKT-..., atau REF-..."
                value={tokenInput}
                onChange={(e) => setTokenInput(e.target.value)}
              />

              {/* Detected Ticket Preview Badge */}
              {detectedTicket && (
                <div style={{
                  marginTop: 10,
                  padding: '8px 12px',
                  borderRadius: 6,
                  fontSize: '0.8rem',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  background: detectedTicket.hospital_code === selectedHospital ? '#F0FDF4' : '#FFFBEB',
                  border: `1px solid ${detectedTicket.hospital_code === selectedHospital ? '#BBF7D0' : '#FDE68A'}`,
                  color: detectedTicket.hospital_code === selectedHospital ? '#166534' : '#92400E'
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                    <MapPin size={14} />
                    <span>
                      Tujuan: <strong>{detectedTicket.hospital_name}</strong> ({detectedTicket.service_name})
                    </span>
                  </div>

                  {detectedTicket.hospital_code !== selectedHospital && (
                    <button
                      type="button"
                      className="btn btn-outline"
                      style={{ padding: '3px 8px', fontSize: '0.74rem', borderColor: '#F59E0B', color: '#B45309' }}
                      onClick={() => setSelectedHospital(detectedTicket.hospital_code)}
                    >
                      Beralih ke RS Ini
                    </button>
                  )}
                </div>
              )}
              {/* Detected USED status indicator */}
              {detectedTicket && detectedTicket.status === 'USED' && (
                <div style={{
                  marginTop: 10,
                  padding: '10px 14px',
                  borderRadius: 6,
                  fontSize: '0.82rem',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 8,
                  textAlign: 'left',
                  background: '#EFF6FF',
                  border: '1px solid #BFDBFE',
                  color: '#1E40AF'
                }}>
                  <CheckCircle2 size={18} color="#2563EB" style={{ flexShrink: 0 }} />
                  <div>
                    <strong style={{ display: 'block', color: '#1E3A8A' }}>Tiket Telah Selesai Check-In</strong>
                    <span style={{ fontSize: '0.76rem', color: '#3B82F6' }}>
                      Tiket ini sudah divalidasi {detectedTicket.checked_in_at ? `pada ${new Date(detectedTicket.checked_in_at).toLocaleTimeString('id-ID')}` : ''} untuk poli {detectedTicket.service_name} di {detectedTicket.hospital_name}.
                    </span>
                  </div>
                </div>
              )}
            </div>

            <div style={{ display: 'flex', gap: 12, justifyContent: 'center', marginTop: 18, flexWrap: 'wrap' }}>
              <button
                type="button"
                className="btn btn-outline"
                onClick={handleReset}
                disabled={loading || rejectLoading}
              >
                <RefreshCw size={16} />
                <span>Bersihkan</span>
              </button>

              {tokenInput.trim() && detectedTicket?.status !== 'USED' && (
                <button
                  type="button"
                  className="btn btn-outline"
                  style={{ borderColor: '#EF4444', color: '#DC2626' }}
                  onClick={() => setShowRejectModal(true)}
                  disabled={loading || rejectLoading}
                >
                  <XCircle size={16} />
                  <span>Tolak Rujukan & Kembalikan ke FKTP</span>
                </button>
              )}

              <button
                type="submit"
                className="btn btn-primary"
                data-tour="kiosk-checkin-btn"
                disabled={loading || rejectLoading || !tokenInput.trim() || detectedTicket?.status === 'USED'}
                style={detectedTicket?.status === 'USED' ? { background: '#94A3B8', borderColor: '#94A3B8', cursor: 'not-allowed' } : {}}
              >
                <UserCheck size={16} />
                <span>
                  {loading 
                    ? 'Memvalidasi Token...' 
                    : (detectedTicket?.status === 'USED' ? '✓ Tiket Sudah Digunakan' : 'Verifikasi & Check-In Admisi')}
                </span>
              </button>
            </div>
          </div>
        </form>

        {/* Rejection Feedback */}
        {rejectResult && (
          <div className="scan-feedback-badge" style={{ background: '#FEF2F2', border: '1px solid #FECACA', color: '#991B1B', marginTop: 20 }}>
            <XCircle size={32} color="#DC2626" style={{ flexShrink: 0 }} />
            <div style={{ flex: 1 }}>
              <h4 style={{ fontSize: '1rem', fontWeight: 700, color: '#991B1B' }}>
                RUJUKAN BERHASIL DITOLAK & DIKEMBALIKAN KE FKTP
              </h4>
              <p style={{ fontSize: '0.85rem', color: '#B91C1C', marginTop: 2 }}>
                {rejectResult.message}
              </p>
              <div style={{ marginTop: 8, fontSize: '0.78rem', color: '#7F1D1D' }}>
                ID Rujukan: <strong>{rejectResult.referral_code}</strong> • Status: <strong>{rejectResult.status}</strong> • Alasan: <em>"{rejectResult.rejection_reason}"</em>
              </div>
              <div style={{ marginTop: 6, fontSize: '0.74rem', color: '#991B1B', lineHeight: 1.4 }}>
                💡 <strong>Tata Kelola Klinis Terjaga:</strong> Kuota rumah sakit telah dikembalikan (+1). Sistem tidak memindahkan pasien otomatis (tanpa auto-reroute); dokter di FKTP pengirim bertindak untuk menentukan alternatif rujukan sesuai diskresi medis.
              </div>
            </div>
          </div>
        )}

        {/* Success Feedback */}
        {result && (
          <div className="scan-feedback-badge" style={{ background: '#ECFDF5', border: '1px solid #A7F3D0', color: '#065F46', marginTop: 20 }}>
            <CheckCircle2 size={32} color="#059669" style={{ flexShrink: 0 }} />
            <div style={{ flex: 1 }}>
              <h4 style={{ fontSize: '1rem', fontWeight: 700, color: '#065F46' }}>
                VALIDASI BERHASIL: PASIEN TELAH CHECK-IN
              </h4>
              <p style={{ fontSize: '0.85rem', color: '#047857', marginTop: 2 }}>
                {result.message}
              </p>
              <div style={{ display: 'flex', gap: 16, marginTop: 10, fontSize: '0.78rem', flexWrap: 'wrap' }}>
                <div>Kode Tiket: <strong>{result.ticket_code}</strong></div>
                <div>ID Rujukan: <strong>{result.referral_code}</strong></div>
                <div>Layanan: <strong>{result.service_name}</strong></div>
                <div>Waktu Check-In: <strong>{new Date(result.checked_in_at).toLocaleTimeString('id-ID')}</strong></div>
              </div>
            </div>
          </div>
        )}

        {/* Error Feedback */}
        {errorMsg && (
          <div className="scan-feedback-badge" style={{ background: '#FEF2F2', border: '1px solid #FECACA', color: '#991B1B', marginTop: 20 }}>
            <ShieldAlert size={32} color="#DC2626" style={{ flexShrink: 0 }} />
            <div style={{ flex: 1 }}>
              <h4 style={{ fontSize: '1rem', fontWeight: 700, color: '#991B1B' }}>
                CHECK-IN DITOLAK OLEH SISTEM
              </h4>
              <p style={{ fontSize: '0.85rem', color: '#B91C1C', marginTop: 2 }}>
                {errorMsg}
              </p>

              {/* 1-Click Remediation if hospital mismatch */}
              {targetHospitalCode && (
                <div style={{
                  marginTop: 12,
                  padding: '12px 14px',
                  background: '#FFFBEB',
                  border: '1px solid #FCD34D',
                  borderRadius: 8,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  flexWrap: 'wrap',
                  gap: 10
                }}>
                  <div>
                    <div style={{ fontWeight: 700, color: '#92400E', fontSize: '0.84rem' }}>
                      💡 Ketidaksesuaian Terminal Faskes
                    </div>
                    <div style={{ fontSize: '0.78rem', color: '#7F1D1D', marginTop: 2 }}>
                      Tiket ini dialokasikan untuk <strong>{targetHospitalName} ({targetHospitalCode})</strong>.
                    </div>
                  </div>
                  <button
                    type="button"
                    className="btn btn-primary"
                    style={{ background: '#D97706', borderColor: '#B45309', padding: '6px 12px', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: 6 }}
                    onClick={() => handleValidateAndCheckin(null, targetHospitalCode)}
                    disabled={loading}
                  >
                    <RefreshCw size={14} className={loading ? 'spin' : ''} />
                    <span>Beralih ke Kiosk {targetHospitalName} & Check-In</span>
                  </button>
                </div>
              )}

              <span style={{ fontSize: '0.72rem', color: '#7F1D1D', display: 'block', marginTop: 8 }}>
                Proteksi keamanan: Mencegah pemindaian tiket ganda (anti-replay), tiket kedaluwarsa, atau ketidaksesuaian rumah sakit tujuan.
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Modal Dialog Tolak Rujukan */}
      {showRejectModal && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(15, 23, 42, 0.6)',
          backdropFilter: 'blur(4px)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 9999,
          padding: 16
        }}>
          <div className="card" style={{ maxWidth: 520, width: '100%', background: 'white', borderRadius: 12, padding: 24, boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.2)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid #E2E8F0', paddingBottom: 12, marginBottom: 16 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <XCircle size={22} color="#DC2626" />
                <h3 style={{ fontSize: '1.05rem', fontWeight: 800, margin: 0, color: '#991B1B' }}>
                  Tolak Rujukan & Kembalikan ke FKTP
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setShowRejectModal(false)}
                style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#64748B' }}
              >
                <X size={20} />
              </button>
            </div>

            <p style={{ fontSize: '0.84rem', color: '#475569', marginBottom: 14, lineHeight: 1.4 }}>
              Rujukan untuk tiket/token <strong>{tokenInput}</strong> akan ditolak dan dikembalikan ke FKTP perujuk. Kuota poliklinik/bed di RS akan dipulihkan secara otomatis.
            </p>

            <div style={{ marginBottom: 14 }}>
              <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 700, color: '#1E293B', marginBottom: 6 }}>
                Alasan Penolakan Fasilitas Penerima:
              </label>
              <select
                className="form-select"
                value={rejectReason}
                onChange={(e) => setRejectReason(e.target.value)}
                style={{ width: '100%', marginBottom: 8 }}
              >
                <option value="Kapasitas tempat tidur/poli penuh mendadak">Kapasitas tempat tidur / poliklinik penuh mendadak</option>
                <option value="Kondisi klinis pasien memerlukan fasilitas level sub-spesialis lebih tinggi">Kondisi klinis pasien memerlukan fasilitas level sub-spesialis lebih tinggi</option>
                <option value="Persyaratan berkas / indikasi medis rujukan tidak memenuhi kriteria">Persyaratan berkas / indikasi medis rujukan tidak memenuhi kriteria</option>
                <option value="Lainnya">Alasan Lainnya (Tulis Manual)</option>
              </select>

              {rejectReason === 'Lainnya' && (
                <textarea
                  className="form-input"
                  placeholder="Tuliskan alasan penolakan rujukan secara jelas..."
                  value={customRejectReason}
                  onChange={(e) => setCustomRejectReason(e.target.value)}
                  rows={3}
                  style={{ width: '100%', boxSizing: 'border-box' }}
                />
              )}
            </div>

            <div style={{
              background: '#FFFBEB',
              border: '1px solid #FCD34D',
              borderRadius: 6,
              padding: '10px 12px',
              fontSize: '0.76rem',
              color: '#92400E',
              marginBottom: 16
            }}>
              <strong>Prinsip Tanpa Auto-Reroute:</strong> Sistem tidak akan memindahkan pasien secara otomatis demi keselamatan klinis. Dokter di FKTP perujuk akan meninjau dan memilih alternatif fasilitas.
            </div>

            {rejectError && (
              <div style={{
                background: '#FEE2E2',
                border: '1px solid #FCA5A5',
                color: '#991B1B',
                borderRadius: 6,
                padding: '8px 12px',
                fontSize: '0.8rem',
                marginBottom: 16,
                display: 'flex',
                alignItems: 'center',
                gap: 8
              }}>
                <AlertCircle size={16} style={{ flexShrink: 0 }} />
                <span>{rejectError}</span>
              </div>
            )}

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
              <button
                type="button"
                className="btn btn-outline"
                onClick={() => setShowRejectModal(false)}
                disabled={rejectLoading}
              >
                Batal
              </button>
              <button
                type="button"
                className="btn btn-primary"
                style={{ background: '#DC2626', borderColor: '#B91C1C' }}
                onClick={handleReject}
                disabled={rejectLoading}
              >
                {rejectLoading ? 'Memproses Penolakan...' : 'Konfirmasi Tolak Rujukan'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
