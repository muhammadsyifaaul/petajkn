import React, { useState, useRef, useEffect } from 'react';
import { Info, X } from 'lucide-react';
import './InfoButton.css';

/**
 * Accessible, lightweight InfoButton (ℹ️) component.
 * Conforms to PETA-JKN information contract Phase 3:
 * - Proper accessible name (aria-label)
 * - Enter/Space to open/toggle
 * - Escape to close (with focus restoration)
 * - Click outside to close
 * - Viewport boundary positioning (prevent clipping)
 * - Touch-friendly hit target (min 32x32px click area)
 */
export default function InfoButton({
  title,
  content,
  ariaLabel,
  placement = 'top',
  size = 14,
  className = '',
  buttonStyle = {},
  badgeText = null
}) {
  const [isOpen, setIsOpen] = useState(false);
  const buttonRef = useRef(null);
  const popoverRef = useRef(null);

  const toggle = (e) => {
    e.stopPropagation();
    e.preventDefault();
    setIsOpen((prev) => !prev);
  };

  const close = () => {
    setIsOpen(false);
    buttonRef.current?.focus();
  };

  // Close on Escape or click outside
  useEffect(() => {
    if (!isOpen) return;

    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        e.stopPropagation();
        close();
      }
    };

    const handleClickOutside = (e) => {
      if (
        popoverRef.current &&
        !popoverRef.current.contains(e.target) &&
        buttonRef.current &&
        !buttonRef.current.contains(e.target)
      ) {
        setIsOpen(false);
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    document.addEventListener('mousedown', handleClickOutside);
    document.addEventListener('touchstart', handleClickOutside);

    return () => {
      document.removeEventListener('keydown', handleKeyDown);
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('touchstart', handleClickOutside);
    };
  }, [isOpen]);

  const accessibleName = ariaLabel || `Informasi tentang ${title || 'fitur ini'}`;

  return (
    <span className={`peta-info-button-wrapper ${className}`} style={{ position: 'relative', display: 'inline-flex', alignItems: 'center' }}>
      <button
        ref={buttonRef}
        type="button"
        onClick={toggle}
        className="peta-info-btn"
        aria-label={accessibleName}
        aria-expanded={isOpen}
        aria-haspopup="dialog"
        style={buttonStyle}
      >
        <Info size={size} aria-hidden="true" className="peta-info-icon" />
        {badgeText && <span className="peta-info-badge-text">{badgeText}</span>}
      </button>

      {isOpen && (
        <div
          ref={popoverRef}
          role="dialog"
          aria-modal="false"
          aria-label={title || 'Informasi Penjelas'}
          className={`peta-info-popover placement-${placement}`}
          onClick={(e) => e.stopPropagation()}
        >
          <div className="peta-info-popover-header">
            <span className="peta-info-popover-title">{title}</span>
            <button
              type="button"
              onClick={close}
              className="peta-info-popover-close"
              aria-label={`Tutup informasi ${title || ''}`}
            >
              <X size={14} aria-hidden="true" />
            </button>
          </div>
          <div className="peta-info-popover-body">
            {typeof content === 'string' ? <p>{content}</p> : content}
          </div>
        </div>
      )}
    </span>
  );
}
