import React, { useState, useEffect, useCallback } from 'react';
import {
  ShieldAlert, Info, RefreshCw, CheckCircle2, AlertTriangle,
  BarChart3, ChevronDown, ChevronUp, X, FileSearch, Activity,
  Database, Loader2, Eye, TrendingUp, Clock, ListChecks, Zap,
  Brain, MessageSquare, HelpCircle, Cpu,
} from 'lucide-react';
import {
  fetchRiskDashboard, fetchRiskFktpDetail,
  fetchA1Signals, fetchA1Summary, summarizeSignal,
  nlpDashboardQuery, fetchFrictionLogs,
} from '../api';

// ─────────────────────────────────────────────
// Constants
// ─────────────────────────────────────────────
const SIGNAL_META = {
  R1: { label: 'Ketidaksesuaian Layanan',       color: '#DC2626', bg: '#FEF2F2', border: '#FECACA', icon: ShieldAlert },
  R2: { label: 'Alternatif Lebih Baik Dilewati', color: '#D97706', bg: '#FFFBEB', border: '#FDE68A', icon: TrendingUp  },
  R3: { label: 'Konsentrasi Rujukan Abnormal',   color: '#7C3AED', bg: '#F5F3FF', border: '#DDD6FE', icon: Activity    },
  R5: { label: 'Keputusan Data Usang',           color: '#0369A1', bg: '#E0F2FE', border: '#BAE6FD', icon: Clock       },
  A1: { label: 'Pola Tidak Lazim (ML)',          color: '#065F46', bg: '#ECFDF5', border: '#A7F3D0', icon: Brain       },
};

const SEVERITY_META = {
  perlu_ditinjau: { label: 'Perlu Ditinjau', color: '#DC2626', bg: '#FEF2F2', border: '#FECACA' },
  informasi:      { label: 'Informasi',      color: '#0369A1', bg: '#E0F2FE', border: '#BAE6FD' },
};

const ALASAN_LABEL = {
  LAYANAN_HANYA_DI_TUJUAN:                   'Layanan hanya di tujuan',
  ALTERNATIF_TANPA_LAYANAN_ATAU_KUOTA:       'Alternatif tanpa layanan/kuota',
  KAPASITAS_ALTERNATIF_PENUH_ATAU_DATA_USANG:'Kapasitas penuh / data usang',
  TENAGA_ATAU_ALAT_ALTERNATIF_TIDAK_TERSEDIA:'Tenaga/alat tidak tersedia',
  GAWAT_DARURAT:   'Gawat Darurat',
  PERMINTAAN_PASIEN:'Permintaan pasien',
  LAINNYA:         'Lainnya',
};

const AI_DISCLAIMER = 'Ringkasan AI, perlu diverifikasi peninjau manusia';
const ML_LABEL      = 'Model statistik, bukan keputusan';

// ─────────────────────────────────────────────
// Shared primitives
// ─────────────────────────────────────────────
function SignalBadge({ code }) {
  const m = SIGNAL_META[code] || { label: code, color: '#64748B', bg: '#F1F5F9', border: '#CBD5E1' };
  return (
    <span style={{
      display:'inline-flex', alignItems:'center', gap:4,
      fontSize:'0.7rem', fontWeight:700, padding:'2px 7px', borderRadius:4,
      background:m.bg, color:m.color, border:`1px solid ${m.border}`, whiteSpace:'nowrap',
    }}>{code}</span>
  );
}

function SeverityBadge({ severity }) {
  const m = SEVERITY_META[severity] || SEVERITY_META.informasi;
  return (
    <span style={{
      fontSize:'0.7rem', fontWeight:700, padding:'2px 8px', borderRadius:9999,
      background:m.bg, color:m.color, border:`1px solid ${m.border}`, whiteSpace:'nowrap',
    }}>{m.label}</span>
  );
}

function KpiCard({ label, value, subLabel, icon: Icon, color, bg, border }) {
  return (
    <div style={{ background:bg||'white', border:`1px solid ${border||'#E2E8F0'}`, borderRadius:12, padding:'18px 20px', display:'flex', flexDirection:'column', gap:6 }}>
      <div style={{ display:'flex', alignItems:'center', gap:8 }}>
        {Icon && <Icon size={18} color={color||'#0066B3'} />}
        <span style={{ fontSize:'0.75rem', fontWeight:700, color:'#64748B', textTransform:'uppercase', letterSpacing:'0.5px' }}>{label}</span>
      </div>
      <div style={{ fontSize:'2rem', fontWeight:800, color:color||'#1E293B', lineHeight:1 }}>{value??'—'}</div>
      {subLabel && <div style={{ fontSize:'0.75rem', color:'#64748B' }}>{subLabel}</div>}
    </div>
  );
}

// ─────────────────────────────────────────────
// AI Summarizer panel (shown inside signal cards)
// ─────────────────────────────────────────────
function AiSummaryPanel({ signal }) {
  const [state, setState] = useState('idle'); // idle | loading | done | error
  const [result, setResult] = useState(null);
  const [errMsg, setErrMsg] = useState('');

  const handleSummarize = async () => {
    setState('loading');
    setErrMsg('');
    try {
      const r = await summarizeSignal(signal);
      setResult(r);
      setState('done');
    } catch (e) {
      setErrMsg(e.message || 'Gagal memuat ringkasan AI');
      setState('error');
    }
  };

  if (state === 'idle') {
    return (
      <button
        onClick={handleSummarize}
        style={{
          display:'inline-flex', alignItems:'center', gap:6,
          marginTop:8, padding:'5px 12px', borderRadius:7,
          fontSize:'0.76rem', fontWeight:700, cursor:'pointer',
          background:'#F0FDF4', border:'1px solid #A7F3D0', color:'#065F46',
        }}
        aria-label="Minta ringkasan AI untuk sinyal ini"
      >
        <Brain size={14} /> Minta Ringkasan AI
      </button>
    );
  }

  if (state === 'loading') {
    return (
      <div style={{ display:'flex', alignItems:'center', gap:8, marginTop:8, fontSize:'0.76rem', color:'#64748B' }}>
        <Loader2 size={14} className="spin" /> Meminta ringkasan ke AI...
      </div>
    );
  }

  if (state === 'error') {
    return (
      <div style={{ marginTop:8, padding:'8px 12px', background:'#FEF2F2', border:'1px solid #FECACA', borderRadius:7, fontSize:'0.76rem', color:'#991B1B' }}>
        Gagal: {errMsg}
        <button onClick={handleSummarize} style={{ marginLeft:10, cursor:'pointer', color:'#DC2626', background:'none', border:'none', fontWeight:700 }}>Coba lagi</button>
      </div>
    );
  }

  // done
  return (
    <div style={{ marginTop:10, background:'#F0FDF4', border:'1px solid #A7F3D0', borderRadius:9, padding:'12px 14px' }}>
      {/* Mandatory static disclaimer */}
      <div style={{ display:'flex', alignItems:'center', gap:6, marginBottom:8 }}>
        <Brain size={14} color='#065F46' />
        <span style={{ fontSize:'0.68rem', fontWeight:800, color:'#065F46', textTransform:'uppercase', letterSpacing:'0.4px' }}>
          {AI_DISCLAIMER}
        </span>
        <span style={{ fontSize:'0.65rem', color:'#6B7280', marginLeft:4 }}>
          ({result?.mode === 'gemini' ? 'Gemini AI' : 'Template fallback'})
        </span>
      </div>

      {/* Summary */}
      <p style={{ fontSize:'0.8rem', color:'#065F46', margin:'0 0 10px', lineHeight:1.6 }}>
        {result?.summary}
      </p>

      {/* Clarification questions */}
      {result?.questions?.length > 0 && (
        <div>
          <div style={{ display:'flex', alignItems:'center', gap:5, marginBottom:6, fontSize:'0.72rem', fontWeight:700, color:'#065F46' }}>
            <HelpCircle size={13} /> Pertanyaan klarifikasi untuk verifikator:
          </div>
          <ol style={{ margin:0, paddingLeft:18 }}>
            {result.questions.map((q, i) => (
              <li key={i} style={{ fontSize:'0.76rem', color:'#047857', marginBottom:4, lineHeight:1.5 }}>{q}</li>
            ))}
          </ol>
        </div>
      )}
    </div>
  );
}

// ─────────────────────────────────────────────
// A1 Anomaly signals panel (separate section)
// ─────────────────────────────────────────────
function A1SignalsPanel() {
  const [a1Data, setA1Data]   = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError]     = useState(null);
  const [expanded, setExpanded] = useState(false);
  const [summary, setSummary]   = useState(null);

  useEffect(() => {
    fetchA1Summary()
      .then(setSummary)
      .catch(() => {});
  }, []);

  const load = async () => {
    if (a1Data) { setExpanded(p => !p); return; }
    setLoading(true);
    setError(null);
    try {
      const d = await fetchA1Signals({ limit: 50 });
      setA1Data(d);
      setExpanded(true);
    } catch (e) {
      setError(e.message);
      setExpanded(true);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card" style={{ marginTop:20, padding:0, overflow:'hidden' }}>
      <button
        onClick={load}
        style={{ width:'100%', background:'none', border:'none', cursor:'pointer', padding:'14px 20px',
          display:'flex', justifyContent:'space-between', alignItems:'center',
          borderBottom: expanded ? '1px solid #E2E8F0' : 'none' }}
        aria-expanded={expanded}
        aria-label="Tampilkan sinyal anomali A1 dari model IsolationForest"
      >
        <div style={{ display:'flex', alignItems:'center', gap:8 }}>
          <Cpu size={18} color='#065F46' />
          <span style={{ fontSize:'0.92rem', fontWeight:700, color:'#1E293B' }}>
            Sinyal A1 — Deteksi Anomali (IsolationForest)
          </span>
          {summary && (
            <span style={{ fontSize:'0.7rem', padding:'1px 7px', borderRadius:9999,
              background:'#ECFDF5', color:'#065F46', fontWeight:700, border:'1px solid #A7F3D0' }}>
              {summary.total_a1_signals} sinyal · {summary.fktp_with_a1} FKTP
            </span>
          )}
          {/* Mandatory static label */}
          <span style={{ fontSize:'0.65rem', padding:'1px 7px', borderRadius:4,
            background:'#F0FDF4', color:'#047857', fontWeight:700, border:'1px solid #BBF7D0' }}>
            {ML_LABEL}
          </span>
        </div>
        {loading ? <Loader2 size={16} className="spin" color='#64748B' /> :
          expanded ? <ChevronUp size={18} color='#64748B' /> : <ChevronDown size={18} color='#64748B' />}
      </button>

      {expanded && (
        <div style={{ padding:20 }}>
          <div style={{ fontSize:'0.76rem', color:'#64748B', marginBottom:16, padding:'10px 14px',
            background:'#F0FDF4', border:'1px solid #BBF7D0', borderRadius:8, lineHeight:1.6 }}>
            <strong style={{ color:'#065F46' }}>Metodologi:</strong> Model IsolationForest (scikit-learn) dilatih secara
            tidak terawasi (<em>unsupervised</em>) pada fitur agregat per pasangan FKTP→FKRTL
            (volume, pangsa rujukan, rasio vs sejawat, proporsi alasan 'Lainnya', data usang, dll).
            Sinyal ini <strong>bukan keputusan</strong> — memerlukan verifikasi kontekstual peninjau manusia.
            Jalankan <code style={{ background:'#DCFCE7', padding:'0 4px', borderRadius:3 }}>python scripts/train_anomaly.py</code> untuk memperbarui.
          </div>

          {error && (
            <div style={{ padding:'10px 14px', background:'#FEF2F2', border:'1px solid #FECACA',
              borderRadius:8, color:'#991B1B', fontSize:'0.82rem' }}>
              {error}. Pastikan script train_anomaly.py sudah dijalankan.
            </div>
          )}

          {a1Data && a1Data.signals?.length === 0 && (
            <div style={{ textAlign:'center', color:'#94A3B8', padding:'20px 0', fontSize:'0.84rem' }}>
              Belum ada sinyal A1. Jalankan <code>python scripts/train_anomaly.py</code> terlebih dahulu.
            </div>
          )}

          {a1Data && a1Data.signals?.length > 0 && (
            <div style={{ display:'flex', flexDirection:'column', gap:12 }}>
              {a1Data.signals.map((sig, i) => (
                <A1SignalCard key={i} sig={sig} />
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function A1SignalCard({ sig }) {
  const ev = sig.evidence || {};
  return (
    <div style={{ background:'#F0FDF4', border:'1px solid #A7F3D0', borderRadius:10, padding:'14px 16px' }}>
      <div style={{ display:'flex', justifyContent:'space-between', alignItems:'flex-start', gap:8, flexWrap:'wrap', marginBottom:8 }}>
        <div style={{ display:'flex', alignItems:'center', gap:8, flexWrap:'wrap' }}>
          <SignalBadge code="A1" />
          <SeverityBadge severity="perlu_ditinjau" />
          {/* Mandatory static ML label */}
          <span style={{ fontSize:'0.65rem', padding:'1px 7px', borderRadius:4,
            background:'white', color:'#047857', fontWeight:700, border:'1px solid #A7F3D0' }}>
            {ML_LABEL}
          </span>
        </div>
        <div style={{ fontSize:'0.72rem', color:'#047857', fontWeight:600 }}>
          {sig.fktp_code} → {sig.hospital_code}
        </div>
      </div>

      <p style={{ fontSize:'0.78rem', color:'#065F46', margin:'0 0 10px', lineHeight:1.55 }}>
        {sig.description}
      </p>

      {/* Top features */}
      {sig.top_features?.length > 0 && (
        <div style={{ marginBottom:10 }}>
          <div style={{ fontSize:'0.72rem', fontWeight:700, color:'#065F46', marginBottom:5 }}>
            3 Fitur Paling Berkontribusi:
          </div>
          <ol style={{ margin:0, paddingLeft:18 }}>
            {sig.top_features.map((f, j) => (
              <li key={j} style={{ fontSize:'0.76rem', color:'#047857', marginBottom:3, lineHeight:1.5 }}>{f}</li>
            ))}
          </ol>
        </div>
      )}

      {/* Evidence chips */}
      <div style={{ display:'flex', gap:6, flexWrap:'wrap', marginBottom:8 }}>
        {[
          { k:'Volume', v:`${ev.volume} rujukan` },
          { k:'Pangsa', v:`${ev.share_pct}%` },
          { k:'Vs Sejawat', v:`${ev.share_vs_peer_ratio}×` },
          { k:"'Lainnya'", v:`${ev.lainnya_ratio_pct}%` },
          { k:'Skor Anomali', v:ev.anomaly_score?.toFixed(3) },
        ].map(({ k, v }) => v !== undefined && (
          <span key={k} style={{ fontSize:'0.68rem', padding:'2px 8px', borderRadius:4,
            background:'white', border:'1px solid #BBF7D0', color:'#065F46' }}>
            <strong>{k}:</strong> {v}
          </span>
        ))}
      </div>

      {/* AI Summarizer */}
      <AiSummaryPanel signal={sig} />
    </div>
  );
}

// ─────────────────────────────────────────────
// FKTP Detail Modal
// ─────────────────────────────────────────────
function FktpDetailModal({ fktpCode, onClose }) {
  const [detail, setDetail]   = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState(null);

  useEffect(() => {
    let mounted = true;
    setLoading(true);
    setError(null);
    fetchRiskFktpDetail(fktpCode)
      .then(d => { if (mounted) setDetail(d); })
      .catch(e => { if (mounted) setError(e.message); })
      .finally(() => { if (mounted) setLoading(false); });
    return () => { mounted = false; };
  }, [fktpCode]);

  useEffect(() => {
    const h = e => { if (e.key === 'Escape') onClose(); };
    window.addEventListener('keydown', h);
    return () => window.removeEventListener('keydown', h);
  }, [onClose]);

  return (
    <div className="modal-overlay" onClick={e => e.target === e.currentTarget && onClose()}
      role="dialog" aria-modal="true" aria-label={`Detail FKTP ${fktpCode}`}>
      <div className="modal-content" style={{ maxWidth:680, width:'100%', maxHeight:'90vh', overflowY:'auto' }}>

        {/* Header */}
        <div style={{ padding:'16px 20px', borderBottom:'1px solid #E2E8F0',
          display:'flex', justifyContent:'space-between', alignItems:'center',
          background:'#F8FAFC', position:'sticky', top:0, zIndex:1 }}>
          <div style={{ display:'flex', alignItems:'center', gap:8 }}>
            <FileSearch size={18} color="#0066B3" />
            <h3 style={{ margin:0, fontSize:'0.95rem', fontWeight:700, color:'#0F172A' }}>
              Detail Sinyal — {fktpCode}
            </h3>
          </div>
          <button onClick={onClose} aria-label="Tutup modal"
            style={{ background:'none', border:'none', cursor:'pointer', color:'#64748B', display:'flex', padding:4 }}>
            <X size={20} />
          </button>
        </div>

        {/* Body */}
        <div style={{ padding:20 }}>
          {loading && (
            <div style={{ display:'flex', alignItems:'center', gap:10, color:'#64748B', padding:'24px 0', justifyContent:'center' }}>
              <Loader2 size={20} className="spin" /><span>Memuat detail sinyal...</span>
            </div>
          )}
          {error && (
            <div style={{ background:'#FEF2F2', border:'1px solid #FECACA', borderRadius:8, padding:14, color:'#991B1B', fontSize:'0.82rem' }}>
              <strong>Gagal memuat detail:</strong> {error}
            </div>
          )}

          {!loading && !error && detail && (
            <div style={{ display:'flex', flexDirection:'column', gap:18 }}>
              {/* KPI row */}
              <div style={{ display:'grid', gridTemplateColumns:'repeat(3,1fr)', gap:10 }}>
                {[
                  { label:'Total Rujukan', val:detail.summary?.total_referrals, bg:'#F8FAFC', border:'#E2E8F0', color:'#1E293B' },
                  { label:'Perlu Ditinjau', val:detail.summary?.perlu_ditinjau_count, bg:'#FEF2F2', border:'#FECACA', color:'#DC2626' },
                  { label:'Informasi', val:detail.summary?.informasi_count, bg:'#E0F2FE', border:'#BAE6FD', color:'#0369A1' },
                ].map(({ label, val, bg, border, color }) => (
                  <div key={label} style={{ background:bg, border:`1px solid ${border}`, borderRadius:8, padding:'10px 14px' }}>
                    <div style={{ fontSize:'0.7rem', color, fontWeight:700, textTransform:'uppercase' }}>{label}</div>
                    <div style={{ fontSize:'1.4rem', fontWeight:800, color }}>{val??'—'}</div>
                  </div>
                ))}
              </div>

              {/* Active signal codes */}
              {detail.summary?.signal_codes?.length > 0 && (
                <div>
                  <div style={{ fontSize:'0.78rem', fontWeight:700, color:'#334155', marginBottom:6 }}>Jenis Sinyal Aktif</div>
                  <div style={{ display:'flex', gap:6, flexWrap:'wrap' }}>
                    {detail.summary.signal_codes.map(c => <SignalBadge key={c} code={c} />)}
                  </div>
                </div>
              )}

              {/* Alasan distribution */}
              {detail.summary?.kode_alasan_distribution && Object.keys(detail.summary.kode_alasan_distribution).length > 0 && (
                <div>
                  <div style={{ fontSize:'0.78rem', fontWeight:700, color:'#334155', marginBottom:8 }}>Distribusi Kode Alasan Rujukan</div>
                  <div style={{ display:'flex', flexDirection:'column', gap:6 }}>
                    {Object.entries(detail.summary.kode_alasan_distribution)
                      .sort(([,a],[,b]) => b - a)
                      .map(([code, count]) => {
                        const total = detail.summary.total_referrals || 1;
                        const pct = Math.round((count / total) * 100);
                        const isLainnya = code === 'LAINNYA';
                        return (
                          <div key={code}>
                            <div style={{ display:'flex', justifyContent:'space-between', fontSize:'0.78rem', marginBottom:3,
                              color:isLainnya?'#DC2626':'#334155', fontWeight:isLainnya?700:500 }}>
                              <span>{ALASAN_LABEL[code]||code}</span>
                              <span>{count} ({pct}%)</span>
                            </div>
                            <div className="progress-bar-bg">
                              <div className={`progress-bar-fill ${isLainnya?'red':pct>50?'yellow':'green'}`} style={{ width:`${pct}%` }} />
                            </div>
                          </div>
                        );
                      })}
                  </div>
                </div>
              )}

              {/* Signals with AI summarizer per signal */}
              {detail.signals?.length > 0 && (
                <div>
                  <div style={{ fontSize:'0.78rem', fontWeight:700, color:'#334155', marginBottom:8 }}>
                    Sinyal Terakhir ({detail.signals.length} sinyal)
                  </div>
                  <div style={{ display:'flex', flexDirection:'column', gap:10 }}>
                    {detail.signals.slice(0, 10).map((sig, i) => {
                      const m = SIGNAL_META[sig.signal_code] || {};
                      const isA1 = sig.signal_code === 'A1';
                      return (
                        <div key={i} style={{ background:m.bg||'#F8FAFC', border:`1px solid ${m.border||'#E2E8F0'}`, borderRadius:9, padding:'12px 14px' }}>
                          <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:4, gap:8, flexWrap:'wrap' }}>
                            <div style={{ display:'flex', gap:6, alignItems:'center', flexWrap:'wrap' }}>
                              <SignalBadge code={sig.signal_code} />
                              <SeverityBadge severity={sig.severity} />
                              {/* A1 gets mandatory ML label */}
                              {isA1 && (
                                <span style={{ fontSize:'0.65rem', padding:'1px 7px', borderRadius:4,
                                  background:'#F0FDF4', color:'#047857', fontWeight:700, border:'1px solid #BBF7D0' }}>
                                  {ML_LABEL}
                                </span>
                              )}
                            </div>
                            {sig.referral_code && (
                              <span style={{ fontSize:'0.68rem', color:'#94A3B8', fontFamily:'monospace' }}>{sig.referral_code}</span>
                            )}
                          </div>
                          <p style={{ fontSize:'0.78rem', color:'#334155', margin:0, lineHeight:1.5 }}>{sig.description}</p>
                          {/* A1 top features */}
                          {isA1 && sig.top_features?.length > 0 && (
                            <div style={{ marginTop:8 }}>
                              <div style={{ fontSize:'0.7rem', fontWeight:700, color:'#065F46', marginBottom:4 }}>Fitur utama:</div>
                              <ol style={{ margin:0, paddingLeft:16 }}>
                                {sig.top_features.map((f, j) => (
                                  <li key={j} style={{ fontSize:'0.74rem', color:'#047857', marginBottom:2 }}>{f}</li>
                                ))}
                              </ol>
                            </div>
                          )}
                          {/* AI summarizer button for every signal type */}
                          <AiSummaryPanel signal={sig} />
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {detail.signals?.length === 0 && (
                <div style={{ textAlign:'center', color:'#64748B', fontSize:'0.82rem', padding:'16px 0' }}>
                  Tidak ada sinyal individual yang tersimpan untuk FKTP ini dalam cuplikan terkini.
                </div>
              )}

              <div style={{ fontSize:'0.7rem', color:'#94A3B8', borderTop:'1px solid #E2E8F0', paddingTop:10, textAlign:'center' }}>
                {detail.data_classification}
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div style={{ padding:'12px 20px', borderTop:'1px solid #E2E8F0', background:'#F8FAFC', display:'flex', justifyContent:'flex-end' }}>
          <button className="btn btn-outline" onClick={onClose} style={{ fontSize:'0.82rem' }}>Tutup</button>
        </div>
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────
// Signal breakdown mini-cards
// ─────────────────────────────────────────────
function SignalBreakdownRow({ breakdown, a1Count }) {
  if (!breakdown || Object.keys(breakdown).length === 0) return null;
  const allCodes = ['R1', 'R2', 'R3', 'R5', 'A1'];
  const counts = { ...breakdown, A1: a1Count ?? 0 };
  return (
    <div style={{ display:'flex', gap:10, flexWrap:'wrap', marginTop:4 }}>
      {allCodes.map(code => {
        const count = counts[code] ?? 0;
        const m = SIGNAL_META[code];
        const Icon = m?.icon || Zap;
        return (
          <div key={code} style={{
            display:'flex', alignItems:'center', gap:8, padding:'8px 14px', borderRadius:8,
            background:count>0?m.bg:'#F8FAFC', border:`1px solid ${count>0?m.border:'#E2E8F0'}`, minWidth:130,
          }}>
            <Icon size={16} color={count>0?m.color:'#94A3B8'} />
            <div>
              <div style={{ fontSize:'0.68rem', fontWeight:700, color:count>0?m.color:'#94A3B8', textTransform:'uppercase', letterSpacing:'0.3px' }}>
                {code} — {m?.label}
                {code === 'A1' && <span style={{ display:'block', fontSize:'0.58rem', fontWeight:600, color:'#6B7280' }}>{ML_LABEL}</span>}
              </div>
              <div style={{ fontSize:'1.1rem', fontWeight:800, color:count>0?m.color:'#CBD5E1' }}>{count} sinyal</div>
            </div>
          </div>
        );
      })}
    </div>
  );
}

// ─────────────────────────────────────────────
// Data Quality Panel
// ─────────────────────────────────────────────
function DataQualityPanel({ quality, thresholds }) {
  const [expanded, setExpanded] = useState(false);
  if (!quality) return null;
  const items = [
    { label:'Cakupan Snapshot Kandidat', value:`${quality.with_candidate_snapshot_pct??0}%`, note:'Rujukan dengan cuplikan_kandidat terisi', color:quality.with_candidate_snapshot_pct>=80?'#059669':'#D97706' },
    { label:'Kode Alasan Terstruktur',   value:`${quality.with_structured_reason_pct??0}%`,   note:'Rujukan dengan kode_alasan valid',          color:quality.with_structured_reason_pct>=90?'#059669':'#D97706' },
    { label:'Keputusan Data Usang (R5)', value:`${quality.stale_data_decision_pct??0}%`,       note:`Data kapasitas > ${thresholds?.stale_data_minutes??720} menit`, color:quality.stale_data_decision_pct<=20?'#059669':'#DC2626' },
  ];
  return (
    <div className="card" style={{ padding:0, overflow:'hidden', marginTop:20 }}>
      <button onClick={() => setExpanded(p=>!p)}
        style={{ width:'100%', background:'none', border:'none', cursor:'pointer', padding:'14px 20px',
          display:'flex', justifyContent:'space-between', alignItems:'center',
          borderBottom:expanded?'1px solid #E2E8F0':'none' }}
        aria-expanded={expanded} aria-controls="dq-body">
        <div style={{ display:'flex', alignItems:'center', gap:8 }}>
          <Database size={18} color="#0066B3" />
          <span style={{ fontSize:'0.92rem', fontWeight:700, color:'#1E293B' }}>Panel Kualitas Data</span>
          <span style={{ fontSize:'0.7rem', padding:'1px 7px', borderRadius:9999, background:'#EFF6FF', color:'#1D4ED8', fontWeight:700, border:'1px solid #BFDBFE' }}>
            {quality.total_referrals_analyzed?.toLocaleString('id-ID')} rujukan
          </span>
        </div>
        {expanded ? <ChevronUp size={18} color='#64748B'/> : <ChevronDown size={18} color='#64748B'/>}
      </button>
      {expanded && (
        <div id="dq-body" style={{ padding:20 }}>
          <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fit,minmax(200px,1fr))', gap:12, marginBottom:20 }}>
            {items.map(item => (
              <div key={item.label} style={{ background:'#F8FAFC', border:'1px solid #E2E8F0', borderRadius:8, padding:'12px 16px' }}>
                <div style={{ fontSize:'0.72rem', color:'#64748B', fontWeight:600 }}>{item.label}</div>
                <div style={{ fontSize:'1.6rem', fontWeight:800, color:item.color }}>{item.value}</div>
                <div style={{ fontSize:'0.7rem', color:'#94A3B8', marginTop:2 }}>{item.note}</div>
              </div>
            ))}
          </div>
          {quality.kode_alasan_distribution && Object.keys(quality.kode_alasan_distribution).length > 0 && (
            <div>
              <div style={{ fontSize:'0.78rem', fontWeight:700, color:'#334155', marginBottom:10 }}>Distribusi Global Kode Alasan</div>
              <div style={{ display:'flex', flexDirection:'column', gap:7 }}>
                {Object.entries(quality.kode_alasan_distribution).sort(([,a],[,b])=>b-a).map(([code,count]) => {
                  const total = quality.total_referrals_analyzed||1;
                  const pct = Math.round((count/total)*100);
                  const isLainnya = code === 'LAINNYA';
                  return (
                    <div key={code}>
                      <div style={{ display:'flex', justifyContent:'space-between', fontSize:'0.78rem', marginBottom:3, color:isLainnya?'#DC2626':'#334155', fontWeight:isLainnya?700:500 }}>
                        <span>{ALASAN_LABEL[code]||code}</span><span>{count.toLocaleString('id-ID')} ({pct}%)</span>
                      </div>
                      <div className="progress-bar-bg"><div className={`progress-bar-fill ${isLainnya?'red':pct>60?'yellow':'green'}`} style={{ width:`${pct}%` }}/></div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
          <p style={{ fontSize:'0.72rem', color:'#94A3B8', marginTop:14, borderTop:'1px solid #F1F5F9', paddingTop:10 }}>{quality.snapshot_coverage_note}</p>
        </div>
      )}
    </div>
  );
}

// ─────────────────────────────────────────────
// Recent Signals List (R1-R5 with AI button)
// ─────────────────────────────────────────────
function RecentSignalsList({ signals }) {
  const [showAll, setShowAll]       = useState(false);
  const [filterCode, setFilterCode] = useState('');

  const filtered = filterCode ? signals.filter(s => s.signal_code === filterCode) : signals;
  const visible  = showAll ? filtered : filtered.slice(0, 8);

  return (
    <div className="card" style={{ marginTop:20, padding:0, overflow:'hidden' }}>
      <div style={{ padding:'14px 20px', borderBottom:'1px solid #E2E8F0', background:'#F8FAFC',
        display:'flex', justifyContent:'space-between', alignItems:'center', flexWrap:'wrap', gap:10 }}>
        <div style={{ display:'flex', alignItems:'center', gap:8 }}>
          <ListChecks size={18} color="#0066B3" />
          <span style={{ fontSize:'0.92rem', fontWeight:700, color:'#1E293B' }}>Sinyal Individual Terbaru</span>
          <span style={{ fontSize:'0.7rem', padding:'1px 7px', borderRadius:9999, background:'#EFF6FF', color:'#1D4ED8', fontWeight:700, border:'1px solid #BFDBFE' }}>
            {filtered.length} sinyal
          </span>
        </div>
        <div style={{ display:'flex', gap:6, flexWrap:'wrap' }}>
          {['','R1','R2','R3','R5'].map(code => (
            <button key={code} onClick={() => setFilterCode(code)} style={{
              fontSize:'0.72rem', fontWeight:700, padding:'3px 10px', borderRadius:9999, cursor:'pointer',
              border:`1px solid ${filterCode===code?(SIGNAL_META[code]?.border||'#CBD5E1'):'#E2E8F0'}`,
              background:filterCode===code?(SIGNAL_META[code]?.bg||'#EFF6FF'):'white',
              color:filterCode===code?(SIGNAL_META[code]?.color||'#1D4ED8'):'#64748B',
            }}>{code||'Semua'}</button>
          ))}
        </div>
      </div>

      {visible.length === 0 ? (
        <div style={{ padding:'28px 0', textAlign:'center', color:'#94A3B8', fontSize:'0.82rem' }}>
          Tidak ada sinyal yang cocok.
        </div>
      ) : (
        <div style={{ display:'flex', flexDirection:'column' }}>
          {visible.map((sig, i) => {
            const m = SIGNAL_META[sig.signal_code] || {};
            return (
              <div key={i} style={{ padding:'12px 20px', borderBottom:i<visible.length-1?'1px solid #F1F5F9':'none',
                display:'flex', gap:12, alignItems:'flex-start' }}>
                <div style={{ paddingTop:2, flexShrink:0 }}><SignalBadge code={sig.signal_code} /></div>
                <div style={{ flex:1, minWidth:0 }}>
                  <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', gap:8, marginBottom:4, flexWrap:'wrap' }}>
                    <span style={{ fontSize:'0.82rem', fontWeight:700, color:'#1E293B' }}>{sig.title}</span>
                    <div style={{ display:'flex', gap:6, alignItems:'center', flexWrap:'wrap' }}>
                      <SeverityBadge severity={sig.severity} />
                      {sig.fktp_code && (
                        <span style={{ fontSize:'0.68rem', color:'#64748B', background:'#F1F5F9', padding:'1px 6px', borderRadius:4 }}>
                          {sig.fktp_code}
                        </span>
                      )}
                    </div>
                  </div>
                  <p style={{ fontSize:'0.78rem', color:'#475569', margin:'0 0 0', lineHeight:1.55 }}>{sig.description}</p>
                  <AiSummaryPanel signal={sig} />
                </div>
              </div>
            );
          })}
        </div>
      )}

      {filtered.length > 8 && (
        <div style={{ padding:'10px 20px', borderTop:'1px solid #E2E8F0', textAlign:'center' }}>
          <button className="btn btn-outline" style={{ fontSize:'0.78rem' }} onClick={() => setShowAll(p=>!p)}>
            {showAll ? 'Tampilkan lebih sedikit' : `Tampilkan semua ${filtered.length} sinyal`}
            {showAll ? <ChevronUp size={14}/> : <ChevronDown size={14}/>}
          </button>
        </div>
      )}
    </div>
  );
}

// ─────────────────────────────────────────────
// Friction Log Audit Panel (Task 15)
// ─────────────────────────────────────────────
function FrictionLogAuditPanel() {
  const [data, setData]         = useState(null);
  const [loading, setLoading]   = useState(false);
  const [error, setError]       = useState(null);
  const [expanded, setExpanded] = useState(false);

  const load = async () => {
    if (data) { setExpanded(p => !p); return; }
    setLoading(true);
    setError(null);
    try {
      const d = await fetchFrictionLogs();
      setData(d);
      setExpanded(true);
    } catch (e) {
      setError(e.message);
      setExpanded(true);
    } finally {
      setLoading(false);
    }
  };

  const summary = data?.summary || {};

  return (
    <div className="card" style={{ marginTop: 20, padding: 0, overflow: 'hidden' }}>
      <button
        onClick={load}
        style={{
          width: '100%', background: 'none', border: 'none', cursor: 'pointer',
          padding: '14px 20px', display: 'flex', justifyContent: 'space-between',
          alignItems: 'center', borderBottom: expanded ? '1px solid #E2E8F0' : 'none',
        }}
        aria-expanded={expanded}
        aria-label="Tampilkan Audit Kepatuhan Safeguard (Friction Log)"
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <ShieldAlert size={18} color="#EA580C" />
          <span style={{ fontSize: '0.92rem', fontWeight: 700, color: '#1E293B' }}>
            Audit Kepatuhan Safeguard (Friction Log)
          </span>
          {data && (
            <span style={{
              fontSize: '0.7rem', padding: '1px 7px', borderRadius: 9999,
              background: summary.total_override_events > 0 ? '#FFF7ED' : '#F0FDF4',
              color: summary.total_override_events > 0 ? '#9A3412' : '#065F46',
              fontWeight: 700, border: `1px solid ${summary.total_override_events > 0 ? '#FED7AA' : '#A7F3D0'}`,
            }}>
              {summary.total_override_events ?? 0} override · {summary.fktp_with_overrides ?? 0} FKTP
            </span>
          )}
        </div>
        {loading
          ? <svg style={{ width: 16, height: 16, animation: 'spin 1s linear infinite' }} viewBox="0 0 24 24" fill="none" stroke="#64748B" strokeWidth="2"><circle cx="12" cy="12" r="10" strokeOpacity="0.25"/><path d="M12 2a10 10 0 0 1 10 10" strokeLinecap="round"/></svg>
          : expanded ? <ChevronUp size={18} color="#64748B" /> : <ChevronDown size={18} color="#64748B" />}
      </button>

      {expanded && (
        <div style={{ padding: 20 }}>
          {/* Methodology note */}
          <div style={{
            fontSize: '0.76rem', color: '#7C2D12', lineHeight: 1.6,
            padding: '10px 14px', background: '#FFF7ED',
            border: '1px solid #FED7AA', borderRadius: 8, marginBottom: 16,
          }}>
            <strong>Tentang panel ini:</strong> {data?.methodology_note || 'Memuat...'}
          </div>

          {error && (
            <div style={{ padding: '10px 14px', background: '#FEF2F2', border: '1px solid #FECACA', borderRadius: 8, color: '#991B1B', fontSize: '0.82rem', marginBottom: 12 }}>
              {error}
            </div>
          )}

          {/* Summary KPI cards */}
          {data && (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: 10, marginBottom: 16 }}>
              {[
                { label: 'Total Override Events', val: summary.total_override_events ?? 0, color: '#EA580C', bg: '#FFF7ED', border: '#FED7AA' },
                { label: 'FKTP dengan Override', val: summary.fktp_with_overrides ?? 0, color: '#D97706', bg: '#FFFBEB', border: '#FDE68A' },
                { label: 'FKTP Frekuensi Tinggi (≥20%)', val: summary.high_frequency_fktp_count ?? 0, color: '#DC2626', bg: '#FEF2F2', border: '#FECACA' },
              ].map(({ label, val, color, bg, border }) => (
                <div key={label} style={{ background: bg, border: `1px solid ${border}`, borderRadius: 8, padding: '10px 14px' }}>
                  <div style={{ fontSize: '0.7rem', color, fontWeight: 700, textTransform: 'uppercase' }}>{label}</div>
                  <div style={{ fontSize: '1.5rem', fontWeight: 800, color }}>{val}</div>
                </div>
              ))}
            </div>
          )}

          {/* Audit table */}
          {data?.rows?.length === 0 && (
            <div style={{ textAlign: 'center', color: '#94A3B8', padding: '20px 0', fontSize: '0.84rem' }}>
              Tidak ada data override yang memenuhi syarat tampil (small cell hiding aktif untuk ≤{data?.small_cell_hide_threshold ?? 5} rujukan).
            </div>
          )}

          {data?.rows?.length > 0 && (
            <>
              <div className="table-scroll-hint"><span>⇄</span> Geser untuk melihat semua kolom</div>
              <div className="table-responsive">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>FKTP</th>
                      <th>Total Rujukan</th>
                      <th style={{ color: '#EA580C' }}>Jumlah Override</th>
                      <th style={{ color: '#D97706' }}>% Override</th>
                      <th>Friction Log Terisi</th>
                      <th>RS yang Di-override</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.rows.map(row => {
                      const isHighFreq = row.override_pct >= 20;
                      return (
                        <tr key={row.fktp_code} style={{ background: isHighFreq ? '#FFFBFB' : 'white' }}>
                          <td>
                            <div style={{ fontWeight: 700, color: '#1E293B', fontSize: '0.88rem' }}>{row.fktp_name}</div>
                            <div style={{ fontSize: '0.7rem', color: '#64748B' }}>{row.fktp_code}</div>
                          </td>
                          <td><span style={{ fontWeight: 700 }}>{row.total_referrals}</span></td>
                          <td>
                            <span style={{ fontWeight: 800, color: '#EA580C', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                              <ShieldAlert size={13} /> {row.override_count}
                            </span>
                          </td>
                          <td>
                            <span style={{
                              fontWeight: 700, fontSize: '0.88rem',
                              color: isHighFreq ? '#DC2626' : row.override_pct >= 10 ? '#D97706' : '#334155',
                            }}>
                              {row.override_pct}%
                              {isHighFreq && <span style={{ marginLeft: 4, fontSize: '0.68rem', background: '#FEF2F2', padding: '1px 5px', borderRadius: 4, border: '1px solid #FECACA', color: '#DC2626' }}>Frekuensi Tinggi</span>}
                            </span>
                          </td>
                          <td>
                            <span style={{ color: row.friction_log_present_count === row.override_count ? '#059669' : '#D97706', fontWeight: 600, fontSize: '0.82rem' }}>
                              {row.friction_log_present_count}/{row.override_count}
                              {row.friction_log_present_count < row.override_count && (
                                <span style={{ fontSize: '0.68rem', color: '#D97706', marginLeft: 4 }}>⚠ tidak semua terisi</span>
                              )}
                            </span>
                          </td>
                          <td>
                            <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
                              {row.overridden_hospital_codes?.slice(0, 3).map(code => (
                                <span key={code} style={{ fontSize: '0.68rem', padding: '1px 6px', borderRadius: 4, background: '#FFF7ED', border: '1px solid #FED7AA', color: '#9A3412', fontWeight: 600 }}>
                                  {code}
                                </span>
                              ))}
                              {row.overridden_hospital_codes?.length > 3 && (
                                <span style={{ fontSize: '0.68rem', color: '#94A3B8' }}>+{row.overridden_hospital_codes.length - 3} lainnya</span>
                              )}
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </>
          )}

          <p style={{ fontSize: '0.7rem', color: '#94A3B8', marginTop: 14, borderTop: '1px solid #F1F5F9', paddingTop: 10 }}>
            {data?.data_classification} · Small Cell Hiding aktif (≤{data?.small_cell_hide_threshold ?? 5} rujukan disembunyikan)
          </p>
        </div>
      )}
    </div>
  );
}


// ─────────────────────────────────────────────
// Main Dashboard
// ─────────────────────────────────────────────
export default function Dashboard() {
  const [data, setData]           = useState(null);
  const [loading, setLoading]     = useState(false);
  const [error, setError]         = useState(null);
  const [lastFetched, setLastFetched] = useState(null);
  const [selectedFktp, setSelectedFktp] = useState(null);
  const [a1Summary, setA1Summary] = useState(null);

  // Task 11: NLP Search state
  const [nlpQuery, setNlpQuery]           = useState('');
  const [nlpLoading, setNlpLoading]       = useState(false);
  const [nlpError, setNlpError]           = useState('');
  const [activeFilters, setActiveFilters] = useState({}); // { signal_code, province, fktp_name, ... }
  const [nlpNote, setNlpNote]             = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [result, a1] = await Promise.allSettled([fetchRiskDashboard(), fetchA1Summary()]);
      if (result.status === 'fulfilled') { setData(result.value); setLastFetched(new Date()); }
      else throw result.reason;
      if (a1.status === 'fulfilled') setA1Summary(a1.value);
    } catch (e) {
      setError(e.message || 'Gagal memuat dashboard risiko');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const kpi       = data?.kpi || {};
  const breakdown = data?.signal_breakdown || {};
  const rows      = data?.fktp_signal_rows || [];
  const signals   = data?.recent_signals || [];
  const quality   = data?.data_quality;
  const thresholds= data?.thresholds;

  // Task 11: client-side filter applied on top of server data
  const filteredRows = rows.filter(row => {
    if (activeFilters.signal_code && !row.signal_codes?.includes(activeFilters.signal_code)) return false;
    if (activeFilters.severity) {
      if (activeFilters.severity === 'perlu_ditinjau' && row.perlu_ditinjau_count === 0) return false;
      if (activeFilters.severity === 'informasi' && row.informasi_count === 0) return false;
    }
    if (activeFilters.fktp_code && row.fktp_code !== activeFilters.fktp_code) return false;
    if (activeFilters.fktp_name && !row.fktp_name?.toLowerCase().includes(activeFilters.fktp_name.toLowerCase())) return false;
    return true;
  });

  const handleNlpSubmit = async (e) => {
    e?.preventDefault();
    const q = nlpQuery.trim();
    if (!q) return;
    setNlpLoading(true);
    setNlpError('');
    setNlpNote('');
    try {
      const res = await nlpDashboardQuery(q);
      setActiveFilters(res.filters || {});
      setNlpNote(res.note || '');
    } catch (err) {
      setNlpError(err.message || 'Gagal memproses kueri');
    } finally {
      setNlpLoading(false);
    }
  };

  const removeFilter = (key) => {
    setActiveFilters(prev => {
      const next = { ...prev };
      delete next[key];
      return next;
    });
  };

  const clearAllFilters = () => {
    setActiveFilters({});
    setNlpQuery('');
    setNlpNote('');
    setNlpError('');
  };

  return (
    <div>
      {/* Mandatory red DATA SINTETIS banner */}
      <div role="alert" aria-live="assertive" style={{
        background:'#DC2626', color:'white', padding:'10px 20px', borderRadius:8,
        display:'flex', alignItems:'center', gap:10, fontWeight:700, fontSize:'0.88rem',
        marginBottom:20, letterSpacing:'0.3px',
      }}>
        <ShieldAlert size={18} style={{ flexShrink:0 }}/>
        <span>⚠ DATA SINTETIS — Bukan data peserta JKN nyata. Dashboard ini hanya untuk demonstrasi prototipe Healthkathon 2026. Jangan gunakan untuk keputusan operasional.</span>
      </div>

      {/* Header */}
      <div className="section-header-row">
        <div>
          <h3 style={{ fontSize:'1.2rem', fontWeight:800, color:'#1E293B', display:'flex', alignItems:'center', gap:8, margin:0 }}>
            <BarChart3 size={22} color="#0066B3"/>Dashboard Sinyal Risiko Rujukan
          </h3>
          <p style={{ fontSize:'0.8rem', color:'#64748B', marginTop:4 }}>
            Peran: <strong>Verifikator BPJS Kesehatan</strong> — Pantau pola rujukan dan tinjau sinyal. Semua temuan bersifat informatif; tidak ada pemblokiran otomatis rujukan dokter.
          </p>
        </div>
        <div style={{ display:'flex', alignItems:'center', gap:10, flexWrap:'wrap' }}>
          {lastFetched && <span style={{ fontSize:'0.72rem', color:'#94A3B8' }}>Diperbarui: {lastFetched.toLocaleTimeString('id-ID')}</span>}
          <button className="btn btn-outline" onClick={load} disabled={loading} aria-label="Segarkan data">
            <RefreshCw size={15} style={{ animation:loading?'spin 1s linear infinite':'none' }}/>
            <span>{loading?'Memuat...':'Segarkan'}</span>
          </button>
        </div>
      </div>

      {/* Task 11: NLP Search Bar */}
      <form
        onSubmit={handleNlpSubmit}
        style={{
          background: 'white', border: '1px solid #E2E8F0', borderRadius: 10,
          padding: '14px 16px', marginBottom: 16,
          display: 'flex', flexDirection: 'column', gap: 10,
        }}
        aria-label="Pencarian natural language dashboard"
      >
        <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
          <div style={{ position: 'relative', flex: '1 1 280px', minWidth: 200 }}>
            <span style={{ position: 'absolute', left: 10, top: '50%', transform: 'translateY(-50%)', pointerEvents: 'none', fontSize: '1rem' }}>🔍</span>
            <input
              type="text"
              value={nlpQuery}
              onChange={e => setNlpQuery(e.target.value)}
              placeholder='Cari sinyal dengan bahasa alami, contoh: "sinyal R3 di Kudus" atau "perlu ditinjau dari Puskesmas Jati"'
              maxLength={300}
              aria-label="Kueri pencarian sinyal"
              style={{
                width: '100%', boxSizing: 'border-box',
                paddingLeft: 34, paddingRight: 10, paddingTop: 8, paddingBottom: 8,
                fontSize: '0.84rem', border: '1px solid #CBD5E1', borderRadius: 7,
                outline: 'none', fontFamily: 'inherit',
              }}
              onFocus={e => { e.target.style.borderColor = '#0066B3'; e.target.style.boxShadow = '0 0 0 3px rgba(0,102,179,0.12)'; }}
              onBlur={e => { e.target.style.borderColor = '#CBD5E1'; e.target.style.boxShadow = 'none'; }}
            />
          </div>
          <button
            type="submit"
            className="btn btn-primary"
            disabled={nlpLoading || !nlpQuery.trim()}
            style={{ fontSize: '0.82rem', padding: '7px 16px', flexShrink: 0 }}
            aria-label="Terapkan filter dari kueri"
          >
            {nlpLoading
              ? <><svg style={{ width:14, height:14, animation:'spin 1s linear infinite', marginRight:5 }} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10" strokeOpacity="0.25"/><path d="M12 2a10 10 0 0 1 10 10" strokeLinecap="round"/></svg>Memproses...</>
              : '🔍 Terapkan Filter AI'}
          </button>
          {Object.keys(activeFilters).length > 0 && (
            <button
              type="button"
              className="btn btn-outline"
              onClick={clearAllFilters}
              style={{ fontSize: '0.78rem', padding: '6px 12px', flexShrink: 0 }}
              aria-label="Hapus semua filter"
            >
              ✕ Hapus Filter
            </button>
          )}
        </div>

        {/* NLP error */}
        {nlpError && (
          <div style={{ fontSize: '0.78rem', color: '#DC2626', background: '#FEF2F2', border: '1px solid #FECACA', borderRadius: 6, padding: '6px 10px' }}
            role="alert">
            {nlpError}
          </div>
        )}

        {/* Active filter chips */}
        {Object.keys(activeFilters).length > 0 && (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, alignItems: 'center' }}>
            <span style={{ fontSize: '0.72rem', color: '#64748B', fontWeight: 600 }}>Filter aktif:</span>
            {Object.entries(activeFilters).map(([key, value]) => {
              const chipLabel = {
                signal_code: `Sinyal: ${value}`,
                province: `Provinsi: ${value}`,
                fktp_code: `Kode FKTP: ${value}`,
                fktp_name: `FKTP: ${value}`,
                severity: `Tingkat: ${value === 'perlu_ditinjau' ? 'Perlu Ditinjau' : 'Informasi'}`,
                hospital_code: `RS: ${value}`,
              }[key] || `${key}: ${value}`;
              return (
                <span
                  key={key}
                  style={{
                    display: 'inline-flex', alignItems: 'center', gap: 5,
                    padding: '3px 9px', borderRadius: 9999, fontSize: '0.74rem', fontWeight: 700,
                    background: '#EFF6FF', color: '#0066B3', border: '1px solid #BFDBFE',
                    cursor: 'default',
                  }}
                >
                  {chipLabel}
                  <button
                    type="button"
                    onClick={() => removeFilter(key)}
                    aria-label={`Hapus filter ${chipLabel}`}
                    style={{
                      background: 'none', border: 'none', cursor: 'pointer',
                      color: '#0066B3', padding: '0 2px', lineHeight: 1,
                      fontSize: '0.82rem', display: 'flex', alignItems: 'center',
                    }}
                  >✕</button>
                </span>
              );
            })}
            <span style={{ fontSize: '0.7rem', color: '#94A3B8' }}>
              {filteredRows.length} dari {rows.length} FKTP ditampilkan
            </span>
          </div>
        )}

        {/* NLP note / hint */}
        {nlpNote && !nlpError && (
          <p style={{ margin: 0, fontSize: '0.72rem', color: '#64748B', fontStyle: 'italic' }}>
            💡 {nlpNote}
          </p>
        )}

        <p style={{ margin: 0, fontSize: '0.68rem', color: '#94A3B8', lineHeight: 1.4 }}>
          Filter AI dihasilkan oleh LLM — verifikasi sebelum mengambil keputusan.
          Jangan masukkan nama pasien, NIK, atau nomor BPJS.
        </p>
      </form>

      {/* Error */}
      {error && !loading && (
        <div style={{ background:'#FEF2F2', border:'1px solid #FECACA', borderRadius:10, padding:'14px 18px',
          color:'#991B1B', fontSize:'0.84rem', display:'flex', alignItems:'center', gap:10, marginBottom:20 }} role="alert">
          <AlertTriangle size={18} style={{ flexShrink:0 }}/>
          <div>
            <strong>Gagal memuat data:</strong> {error}<br/>
            <span style={{ fontSize:'0.76rem', color:'#B91C1C' }}>
              Pastikan backend aktif dan data sintetis telah di-generate.
            </span>
          </div>
          <button className="btn btn-outline" style={{ marginLeft:'auto', fontSize:'0.78rem', flexShrink:0 }} onClick={load}>Coba Lagi</button>
        </div>
      )}

      {/* Loading skeleton */}
      {loading && !data && (
        <div style={{ display:'flex', alignItems:'center', justifyContent:'center', gap:12, padding:'48px 0', color:'#64748B' }}>
          <Loader2 size={24} style={{ animation:'spin 1s linear infinite' }}/>
          <span>Menghitung sinyal risiko...</span>
        </div>
      )}

      {data && (
        <>
          {/* KPI Cards */}
          <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fit,minmax(180px,1fr))', gap:14, marginBottom:20 }}>
            <KpiCard label="Total Rujukan Dianalisis" value={kpi.total_referrals?.toLocaleString('id-ID')} icon={FileSearch} color="#0066B3" bg="#EFF6FF" border="#BFDBFE" subLabel={`${kpi.fktp_analyzed} FKTP`}/>
            <KpiCard label="Sinyal Perlu Ditinjau"    value={kpi.perlu_ditinjau_count?.toLocaleString('id-ID')} icon={ShieldAlert} color="#DC2626" bg="#FEF2F2" border="#FECACA" subLabel="Memerlukan tinjauan"/>
            <KpiCard label="Sinyal Informasi"         value={kpi.informasi_count?.toLocaleString('id-ID')} icon={Info} color="#0369A1" bg="#E0F2FE" border="#BAE6FD" subLabel="Catatan kualitas data"/>
            <KpiCard label="Sinyal A1 (IsolationForest)" value={a1Summary?.total_a1_signals ?? '—'} icon={Cpu} color="#065F46" bg="#ECFDF5" border="#A7F3D0" subLabel={ML_LABEL}/>
            <KpiCard label="FKTP dengan Sinyal"       value={kpi.fktp_with_signals?.toLocaleString('id-ID')} icon={Activity} color="#7C3AED" bg="#F5F3FF" border="#DDD6FE" subLabel={`dari ${kpi.fktp_analyzed} FKTP`}/>
          </div>

          {/* Signal breakdown */}
          <div className="card" style={{ marginBottom:20 }}>
            <div style={{ display:'flex', alignItems:'center', gap:8, marginBottom:12 }}>
              <BarChart3 size={18} color="#0066B3"/>
              <span style={{ fontSize:'0.9rem', fontWeight:700, color:'#1E293B' }}>Rincian per Jenis Sinyal</span>
            </div>
            <SignalBreakdownRow breakdown={breakdown} a1Count={a1Summary?.total_a1_signals}/>
          </div>

          {/* Per-FKTP signal table */}
          <div className="card" style={{ padding:0, overflow:'hidden', marginBottom:4 }}>
            <div style={{ padding:'14px 20px', borderBottom:'1px solid #E2E8F0', background:'#F8FAFC',
              display:'flex', justifyContent:'space-between', alignItems:'center', flexWrap:'wrap', gap:8 }}>
              <div>
                <h4 style={{ margin:0, fontSize:'0.92rem', fontWeight:700, color:'#1E293B' }}>Sinyal per FKTP Perujuk</h4>
                <p style={{ margin:'3px 0 0', fontSize:'0.72rem', color:'#64748B' }}>
                  Baris ≤5 rujukan disembunyikan (Small Cell Hiding). Klik baris untuk detail + Ringkasan AI.
                </p>
              </div>
              <span style={{ fontSize:'0.7rem', fontWeight:700, padding:'3px 9px', borderRadius:4, background:'#FFFBEB', color:'#92400E', border:'1px solid #FDE68A' }}>DATA SINTETIS</span>
            </div>

            {rows.length === 0 ? (
              <div style={{ padding:'32px 0', textAlign:'center', color:'#94A3B8', fontSize:'0.84rem' }}>
                <Database size={28} style={{ margin:'0 auto 10px', display:'block', opacity:0.4 }}/>
                Tidak ada data FKTP. Pastikan data sintetis telah di-generate.
              </div>
            ) : filteredRows.length === 0 ? (
              <div style={{ padding:'28px 0', textAlign:'center', color:'#94A3B8', fontSize:'0.84rem' }}>
                Tidak ada FKTP yang cocok dengan filter aktif.
                <button type="button" onClick={clearAllFilters}
                  style={{ display:'block', margin:'10px auto 0', color:'#0066B3', background:'none', border:'none', cursor:'pointer', fontWeight:600, fontSize:'0.8rem' }}>
                  Hapus semua filter
                </button>
              </div>
            ) : (
              <>
                <div className="table-scroll-hint"><span>⇄</span> Geser tabel untuk melihat semua kolom</div>
                <div className="table-responsive">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>FKTP</th><th>Total Rujukan</th>
                        <th style={{ color:'#DC2626' }}>Perlu Ditinjau</th>
                        <th style={{ color:'#0369A1' }}>Informasi</th>
                        <th>Sinyal Aktif</th><th>Alasan Terbanyak</th><th>Aksi</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredRows.map(row => {
                        const topAlasan = row.kode_alasan_distribution
                          ? Object.entries(row.kode_alasan_distribution).sort(([,a],[,b])=>b-a)[0] : null;
                        const hasIssues = row.perlu_ditinjau_count > 0;
                        return (
                          <tr key={row.fktp_code} style={{ background:hasIssues?'#FFFBFB':'white', cursor:'pointer' }}
                            onClick={() => setSelectedFktp(row.fktp_code)}>
                            <td>
                              <div style={{ fontWeight:700, color:'#1E293B', fontSize:'0.88rem' }}>{row.fktp_name}</div>
                              <div style={{ fontSize:'0.7rem', color:'#64748B' }}>{row.fktp_code}</div>
                            </td>
                            <td><span style={{ fontWeight:700, fontSize:'1rem', color:'#1E293B' }}>{row.total_referrals.toLocaleString('id-ID')}</span></td>
                            <td>{row.perlu_ditinjau_count>0
                              ? <span style={{ fontWeight:800, color:'#DC2626', display:'inline-flex', alignItems:'center', gap:4 }}><ShieldAlert size={14}/>{row.perlu_ditinjau_count}</span>
                              : <span style={{ color:'#94A3B8', fontSize:'0.82rem' }}>—</span>}
                            </td>
                            <td>{row.informasi_count>0
                              ? <span style={{ fontWeight:700, color:'#0369A1', display:'inline-flex', alignItems:'center', gap:4 }}><Info size={14}/>{row.informasi_count}</span>
                              : <span style={{ color:'#94A3B8', fontSize:'0.82rem' }}>—</span>}
                            </td>
                            <td><div style={{ display:'flex', gap:4, flexWrap:'wrap' }}>
                              {row.signal_codes?.length>0
                                ? row.signal_codes.map(c => <SignalBadge key={c} code={c}/>)
                                : <span style={{ fontSize:'0.72rem', color:'#059669', display:'inline-flex', alignItems:'center', gap:4 }}><CheckCircle2 size={13}/>Tidak ada sinyal</span>}
                            </div></td>
                            <td>{topAlasan
                              ? <span style={{ fontSize:'0.74rem', color:topAlasan[0]==='LAINNYA'?'#DC2626':'#334155', fontWeight:topAlasan[0]==='LAINNYA'?700:500 }}>
                                  {ALASAN_LABEL[topAlasan[0]]||topAlasan[0]} <span style={{ color:'#94A3B8', marginLeft:4 }}>({topAlasan[1]})</span>
                                </span>
                              : <span style={{ color:'#94A3B8', fontSize:'0.74rem' }}>—</span>}
                            </td>
                            <td>
                              <button className="btn btn-outline" style={{ fontSize:'0.72rem', padding:'5px 10px' }}
                                onClick={e => { e.stopPropagation(); setSelectedFktp(row.fktp_code); }}
                                aria-label={`Detail sinyal FKTP ${row.fktp_code}`}>
                                <Eye size={13}/>Detail
                              </button>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </>
            )}
            {kpi.hidden_rows_small_cell>0 && (
              <div style={{ padding:'10px 20px', borderTop:'1px solid #E2E8F0', background:'#FAFAFA', fontSize:'0.72rem', color:'#64748B', display:'flex', alignItems:'center', gap:6 }}>
                <Info size={13}/>
                <span><strong>{kpi.hidden_rows_small_cell} baris FKTP</strong> disembunyikan — rujukan ≤ {thresholds?.small_cell_hide_threshold??5} (Small Cell Hiding).</span>
              </div>
            )}
          </div>

          {/* Data quality panel */}
          <DataQualityPanel quality={quality} thresholds={thresholds}/>

          {/* Recent R1-R5 signals with AI button */}
          {signals.length>0 && <RecentSignalsList signals={signals}/>}

          {/* A1 anomaly signals panel (Task 9) */}
          <A1SignalsPanel/>

          {/* Friction Log Audit Panel (Task 15) */}
          <FrictionLogAuditPanel/>

          {/* Footer */}
          <div style={{ marginTop:20, padding:'12px 16px', background:'#F8FAFC', borderRadius:8, border:'1px solid #E2E8F0', fontSize:'0.72rem', color:'#64748B', display:'flex', flexWrap:'wrap', gap:16, justifyContent:'space-between', alignItems:'center' }}>
            <span>
              <strong>Engine:</strong> {data.engine_version} · <strong>R5 threshold:</strong> {thresholds?.stale_data_minutes} menit · <strong>R3 threshold:</strong> {thresholds?.r3_concentration_pct}% · <strong>A1:</strong> IsolationForest unsupervised
            </span>
            <span style={{ fontWeight:700, color:'#DC2626' }}>{data.data_classification}</span>
          </div>
        </>
      )}

      {/* FKTP detail modal */}
      {selectedFktp && <FktpDetailModal fktpCode={selectedFktp} onClose={() => setSelectedFktp(null)}/>}

      <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}.spin{animation:spin 1s linear infinite}`}</style>
    </div>
  );
}
