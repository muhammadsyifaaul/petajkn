import React, { useState, useEffect } from 'react';
import Header from './components/Header';
import DoctorPortal from './components/DoctorPortal';
import NationalDirectory from './components/NationalDirectory';
import PatientTicket from './components/PatientTicket';
import AdmissionKiosk from './components/AdmissionKiosk';
import CapacityMonitor from './components/CapacityMonitor';
import AssistantChat from './components/AssistantChat';
import GuidedTour from './components/GuidedTour';
import CommandBar from './components/CommandBar';
import Dashboard from './components/Dashboard';
import { FEATURE_FLAGS } from './config/features';

export default function App() {
  const [activeTab, setActiveTab] = useState('doctor');
  const [activeReferral, setActiveReferral] = useState(null);
  const [tourOpen, setTourOpen] = useState(false);
  const [commandBarOpen, setCommandBarOpen] = useState(false);
  const [commandFilter, setCommandFilter] = useState(null);

  // Global Ctrl+K / Cmd+K shortcut for Command Bar
  useEffect(() => {
    const handleGlobalKeyDown = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setCommandBarOpen(prev => !prev);
      }
    };
    window.addEventListener('keydown', handleGlobalKeyDown);
    return () => window.removeEventListener('keydown', handleGlobalKeyDown);
  }, []);

  const handleApplyFilter = (filter) => {
    setCommandFilter({ ...filter, _timestamp: Date.now() });
    setActiveTab('doctor');
  };

  // Kiosk prefill
  const [kioskToken, setKioskToken] = useState('');
  const [kioskHospitalCode, setKioskHospitalCode] = useState('');

  // Handle successful referral creation from Doctor Portal
  const handleReferralSuccess = (newReferral) => {
    setActiveReferral(newReferral);
    setActiveTab('ticket');
  };

  // Navigate to kiosk with prefilled token
  const handleNavigateToKiosk = (token, hospitalCode) => {
    setKioskToken(token);
    setKioskHospitalCode(hospitalCode);
    setActiveTab('admission');
  };

  // Handle checkin completion from Admission Kiosk
  const handleCheckinComplete = (checkinResult) => {
    if (activeReferral && activeReferral.referral_code === checkinResult.referral_code) {
      setActiveReferral(prev => ({
        ...prev,
        status: 'CHECKED_IN',
        checked_in_at: checkinResult.checked_in_at
      }));
    }
  };

  const handleTabChange = (tab) => {
    if (tab === 'directory' && !FEATURE_FLAGS.ENABLE_NATIONAL_DIRECTORY_TAB) {
      setActiveTab('doctor');
      return;
    }
    if (tab === 'risk' && !FEATURE_FLAGS.ENABLE_RISK_DASHBOARD_TAB) {
      setActiveTab('doctor');
      return;
    }
    if (tab === 'admission' && activeReferral) {
      const codeOrToken = activeReferral.plain_token || activeReferral.ticket_code || activeReferral.referral_code;
      if (codeOrToken) setKioskToken(codeOrToken);
      if (activeReferral.hospital_code) setKioskHospitalCode(activeReferral.hospital_code);
    }
    setActiveTab(tab);
  };

  // Preservasi peta Google Maps: picu event resize saat kembali ke tab doctor
  useEffect(() => {
    if (activeTab === 'doctor') {
      const timer = setTimeout(() => {
        window.dispatchEvent(new Event('resize'));
      }, 100);
      return () => clearTimeout(timer);
    }
  }, [activeTab]);

  return (
    <div>
      <Header 
        activeTab={activeTab} 
        onTabChange={handleTabChange} 
        onOpenTour={() => setTourOpen(true)}
        onOpenCommandBar={() => setCommandBarOpen(true)}
      />

      <main className="main-container">
        {/* Tab Keep-Alive: Gunakan container display untuk menjaga state form & input pencarian */}
        <div style={{ display: activeTab === 'doctor' ? 'block' : 'none' }}>
          <DoctorPortal 
            onReferralSuccess={handleReferralSuccess} 
            onNavigateTab={handleTabChange}
            onOpenTour={() => setTourOpen(true)}
            activeCommandFilter={commandFilter}
            onClearCommandFilter={() => setCommandFilter(null)}
          />
        </div>

        {FEATURE_FLAGS.ENABLE_NATIONAL_DIRECTORY_TAB && (
          <div style={{ display: activeTab === 'directory' ? 'block' : 'none' }}>
            <NationalDirectory />
          </div>
        )}

        <div style={{ display: activeTab === 'ticket' ? 'block' : 'none' }}>
          <PatientTicket 
            initialReferralData={activeReferral} 
            onNavigateToKiosk={handleNavigateToKiosk}
            onNavigateToDoctorPortal={() => handleTabChange('doctor')}
          />
        </div>

        <div style={{ display: activeTab === 'admission' ? 'block' : 'none' }}>
          <AdmissionKiosk 
            initialToken={kioskToken}
            initialHospitalCode={kioskHospitalCode}
            onCheckinComplete={handleCheckinComplete}
          />
        </div>

        <div style={{ display: activeTab === 'capacity' ? 'block' : 'none' }}>
          <CapacityMonitor />
        </div>

        {FEATURE_FLAGS.ENABLE_RISK_DASHBOARD_TAB && (
          <div style={{ display: activeTab === 'risk' ? 'block' : 'none' }}>
            <Dashboard />
          </div>
        )}
      </main>

      {/* App Footer */}
      <footer style={{
        marginTop: 48,
        borderTop: '1px solid #E2E8F0',
        background: 'white',
        padding: '20px 24px',
        fontSize: '0.78rem',
        color: '#64748B',
        textAlign: 'center'
      }}>
        <div style={{ maxWidth: 1200, margin: '0 auto', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12 }}>
          <div>
            <strong>PETA-JKN Decision Support System</strong> — Prototipe Healthkathon BPJS Kesehatan 2026.
          </div>
          <div>
            Pengguna demo: <strong>Andi Pratama</strong>.
          </div>
        </div>
      </footer>

      {/* Floating Assistant Chatbot */}
      <AssistantChat />

      {/* Contextual Interactive Guided Tour */}
      <GuidedTour 
        isOpen={tourOpen} 
        onClose={() => setTourOpen(false)}
        activeTab={activeTab}
        onNavigateTab={handleTabChange}
      />

      {/* Clinical Command Bar (Ctrl+K / Cmd+K) */}
      <CommandBar 
        isOpen={commandBarOpen}
        onClose={() => setCommandBarOpen(false)}
        activeTab={activeTab}
        onNavigateTab={handleTabChange}
        onApplyFilter={handleApplyFilter}
        onOpenTour={() => setTourOpen(true)}
      />
    </div>
  );
}
