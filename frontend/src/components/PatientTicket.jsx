import React, { useState, useEffect } from 'react';
import { QRCodeSVG } from 'qrcode.react';
import { 
  Ticket, 
  Clock, 
  MapPin, 
  Building2, 
  User, 
  ShieldCheck, 
  Copy, 
  Check, 
  Search,
  ExternalLink,
  Printer,
  AlertTriangle,
  AlertCircle,
  ArrowLeft,
  CheckCircle2
} from 'lucide-react';
import { fetchReferralByCode, approveReferral } from '../api';
import InfoButton from './InfoButton';

export default function PatientTicket({ initialReferralData, onNavigateToKiosk, onNavigateToDoctorPortal }) {
  const [referral, setReferral] = useState(initialReferralData);
  const [searchCode, setSearchCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [approving, setApproving] = useState(false);
  const [approveSuccessMsg, setApproveSuccessMsg] = useState('');
  const [searchError, setSearchError] = useState('');
  const [approveError, setApproveError] = useState('');
  const [copied, setCopied] = useState(false);
  const [timeLeft, setTimeLeft] = useState('');
  const [isExpired, setIsExpired] = useState(false);

  useEffect(() => {
    if (initialReferralData) {
      setReferral(initialReferralData);
      setSearchCode(initialReferralData.referral_code);
    }
  }, [initialReferralData]);

  // Expiration countdown
  useEffect(() => {
    if (!referral || !referral.expires_at) return;

    const interval = setInterval(() => {
      const now = new Date().getTime();
      const expiry = new Date(referral.expires_at).getTime();
      const diff = expiry - now;

      if (diff <= 0) {
        setTimeLeft('KEDALUWARSA (EXPIRED)');
        setIsExpired(true);
        clearInterval(interval);
      } else {
        const hours = Math.floor(diff / (1000 * 60 * 60));
        const mins = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
        const secs = Math.floor((diff % (1000 * 60)) / 1000);
        setTimeLeft(
          `${hours.toString().padStart(2, '0')}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
        );
        setIsExpired(false);
      }
    }, 1000);

    return () => clearInterval(interval);
  }, [referral]);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!searchCode.trim()) return;
    setLoading(true);
    setSearchError('');
    try {
      const data = await fetchReferralByCode(searchCode.trim().toUpperCase());
      setReferral(data);
    } catch (err) {
      setSearchError(err.message || 'Gagal mencari tiket.');
    } finally {
      setLoading(false);
    }
  };

  const handleApproveDraft = async () => {
    if (!referral?.referral_code) return;
    setApproving(true);
    setApproveSuccessMsg('');
    setApproveError('');
    try {
      const res = await approveReferral(referral.referral_code, {
        doctor_name: referral.doctor_name || 'dr. DPJP Perujuk',
        actor_role: 'DOKTER_FKTP'
      });
      setApproveSuccessMsg(res.message || 'Rujukan berhasil disahkan secara klinis oleh Dokter DPJP!');
      const updated = await fetchReferralByCode(referral.referral_code);
      setReferral(updated);
    } catch (err) {
      setApproveError(err.message || 'Gagal mengesahkan rujukan.');
    } finally {
      setApproving(false);
    }
  };

  const getStatusBadge = () => {
    if (referral?.status === 'CHECKED_IN') {
      return { text: '✓ SUDAH CHECK-IN', bg: '#059669' };
    }
    if (referral?.status === 'DRAFT') {
      return { text: '📝 DRAF USULAN (BELUM DISAHKAN)', bg: '#D97706' };
    }
    if (referral?.status === 'REJECTED_REVIEW_REQUIRED') {
      return { text: '❌ DITOLAK RS — PERLU TINJAUAN FKTP', bg: '#DC2626' };
    }
    if (referral?.status === 'CLINICAL_APPROVED') {
      return { text: '✓ DISAHKAN KLINIS DPJP', bg: '#2563EB' };
    }
    if (referral?.is_simulation || referral?.referral_code?.startsWith('SIMULASI-')) {
      return { text: '⚡ SIMULASI TERESERVASI', bg: '#D97706' };
    }
    return { text: '● SLOT TERESERVASI', bg: '#2563EB' };
  };

  const getReferralTypeBadge = () => {
    const t = referral?.referral_type || 'RAWAT_JALAN';
    if (t === 'GAWAT_DARURAT') return { label: '🚨 GAWAT DARURAT', bg: '#FEE2E2', border: '#FCA5A5', color: '#991B1B' };
    if (t === 'RAWAT_INAP') return { label: '🛏️ RAWAT INAP', bg: '#FEF3C7', border: '#FCD34D', color: '#92400E' };
    return { label: '🚶 RAWAT JALAN', bg: '#EFF6FF', border: '#BFDBFE', color: '#1E40AF' };
  };

  const tokenToDisplay = referral?.plain_token || referral?.ticket_code || '';

  const copyToken = () => {
    if (!tokenToDisplay) return;
    navigator.clipboard.writeText(tokenToDisplay);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div style={{ maxWidth: 720, width: '100%', boxSizing: 'border-box', margin: '0 auto' }}>
      {/* Search Header */}
      <div className="card" style={{ marginBottom: 20 }} data-tour="ticket-search-box">
        <form onSubmit={handleSearch} className="ticket-search-form">
          <input
            type="text"
            className="form-input"
            placeholder="Masukkan Kode Rujukan (misal: REF-KDS-XXXXX)"
            value={searchCode}
            onChange={(e) => setSearchCode(e.target.value)}
          />
          <button type="submit" className="btn btn-primary" disabled={loading} style={{ whiteSpace: 'nowrap' }}>
            <Search size={16} />
            <span>Cari Tiket</span>
          </button>
        </form>
        {searchError && (
          <div style={{ marginTop: 10, padding: '8px 12px', background: '#FEE2E2', border: '1px solid #FCA5A5', borderRadius: 6, color: '#991B1B', fontSize: '0.82rem', display: 'flex', alignItems: 'center', gap: 8 }}>
            <AlertCircle size={16} style={{ flexShrink: 0 }} />
            <span>{searchError}</span>
          </div>
        )}
      </div>

      {!referral ? (
        <div className="card" style={{ textAlign: 'center', padding: '48px 24px' }} data-tour="ticket-empty-state">
          <Ticket size={48} color="#94A3B8" style={{ margin: '0 auto 12px' }} />
          <h4 style={{ color: '#1E293B', fontSize: '1.1rem', fontWeight: 700 }}>
            Belum Ada Tiket Rujukan Dipilih
          </h4>
          <p style={{ color: '#64748B', fontSize: '0.88rem', maxWidth: 400, margin: '8px auto 0' }}>
            Silakan buat rujukan baru melalui tab <strong>Portal Rujukan FKTP</strong> atau masukkan kode rujukan di atas.
          </p>
        </div>
      ) : (
        <div className="boarding-pass-card" data-tour="ticket-card">
          {/* Universal Simulation Notice Banner */}
          <div style={{
            background: '#EFF6FF',
            borderBottom: '2px solid #3B82F6',
            color: '#1E40AF',
            padding: '10px 16px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            fontSize: '0.82rem'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <ShieldCheck size={18} color="#2563EB" style={{ flexShrink: 0 }} />
              <span>
                <strong>TIKET SIMULASI PROTOTIPE</strong> — Bukan dokumen operasional resmi BPJS Kesehatan.
              </span>
            </div>
            <InfoButton
              title="Tiket Simulasi E-Boarding Pass"
              content="Tiket dan kode QR ini adalah instrumen demonstrasi alur rujukan berjenjang PETA-JKN. Token bersifat anonim (UU PDP No. 27/2022) dengan masa berlaku (TTL) simulasi 120 menit untuk uji coba integrasi kiosk admisi RS."
            />
          </div>
          {/* Success Banner if approved */}
          {approveSuccessMsg && (
            <div style={{
              background: '#ECFDF5',
              borderBottom: '2px solid #10B981',
              color: '#065F46',
              padding: '12px 16px',
              textAlign: 'center',
              fontWeight: 700,
              fontSize: '0.85rem',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 8
            }}>
              <CheckCircle2 size={18} color="#059669" />
              <span>{approveSuccessMsg}</span>
            </div>
          )}

          {/* Error Banner if approve failed */}
          {approveError && (
            <div style={{
              background: '#FEE2E2',
              borderBottom: '2px solid #DC2626',
              color: '#991B1B',
              padding: '12px 16px',
              textAlign: 'center',
              fontWeight: 700,
              fontSize: '0.85rem',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 8
            }}>
              <AlertCircle size={18} color="#DC2626" />
              <span>{approveError}</span>
            </div>
          )}

          {/* Draft Notice Banner if referral is in DRAFT status */}
          {referral.status === 'DRAFT' && (
            <div style={{
              background: '#FFFBEB',
              borderBottom: '2px solid #F59E0B',
              color: '#92400E',
              padding: '14px 18px',
              fontSize: '0.84rem'
            }}>
              <div style={{ display: 'flex', alignItems: 'flex-start', gap: 10 }}>
                <AlertTriangle size={22} color="#D97706" style={{ flexShrink: 0, marginTop: 2 }} />
                <div style={{ flex: 1 }}>
                  <div style={{ fontWeight: 800, fontSize: '0.92rem', color: '#B45309' }}>
                    DRAF USULAN RUJUKAN — MENUNGGU PENGESAHAN DOKTER DPJP
                  </div>
                  <div style={{ fontSize: '0.8rem', color: '#92400E', marginTop: 3, lineHeight: 1.4 }}>
                    Rujukan ini diinput oleh <strong>Petugas Administrasi FKTP</strong>. Kuota rumah sakit belum dikurangi dan tiket QR belum aktif sampai disahkan secara klinis oleh Dokter FKTP (DPJP).
                  </div>
                  <button
                    type="button"
                    onClick={handleApproveDraft}
                    disabled={approving}
                    className="btn btn-primary"
                    style={{
                      marginTop: 10,
                      background: '#D97706',
                      borderColor: '#B45309',
                      fontSize: '0.82rem',
                      padding: '6px 14px',
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: 6
                    }}
                  >
                    <CheckCircle2 size={15} />
                    <span>{approving ? 'Mengesahkan Rujukan...' : 'Sahkan Rujukan Klinis Sekarang (Dokter DPJP)'}</span>
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Rejection Review Banner if referral was rejected by hospital */}
          {referral.status === 'REJECTED_REVIEW_REQUIRED' && (
            <div style={{
              background: '#FEF2F2',
              borderBottom: '2px solid #EF4444',
              color: '#991B1B',
              padding: '14px 18px',
              fontSize: '0.84rem'
            }}>
              <div style={{ display: 'flex', alignItems: 'flex-start', gap: 10 }}>
                <AlertCircle size={22} color="#DC2626" style={{ flexShrink: 0, marginTop: 2 }} />
                <div style={{ flex: 1 }}>
                  <div style={{ fontWeight: 800, fontSize: '0.92rem', color: '#991B1B' }}>
                    RUJUKAN DITOLAK RS TUJUAN — PERLU TINJAUAN FKTP (TANPA AUTO-REROUTE)
                  </div>
                  <div style={{ fontSize: '0.82rem', color: '#B91C1C', marginTop: 4 }}>
                    <strong>Alasan Penolakan:</strong> {referral.rejection_reason || 'Kapasitas fasilitas penuh / rujukan dialihkan ke level pelayanan lain.'}
                  </div>
                  <div style={{ fontSize: '0.78rem', color: '#7F1D1D', marginTop: 4, lineHeight: 1.4 }}>
                    <strong>Prinsip Keselamatan Pasien:</strong> PETA-JKN mematuhi tata kelola klinis tanpa pemindahan otomatis. Kuota RS tujuan telah dikembalikan. Silakan dokter FKTP mengevaluasi alternatif rumah sakit lain.
                  </div>
                  {onNavigateToDoctorPortal && (
                    <button
                      type="button"
                      onClick={onNavigateToDoctorPortal}
                      className="btn btn-primary"
                      style={{
                        marginTop: 10,
                        background: '#DC2626',
                        borderColor: '#B91C1C',
                        fontSize: '0.82rem',
                        padding: '6px 14px',
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: 6
                      }}
                    >
                      <ArrowLeft size={15} />
                      <span>Kembali ke Portal Rujukan & Pilih RS Alternatif</span>
                    </button>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* Simulation Notice Banner if referral is simulated */}
          {(referral.is_simulation || referral.ticket_code?.startsWith('TKT-SIM-') || referral.referral_code?.startsWith('SIMULASI-')) && (
            <div style={{
              background: '#FFFBEB',
              borderBottom: '2px dashed #F59E0B',
              color: '#92400E',
              padding: '12px 16px',
              textAlign: 'center',
              fontWeight: 700,
              fontSize: '0.84rem'
            }}>
              <div style={{ fontSize: '0.95rem', marginBottom: 2 }}>⚠️ DOKUMEN SIMULASI REGIONAL</div>
              <div>{referral.watermark || 'BUKAN RUJUKAN RESMI BPJS KESEHATAN — TIDAK BERLAKU UNTUK PELAYANAN NYATA'}</div>
              <div style={{ fontSize: '0.72rem', fontWeight: 500, marginTop: 4, color: '#B45309' }}>
                Nomor tiket ({referral.ticket_code}) dan token QR ({referral.plain_token || 'PETA-SIM-...'}) adalah simulasi terisolasi dan tidak mengurangi kuota rumah sakit operasional.
              </div>
            </div>
          )}

          {/* Header */}
          <div className="boarding-pass-header">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 8 }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4 }}>
                  <span style={{ 
                    fontSize: '0.72rem', 
                    letterSpacing: '1px', 
                    textTransform: 'uppercase', 
                    opacity: 0.9, 
                    fontWeight: 700 
                  }}>
                    {(referral.is_simulation || referral.referral_code?.startsWith('SIMULASI-')) 
                      ? 'E-BOARDING PASS SIMULASI RUJUKAN' 
                      : 'E-BOARDING PASS RUJUKAN JKN'}
                  </span>
                  <span style={{
                    display: 'inline-block',
                    padding: '2px 8px',
                    borderRadius: 4,
                    fontSize: '0.7rem',
                    fontWeight: 700,
                    background: getReferralTypeBadge().bg,
                    color: getReferralTypeBadge().color,
                    border: `1px solid ${getReferralTypeBadge().border}`
                  }}>
                    {getReferralTypeBadge().label}
                  </span>
                </div>
                <h2 style={{ color: 'white', fontSize: '1.6rem', fontWeight: 800, margin: '4px 0 0' }}>
                  {referral.referral_code}
                </h2>
              </div>

              <div>
                <span style={{
                  display: 'inline-block',
                  padding: '4px 12px',
                  borderRadius: 9999,
                  fontSize: '0.75rem',
                  fontWeight: 700,
                  background: getStatusBadge().bg,
                  color: 'white'
                }}>
                  {getStatusBadge().text}
                </span>
              </div>
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 18, flexWrap: 'wrap', gap: 8 }}>
              <div className="countdown-box" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <Clock size={16} />
                <span>Masa Berlaku Reservasi (Simulasi): {timeLeft || '120:00'}</span>
                <InfoButton
                  title="Masa Berlaku Reservasi (TTL 120 Menit)"
                  content="Reservasi simulasi memiliki batas waktu (TTL) 120 menit sejak diterbitkan. Jika tidak divalidasi di kiosk admisi RS sebelum waktu habis, slot reservasi otomatis dilepas kembali ke kuota rumah sakit."
                />
              </div>

              <div style={{ fontSize: '0.75rem', opacity: 0.9 }}>
                ID Pasien: <strong>{referral.patient_pseudonym}</strong>
              </div>
            </div>
          </div>

          <div className="boarding-pass-perforation"></div>

          {/* Body Content */}
          <div style={{ padding: '24px 28px' }}>
            <div className="boarding-route-grid">
              <div>
                <div style={{ fontSize: '0.72rem', color: '#64748B', fontWeight: 700, textTransform: 'uppercase' }}>
                  Fasilitas Asal (FKTP)
                </div>
                <div style={{ fontSize: '1.05rem', fontWeight: 700, color: '#1E293B', marginTop: 2 }}>
                  {referral.fktp_code}
                </div>
                <div style={{ fontSize: '0.78rem', color: '#64748B' }}>
                  Dokter: {referral.doctor_name || 'Dokter Pemeriksa'}
                </div>
              </div>

              <div>
                <div style={{ fontSize: '0.72rem', color: '#64748B', fontWeight: 700, textTransform: 'uppercase' }}>
                  Rumah Sakit Tujuan
                </div>
                <div style={{ fontSize: '1.05rem', fontWeight: 700, color: '#0066B3', marginTop: 2 }}>
                  {referral.hospital_name || referral.hospital_code}
                </div>
                <div style={{ fontSize: '0.78rem', color: '#059669', fontWeight: 600 }}>
                  Layanan: {referral.service_name || referral.service_code}
                </div>
              </div>
            </div>

            <div style={{ background: '#F8FAFC', padding: 12, borderRadius: 8, border: '1px solid #E2E8F0', marginBottom: (referral.kode_alasan || referral.referral_reason) ? 10 : 20 }}>
              <div style={{ fontSize: '0.72rem', color: '#64748B', fontWeight: 700, textTransform: 'uppercase' }}>
                Indikasi Klinis / Catatan
              </div>
              <div style={{ fontSize: '0.85rem', color: '#334155', marginTop: 2 }}>
                {referral.clinical_notes || referral.diagnosis_indicative || 'Rujukan pemeriksaan lanjutan'}
              </div>
            </div>

            {/* Task 1 PHASE 4: show structured kode_alasan; fall back to legacy referral_reason if present */}
            {(referral.kode_alasan || referral.referral_reason) && (
              <div style={{ background: '#F0F9FF', padding: 12, borderRadius: 8, border: '1px solid #BAE6FD', marginBottom: 20 }}>
                <div style={{ fontSize: '0.72rem', color: '#0369A1', fontWeight: 700, textTransform: 'uppercase' }}>
                  Alasan Rujukan ke Faskes Lanjutan
                </div>
                <div style={{ fontSize: '0.85rem', color: '#0C4A6E', marginTop: 2, fontWeight: 500 }}>
                  {referral.kode_alasan || referral.referral_reason}
                </div>
                {referral.butir_pendukung?.catatan_tambahan && (
                  <div style={{ fontSize: '0.76rem', color: '#334155', marginTop: 4 }}>
                    Catatan: {referral.butir_pendukung.catatan_tambahan}
                  </div>
                )}
              </div>
            )}

            {/* QR Section */}
            <div className="qr-section">
              <div className="qr-frame">
                {tokenToDisplay ? (
                  <QRCodeSVG 
                    value={tokenToDisplay} 
                    size={180}
                    level="H"
                    includeMargin={true}
                  />
                ) : (
                  <div style={{ width: 180, height: 180, display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#F1F5F9', color: '#64748B' }}>
                    Token Belum Tersedia
                  </div>
                )}
              </div>

              <div style={{ marginBottom: 12 }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6, marginBottom: 4 }}>
                  <span style={{ fontSize: '0.72rem', color: '#64748B', fontWeight: 600 }}>
                    KODE TOKEN PERANTARA SIMULASI (SEKALI VALIDASI):
                  </span>
                  <InfoButton
                    title="Token Perantara Anonim (Privacy-Preserving)"
                    content="Token perantara adalah kode acak sekali pakai yang tidak memuat NIK atau identitas sensitif pasien di dalam QR code. Pemindaian di kiosk mencocokkan token ini ke sistem backend secara aman sesuai prinsip Privacy-by-Design."
                  />
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, justifyContent: 'center' }} data-tour="ticket-qr-token">
                  <code className="opaque-token-pill">
                    {tokenToDisplay || 'Token simulasi perantara'}
                  </code>
                  {tokenToDisplay && (
                    <button
                      onClick={copyToken}
                      style={{
                        background: copied ? '#ECFDF5' : '#F1F5F9',
                        color: copied ? '#059669' : '#475569',
                        border: '1px solid #CBD5E1',
                        borderRadius: 6,
                        padding: '4px 8px',
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: 4,
                        fontSize: '0.75rem'
                      }}
                      title="Salin Token untuk Check-in di Kiosk RS"
                    >
                      {copied ? <Check size={14} /> : <Copy size={14} />}
                      <span>{copied ? 'Tersalin' : 'Salin'}</span>
                    </button>
                  )}
                </div>
              </div>

              <div style={{ 
                background: '#ECFDF5', 
                border: '1px solid #A7F3D0', 
                borderRadius: 8, 
                padding: '10px 14px', 
                fontSize: '0.75rem', 
                color: '#065F46', 
                display: 'flex', 
                alignItems: 'center', 
                gap: 8,
                textAlign: 'left'
              }}>
                <ShieldCheck size={20} style={{ flexShrink: 0 }} />
                <span>
                  <strong>Kepatuhan UU PDP No. 27/2022:</strong> Barcode QR ini hanya memuat kode token perantara acak tanpa data NIK atau nomor kartu JKN terbuka. Aman dari penyalahgunaan identitas.
                </span>
              </div>
            </div>

            {/* Quick Action Bar */}
            <div className="ticket-action-bar">
              <button 
                className="btn btn-outline"
                onClick={() => window.print()}
              >
                <Printer size={16} />
                <span>Cetak Boarding Pass</span>
              </button>

              {referral.status === 'DRAFT' && (
                <button
                  type="button"
                  onClick={handleApproveDraft}
                  disabled={approving}
                  className="btn btn-primary"
                  style={{ background: '#D97706', borderColor: '#B45309' }}
                >
                  <CheckCircle2 size={16} />
                  <span>{approving ? 'Mengesahkan...' : 'Sahkan Rujukan Klinis (DPJP)'}</span>
                </button>
              )}

              {referral.status === 'REJECTED_REVIEW_REQUIRED' && onNavigateToDoctorPortal && (
                <button
                  type="button"
                  onClick={onNavigateToDoctorPortal}
                  className="btn btn-primary"
                  style={{ background: '#DC2626', borderColor: '#B91C1C' }}
                >
                  <ArrowLeft size={16} />
                  <span>Pilih Fasilitas Alternatif</span>
                </button>
              )}

              {onNavigateToKiosk && referral.status !== 'CHECKED_IN' && referral.status !== 'DRAFT' && referral.status !== 'REJECTED_REVIEW_REQUIRED' && (
                <button
                  className="btn btn-success"
                  data-tour="ticket-kiosk-btn"
                  onClick={() => onNavigateToKiosk(referral.plain_token || referral.ticket_code || referral.referral_code, referral.hospital_code || 'RS-KDS-02')}
                >
                  <span>Buka Kiosk Admisi RS untuk Check-in</span>
                  <ExternalLink size={16} />
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
