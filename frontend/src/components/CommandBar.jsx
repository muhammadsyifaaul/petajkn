import React, { useState, useEffect, useRef } from 'react';
import { 
  Search, 
  Stethoscope, 
  Ticket, 
  CheckSquare, 
  BarChart3, 
  MapPin, 
  Layers, 
  Building2, 
  CircleHelp, 
  Activity, 
  ArrowRight, 
  X, 
  RotateCcw,
  Sparkles,
  Command,
  Heart,
  Baby,
  Eye,
  Scissors,
  Brain,
  Wind
} from 'lucide-react';

export default function CommandBar({
  isOpen,
  onClose,
  activeTab,
  onNavigateTab,
  onApplyFilter,
  onOpenGuide,
  onOpenHealth,
  onOpenTour
}) {
  const [query, setQuery] = useState('');
  const [selectedIndex, setSelectedIndex] = useState(0);
  const inputRef = useRef(null);
  const listRef = useRef(null);
  const triggerElementRef = useRef(null);

  // Command palette catalog (deterministic, transparent, no PII, no external AI calls)
  const COMMAND_ITEMS = [
    // 1. Navigation Commands
    {
      id: 'nav-doctor',
      category: 'Navigasi Modul',
      title: 'Portal Rujukan FKTP',
      subtitle: 'Buka ruang kerja penelusuran faskes rujukan & perutean DWS',
      icon: Stethoscope,
      badge: 'Modul Utama',
      keywords: ['portal', 'fktp', 'rujukan', 'dokter', 'perujuk', 'dws', 'utama'],
      action: () => {
        onNavigateTab('doctor');
        onClose();
      }
    },
    {
      id: 'nav-ticket',
      category: 'Navigasi Modul',
      title: 'Tiket Pasien (E-Boarding Pass)',
      subtitle: 'Lihat status tiket digital, QR token sekali pakai & masa berlaku TTL',
      icon: Ticket,
      badge: 'Pasien',
      keywords: ['tiket', 'boarding pass', 'qr', 'pasien', 'token', 'ttl'],
      action: () => {
        onNavigateTab('ticket');
        onClose();
      }
    },
    {
      id: 'nav-admission',
      category: 'Navigasi Modul',
      title: 'Kiosk Admisi RS',
      subtitle: 'Simulasi validasi check-in mandiri di rumah sakit rujukan',
      icon: CheckSquare,
      badge: 'Admisi RS',
      keywords: ['kiosk', 'admisi', 'check-in', 'checkin', 'mandiri', 'rs'],
      action: () => {
        onNavigateTab('admission');
        onClose();
      }
    },
    {
      id: 'nav-capacity',
      category: 'Navigasi Modul',
      title: 'Monitoring Kapasitas & BOR',
      subtitle: 'Pantau keterisian tempat tidur total RS & log audit reservasi',
      icon: BarChart3,
      badge: 'Monitoring',
      keywords: ['kapasitas', 'bor', 'tempat tidur', 'bed', 'audit', 'monitoring'],
      action: () => {
        onNavigateTab('capacity');
        onClose();
      }
    },
    {
      id: 'nav-guide',
      category: 'Bantuan & Status',
      title: 'Panduan Terpadu & FAQ Sistem (23 Butir)',
      subtitle: 'Pelajari aturan DWS, safeguard overcapacity & etika klinis',
      icon: CircleHelp,
      badge: 'FAQ',
      keywords: ['panduan', 'faq', 'bantuan', 'aturan', 'pedoman', 'dws', 'safeguard'],
      action: () => {
        onNavigateTab('doctor');
        if (onOpenGuide) onOpenGuide();
        window.dispatchEvent(new CustomEvent('peta-jkn:open-guide'));
        if (onApplyFilter) {
          onApplyFilter({
            type: 'open_guide',
            label: 'Panduan Terpadu & FAQ Sistem',
            openGuide: true
          });
        }
        onClose();
      }
    },
    {
      id: 'nav-health',
      category: 'Bantuan & Status',
      title: 'Diagnosa Status Kesehatan Sistem',
      subtitle: 'Periksa koneksi MongoDB, Google Maps Platform & FastAPI',
      icon: Activity,
      badge: 'Diagnosa',
      keywords: ['health', 'kesehatan sistem', 'status', 'diagnosa', 'mongodb', 'maps', 'api'],
      action: () => {
        if (onOpenHealth) onOpenHealth();
        window.dispatchEvent(new CustomEvent('peta-jkn:open-health'));
        onClose();
      }
    },
    {
      id: 'nav-tour',
      category: 'Bantuan & Status',
      title: 'Mulai Tur Terpandu Sistem',
      subtitle: 'Ikuti panduan interaktif lintas modul PETA-JKN',
      icon: Sparkles,
      badge: 'Tur',
      keywords: ['tur', 'tour', 'panduan interaktif', 'walkthrough'],
      action: () => {
        if (onOpenTour) onOpenTour();
        onClose();
      }
    },

    // 2. Clinical Service / Poliklinik Filters (Non-transactional, populates form for user review)
    {
      id: 'filter-poli-jantung',
      category: 'Filter Layanan Spesialis',
      title: 'Poli Jantung & Pembuluh Darah (Sp.JP)',
      subtitle: 'Atur filter layanan poli jantung pada formulir rujukan',
      icon: Heart,
      badge: 'Sp.JP',
      keywords: ['jantung', 'kardio', 'spjp', 'cardio', 'dws', 'layanan jantung'],
      action: () => {
        onNavigateTab('doctor');
        onApplyFilter({
          type: 'service',
          value: 'POLI_JANTUNG',
          label: 'Poli Jantung & Pembuluh Darah (Sp.JP)',
          serviceCode: 'POLI_JANTUNG'
        });
        onClose();
      }
    },
    {
      id: 'filter-poli-dalam',
      category: 'Filter Layanan Spesialis',
      title: 'Poli Penyakit Dalam (Sp.PD)',
      subtitle: 'Atur filter layanan poli penyakit dalam pada formulir rujukan',
      icon: Stethoscope,
      badge: 'Sp.PD',
      keywords: ['penyakit dalam', 'interna', 'sppd', 'dalam', 'layanan penyakit dalam'],
      action: () => {
        onNavigateTab('doctor');
        onApplyFilter({
          type: 'service',
          value: 'POLI_PENYAKIT_DALAM',
          label: 'Poli Penyakit Dalam (Sp.PD)',
          serviceCode: 'POLI_PENYAKIT_DALAM'
        });
        onClose();
      }
    },
    {
      id: 'filter-poli-anak',
      category: 'Filter Layanan Spesialis',
      title: 'Poli Anak / Pediatri (Sp.A)',
      subtitle: 'Atur filter layanan poli anak pada formulir rujukan',
      icon: Baby,
      badge: 'Sp.A',
      keywords: ['anak', 'pediatri', 'spa', 'layanan anak'],
      action: () => {
        onNavigateTab('doctor');
        onApplyFilter({
          type: 'service',
          value: 'POLI_ANAK',
          label: 'Poli Anak / Pediatri (Sp.A)',
          serviceCode: 'POLI_ANAK'
        });
        onClose();
      }
    },
    {
      id: 'filter-poli-bedah',
      category: 'Filter Layanan Spesialis',
      title: 'Poli Bedah Umum (Sp.B)',
      subtitle: 'Atur filter layanan poli bedah pada formulir rujukan',
      icon: Scissors,
      badge: 'Sp.B',
      keywords: ['bedah', 'operasi', 'spb', 'layanan bedah'],
      action: () => {
        onNavigateTab('doctor');
        onApplyFilter({
          type: 'service',
          value: 'POLI_BEDAH',
          label: 'Poli Bedah Umum (Sp.B)',
          serviceCode: 'POLI_BEDAH'
        });
        onClose();
      }
    },
    {
      id: 'filter-poli-mata',
      category: 'Filter Layanan Spesialis',
      title: 'Poli Mata (Sp.M)',
      subtitle: 'Atur filter layanan poli mata pada formulir rujukan',
      icon: Eye,
      badge: 'Sp.M',
      keywords: ['mata', 'oftalmologi', 'spm', 'layanan mata'],
      action: () => {
        onNavigateTab('doctor');
        onApplyFilter({
          type: 'service',
          value: 'POLI_MATA',
          label: 'Poli Mata (Sp.M)',
          serviceCode: 'POLI_MATA'
        });
        onClose();
      }
    },
    {
      id: 'filter-poli-paru',
      category: 'Filter Layanan Spesialis',
      title: 'Poli Paru / Pulmonologi (Sp.P)',
      subtitle: 'Atur filter layanan poli paru pada formulir rujukan',
      icon: Wind,
      badge: 'Sp.P',
      keywords: ['paru', 'pulmono', 'spp', 'layanan paru'],
      action: () => {
        onNavigateTab('doctor');
        onApplyFilter({
          type: 'service',
          value: 'POLI_PARU',
          label: 'Poli Paru / Pulmonologi (Sp.P)',
          serviceCode: 'POLI_PARU'
        });
        onClose();
      }
    },
    {
      id: 'filter-poli-saraf',
      category: 'Filter Layanan Spesialis',
      title: 'Poli Saraf / Neurologi (Sp.N)',
      subtitle: 'Atur filter layanan poli saraf pada formulir rujukan',
      icon: Brain,
      badge: 'Sp.N',
      keywords: ['saraf', 'neurologi', 'spn', 'layanan saraf'],
      action: () => {
        onNavigateTab('doctor');
        onApplyFilter({
          type: 'service',
          value: 'POLI_SARAF',
          label: 'Poli Saraf / Neurologi (Sp.N)',
          serviceCode: 'POLI_SARAF'
        });
        onClose();
      }
    },

    // 3. Referral Type Filters
    {
      id: 'type-rawat-jalan',
      category: 'Jenis Rujukan',
      title: 'Jenis Rujukan: Rawat Jalan (Terjadwal)',
      subtitle: 'Formula DWS: 35% Kuota Poli + 35% ETA + 30% BOR Bed RS',
      icon: Layers,
      badge: 'Formula 35/35/30',
      keywords: ['rawat jalan', 'jalan', 'ambulatory', 'terjadwal'],
      action: () => {
        onNavigateTab('doctor');
        onApplyFilter({
          type: 'referral_type',
          value: 'RAWAT_JALAN',
          label: 'Rawat Jalan (Terjadwal)',
          referralType: 'RAWAT_JALAN'
        });
        onClose();
      }
    },
    {
      id: 'type-rawat-inap',
      category: 'Jenis Rujukan',
      title: 'Jenis Rujukan: Rawat Inap (Kapasitas Tempat Tidur)',
      subtitle: 'Formula DWS: 60% BOR Bed RS + 40% ETA (Kuota Poli: 0%)',
      icon: Building2,
      badge: 'Formula 60/40',
      keywords: ['rawat inap', 'inap', 'kamar', 'tempat tidur', 'bed'],
      action: () => {
        onNavigateTab('doctor');
        onApplyFilter({
          type: 'referral_type',
          value: 'RAWAT_INAP',
          label: 'Rawat Inap (Kapasitas Tempat Tidur)',
          referralType: 'RAWAT_INAP'
        });
        onClose();
      }
    },
    {
      id: 'type-gawat-darurat',
      category: 'Jenis Rujukan',
      title: 'Jenis Rujukan: Gawat Darurat (Alur Triase IGD)',
      subtitle: 'Formula DWS: 70% Waktu Tempuh ETA + 30% BOR (Kuota Poli: 0%)',
      icon: MapPin,
      badge: 'Formula 70/30',
      keywords: ['gawat darurat', 'darurat', 'igd', 'emergency', 'triase'],
      action: () => {
        onNavigateTab('doctor');
        onApplyFilter({
          type: 'referral_type',
          value: 'GAWAT_DARURAT',
          label: 'Gawat Darurat (Alur Triase IGD)',
          referralType: 'GAWAT_DARURAT'
        });
        onClose();
      }
    },

    // 4. Spatial Workspace View Modes
    {
      id: 'view-both',
      category: 'Tampilan Ruang Kerja',
      title: 'Tampilan: Peta & Daftar Kandidat (Berdampingan)',
      subtitle: 'Tampilkan visualisasi rute spasial dan kartu penilaian kandidat',
      icon: Layers,
      badge: 'Default',
      keywords: ['peta dan daftar', 'split', 'berdampingan', 'tampilan peta'],
      action: () => {
        onNavigateTab('doctor');
        onApplyFilter({
          type: 'view_mode',
          value: 'both',
          label: 'Peta & Daftar Kandidat',
          viewMode: 'both'
        });
        onClose();
      }
    },
    {
      id: 'view-list',
      category: 'Tampilan Ruang Kerja',
      title: 'Tampilan: Hanya Daftar Rumah Sakit',
      subtitle: 'Fokuskan pandangan pada kartu rincian kandidat rekomendasi',
      icon: Building2,
      badge: 'Fokus Daftar',
      keywords: ['hanya daftar', 'list only', 'tabel rs'],
      action: () => {
        onNavigateTab('doctor');
        onApplyFilter({
          type: 'view_mode',
          value: 'list',
          label: 'Hanya Daftar Rumah Sakit',
          viewMode: 'list'
        });
        onClose();
      }
    },
    {
      id: 'view-map',
      category: 'Tampilan Ruang Kerja',
      title: 'Tampilan: Hanya Peta Geospasial',
      subtitle: 'Perluas peta Google Maps untuk penelaahan sebaran fasilitas rujukan',
      icon: MapPin,
      badge: 'Fokus Peta',
      keywords: ['hanya peta', 'map only', 'full map', 'perluas peta'],
      action: () => {
        onNavigateTab('doctor');
        onApplyFilter({
          type: 'view_mode',
          value: 'map',
          label: 'Hanya Peta Geospasial',
          viewMode: 'map'
        });
        onClose();
      }
    },
    {
      id: 'action-reset-kudus',
      category: 'Tindakan Skenario',
      title: 'Muat Ulang Skenario Demo Kudus',
      subtitle: 'Kembalikan parameter rujukan ke FKTP Puskesmas Kudus & data simulasi',
      icon: RotateCcw,
      badge: 'Reset',
      keywords: ['reset kudus', 'skenario kudus', 'default demo', 'puskesmas kudus'],
      action: () => {
        onNavigateTab('doctor');
        onApplyFilter({
          type: 'scenario_reset',
          label: 'Muat Ulang Skenario Demo Kudus',
          resetToKudus: true
        });
        onClose();
      }
    }
  ];

  // Deterministic Keyword Filter
  const filterCommands = () => {
    const q = query.trim().toLowerCase();
    if (!q) return COMMAND_ITEMS;

    return COMMAND_ITEMS.filter((item) => {
      if (item.title.toLowerCase().includes(q)) return true;
      if (item.subtitle.toLowerCase().includes(q)) return true;
      if (item.category.toLowerCase().includes(q)) return true;
      if (item.badge && item.badge.toLowerCase().includes(q)) return true;
      if (item.keywords && item.keywords.some((kw) => q.includes(kw) || kw.includes(q))) return true;
      return false;
    });
  };

  const filteredItems = filterCommands();

  // Reset selected index when filtered list changes
  useEffect(() => {
    setSelectedIndex(0);
  }, [query]);

  // Autofocus input on open and restore focus on close
  useEffect(() => {
    if (isOpen) {
      triggerElementRef.current = document.activeElement;
      setQuery('');
      setSelectedIndex(0);
      const timer = setTimeout(() => {
        if (inputRef.current) inputRef.current.focus();
      }, 50);
      return () => clearTimeout(timer);
    } else {
      if (triggerElementRef.current && typeof triggerElementRef.current.focus === 'function') {
        triggerElementRef.current.focus();
      }
    }
  }, [isOpen]);

  // Auto-scroll selected item into view during keyboard navigation
  useEffect(() => {
    if (listRef.current) {
      const activeEl = listRef.current.querySelector('.cmdbar-item.selected');
      if (activeEl) {
        activeEl.scrollIntoView({ block: 'nearest' });
      }
    }
  }, [selectedIndex]);

  // Keyboard navigation within command bar
  const handleKeyDown = (e) => {
    if (e.key === 'Escape') {
      e.preventDefault();
      onClose();
      return;
    }

    if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (filteredItems.length > 0) {
        setSelectedIndex((prev) => (prev + 1 < filteredItems.length ? prev + 1 : 0));
      }
      return;
    }

    if (e.key === 'ArrowUp') {
      e.preventDefault();
      if (filteredItems.length > 0) {
        setSelectedIndex((prev) => (prev - 1 >= 0 ? prev - 1 : filteredItems.length - 1));
      }
      return;
    }

    if (e.key === 'Enter') {
      e.preventDefault();
      if (filteredItems[selectedIndex]) {
        filteredItems[selectedIndex].action();
      }
    }
  };

  const handleContainerKeyDown = (e) => {
    handleKeyDown(e);
    if (e.key === 'Tab') {
      // Focus trapping within modal
      const focusable = e.currentTarget.querySelectorAll('input, button');
      if (focusable.length > 0) {
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    }
  };

  if (!isOpen) return null;

  const activeItemId = filteredItems[selectedIndex] ? `cmdbar-opt-${filteredItems[selectedIndex].id}` : undefined;

  return (
    <div 
      className="cmdbar-backdrop" 
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label="Clinical Command Bar PETA-JKN"
    >
      <div 
        className="cmdbar-container" 
        onClick={(e) => e.stopPropagation()}
        onKeyDown={handleContainerKeyDown}
      >
        {/* Search Header */}
        <div className="cmdbar-header">
          <div className="cmdbar-search-icon" aria-hidden="true">
            <Search size={18} color="#0066B3" />
          </div>
          <input
            ref={inputRef}
            type="text"
            className="cmdbar-input"
            role="combobox"
            aria-autocomplete="list"
            aria-expanded={filteredItems.length > 0}
            aria-controls="cmdbar-listbox"
            aria-activedescendant={activeItemId}
            placeholder="Cari perintah atau filter rujukan (misal: 'Poli Mata', 'Rawat Inap', 'Kiosk')..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            aria-label="Cari perintah atau filter rujukan"
          />
          {query ? (
            <button
              type="button"
              className="cmdbar-clear-btn"
              onClick={() => {
                setQuery('');
                inputRef.current?.focus();
              }}
              title="Bersihkan input"
              aria-label="Bersihkan input pencarian"
            >
              <X size={15} />
            </button>
          ) : (
            <kbd className="cmdbar-kbd-badge" title="Tekan Escape untuk menutup">ESC</kbd>
          )}
        </div>

        {/* Informative Guidance Banner */}
        <div className="cmdbar-notice" role="note">
          <Command size={13} color="#0284C7" style={{ flexShrink: 0 }} aria-hidden="true" />
          <span>
            <strong>Palet Perintah &amp; Filter Cepat:</strong> Memilih opsi akan memperbarui formulir untuk ditinjau. Tidak membuat rujukan, kuota, atau reservasi otomatis.
          </span>
        </div>

        {/* Results List */}
        <div 
          className="cmdbar-list" 
          ref={listRef} 
          id="cmdbar-listbox" 
          role="listbox"
          aria-label="Daftar perintah dan filter"
        >
          {filteredItems.length === 0 ? (
            <div className="cmdbar-empty" role="status">
              <CircleHelp size={28} color="#94A3B8" style={{ margin: '0 auto 8px' }} aria-hidden="true" />
              <div style={{ fontWeight: 600, color: '#1E293B', marginBottom: 4 }}>
                Perintah tidak ditemukan
              </div>
              <p style={{ fontSize: '0.78rem', color: '#64748B', margin: '0 auto', maxWidth: 380 }}>
                Tidak ada menu atau filter yang cocok dengan &ldquo;{query}&rdquo;. Silakan periksa ejaan atau gunakan pintasan yang tersedia.
              </p>
              <button
                type="button"
                className="cmdbar-empty-reset-btn"
                onClick={() => {
                  setQuery('');
                  inputRef.current?.focus();
                }}
              >
                <RotateCcw size={13} aria-hidden="true" />
                <span>Bersihkan Pencarian</span>
              </button>
            </div>
          ) : (
            filteredItems.map((item, index) => {
              const IconComponent = item.icon || ArrowRight;
              const isSelected = index === selectedIndex;
              return (
                <div
                  key={item.id}
                  id={`cmdbar-opt-${item.id}`}
                  className={`cmdbar-item ${isSelected ? 'selected' : ''}`}
                  onClick={() => item.action()}
                  onMouseEnter={() => setSelectedIndex(index)}
                  role="option"
                  aria-selected={isSelected}
                >
                  <div className="cmdbar-item-icon" aria-hidden="true">
                    <IconComponent size={16} />
                  </div>
                  <div className="cmdbar-item-content">
                    <div className="cmdbar-item-title-row">
                      <span className="cmdbar-item-title">{item.title}</span>
                      <span className="cmdbar-item-cat">{item.category}</span>
                    </div>
                    <div className="cmdbar-item-sub">{item.subtitle}</div>
                  </div>
                  {item.badge && (
                    <span className="cmdbar-item-badge">{item.badge}</span>
                  )}
                  <ArrowRight size={14} className="cmdbar-item-arrow" aria-hidden="true" />
                </div>
              );
            })
          )}
        </div>

        {/* Footer shortcuts */}
        <div className="cmdbar-footer">
          <div className="cmdbar-shortcuts">
            <span><kbd>↑</kbd> <kbd>↓</kbd> Navigasi</span>
            <span><kbd>↵</kbd> Pilih Opsi</span>
            <span><kbd>ESC</kbd> Tutup</span>
          </div>
          <div className="cmdbar-footer-note">
            PETA-JKN Spatial Decision Workspace
          </div>
        </div>
      </div>
    </div>
  );
}
