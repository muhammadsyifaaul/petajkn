import React, { useEffect, useRef, useState } from 'react';
import { Bot, MessageCircle, Send, X, LoaderCircle, RotateCcw, HelpCircle } from 'lucide-react';
import { sendAssistantMessage } from '../api';
import './AssistantChat.css';

const GREETING = {
  role: 'model',
  text: 'Halo, saya Asisten PETA-JKN. Saya siap memandu navigasi portal, penjelasan formula rekomendasi DWS, serta pemahaman status data simulasi vs direktori nasional. Saya tidak memberikan saran medis atau menerbitkan rujukan.'
};

const SUGGESTED_PROMPTS = [
  'Bagaimana alur memilih FKTP perujuk?',
  'Apa arti skor DWS dan bagaimana bobotnya?',
  'Apakah kuota poli dan BOR di sini data riil?',
  'Apa fungsi safeguard overcapacity (BOR >= 85%)?',
  'Bagaimana cara kerja pencarian lokasi pasien?'
];

export default function AssistantChat() {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState([GREETING]);
  const [draft, setDraft] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [lastFailedMessage, setLastFailedMessage] = useState(null);
  
  const inputRef = useRef(null);
  const endRef = useRef(null);
  const launcherRef = useRef(null);

  // Auto focus input when opened
  useEffect(() => {
    if (open) {
      inputRef.current?.focus();
    }
  }, [open]);

  // Scroll to bottom when messages or loading state changes
  useEffect(() => {
    if (open) {
      endRef.current?.scrollIntoView({ block: 'end', behavior: 'smooth' });
    }
  }, [messages, busy, open, error]);

  // Handle Escape key to close assistant
  useEffect(() => {
    if (!open) return undefined;
    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        setOpen(false);
        launcherRef.current?.focus();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [open]);

  const executeSend = async (messageText, isRetry = false) => {
    const textToSend = messageText.trim();
    if (!textToSend || busy) return;

    let nextMessages = messages;
    if (!isRetry) {
      nextMessages = [...messages, { role: 'user', text: textToSend }];
      setMessages(nextMessages);
      setDraft('');
    }

    setError('');
    setLastFailedMessage(null);
    setBusy(true);

    try {
      // Send last 8 historical turns excluding greeting and current message
      const history = nextMessages
        .slice(1, -1)
        .slice(-8)
        .map(({ role, text }) => ({ role, text }));

      const result = await sendAssistantMessage(textToSend, history);
      setMessages((current) => [...current, { role: 'model', text: result.answer }]);
    } catch (err) {
      const errMsg = err.message || 'Asisten belum dapat menjawab. Silakan coba lagi.';
      setError(errMsg);
      setLastFailedMessage(textToSend);
    } finally {
      setBusy(false);
      inputRef.current?.focus();
    }
  };

  const submit = (event) => {
    event.preventDefault();
    executeSend(draft);
  };

  const handleChipClick = (promptText) => {
    if (busy) return;
    executeSend(promptText);
  };

  const handleRetry = () => {
    if (!lastFailedMessage || busy) return;
    executeSend(lastFailedMessage, true);
  };

  return (
    <div className="assistant-widget">
      {open && (
        <section 
          id="assistant-panel"
          className="assistant-panel" 
          role="region"
          aria-label="Asisten Navigasi PETA-JKN" 
          aria-describedby="assistant-privacy-note"
        >
          <header className="assistant-header">
            <div className="assistant-heading-icon"><Bot size={21} aria-hidden="true" /></div>
            <div className="assistant-heading-copy">
              <strong>Asisten PETA-JKN</strong>
              <span>Panduan penggunaan & navigasi portal</span>
            </div>
            <button 
              className="assistant-close" 
              type="button" 
              onClick={() => {
                setOpen(false);
                launcherRef.current?.focus();
              }} 
              aria-label="Tutup asisten"
            >
              <X size={20} />
            </button>
          </header>

          <div className="assistant-messages" aria-live="polite" aria-relevant="additions text">
            {messages.map((item, index) => (
              <div 
                className={`assistant-message ${item.role === 'user' ? 'from-user' : 'from-assistant'}`} 
                key={`${index}-${item.role}`}
              >
                {item.text}
              </div>
            ))}
            {busy && (
              <div className="assistant-message from-assistant assistant-thinking">
                <LoaderCircle size={16} className="assistant-spin" aria-hidden="true" />
                <span>Menyiapkan panduan…</span>
              </div>
            )}
            {error && (
              <div className="assistant-error-container" role="alert">
                <div className="assistant-error">{error}</div>
                {lastFailedMessage && (
                  <button 
                    type="button" 
                    className="assistant-retry-btn" 
                    onClick={handleRetry}
                    disabled={busy}
                  >
                    <RotateCcw size={13} aria-hidden="true" />
                    <span>Coba Lagi</span>
                  </button>
                )}
              </div>
            )}
            <div ref={endRef} />
          </div>

          {/* Quick Guidance Chips */}
          <div className="assistant-chips-container" aria-label="Saran pertanyaan">
            <div className="assistant-chips-header">
              <HelpCircle size={13} aria-hidden="true" />
              <span>Pertanyaan yang sering diajukan:</span>
            </div>
            <div className="assistant-chips-list">
              {SUGGESTED_PROMPTS.map((prompt, idx) => (
                <button
                  key={idx}
                  type="button"
                  className="assistant-chip"
                  onClick={() => handleChipClick(prompt)}
                  disabled={busy}
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>

          <p className="assistant-privacy-note" id="assistant-privacy-note">
            Pesan diproses layanan AI Google · Bukan layanan resmi BPJS · Dilarang memasukkan NIK, nomor JKN, nama pasien, atau diagnosis klinis.
          </p>

          <form className="assistant-form" onSubmit={submit}>
            <label className="assistant-sr-only" htmlFor="assistant-message">Pesan untuk Asisten PETA-JKN</label>
            <div className="assistant-input-wrap">
              <textarea
                id="assistant-message"
                ref={inputRef}
                value={draft}
                onChange={(event) => setDraft(event.target.value.slice(0, 1500))}
                onKeyDown={(event) => {
                  if (event.key === 'Enter' && !event.shiftKey) {
                    event.preventDefault();
                    event.currentTarget.form?.requestSubmit();
                  }
                }}
                maxLength={1500}
                rows={1}
                placeholder="Tanyakan navigasi portal atau arti skor…"
                disabled={busy}
              />
              {draft.length > 1200 && (
                <span className="assistant-char-counter" aria-live="polite">
                  {draft.length}/1500
                </span>
              )}
            </div>
            <button 
              type="submit" 
              className="assistant-send" 
              disabled={!draft.trim() || busy} 
              aria-label="Kirim pesan"
            >
              <Send size={18} />
            </button>
          </form>
          <div className="assistant-powered">Asisten Navigasi AI · Keputusan medis 100% pada dokter perujuk</div>
        </section>
      )}

      <button
        ref={launcherRef}
        data-tour="assistant-launcher"
        className={`assistant-launcher ${open ? 'is-open' : ''}`}
        type="button"
        onClick={() => setOpen((value) => !value)}
        aria-expanded={open}
        aria-controls="assistant-panel"
        aria-label={open ? 'Tutup Asisten PETA-JKN' : 'Buka Asisten Bantuan AI PETA-JKN'}
      >
        {open ? <X size={23} /> : <><MessageCircle size={21} /><span>Bantuan AI</span></>}
      </button>
    </div>
  );
}
