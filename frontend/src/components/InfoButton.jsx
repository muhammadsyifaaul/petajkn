import React, { useState, useRef, useEffect } from 'react';
import { Info, X } from 'lucide-react';
import './InfoButton.css';

/**
 * Accessible, lightweight InfoButton (ℹ️) component.
 * - Proper accessible name (aria-label)
 * - Enter/Space to open/toggle
 * - Escape to close (with focus restoration)
 * - Click outside to close
 * - Viewport boundary detection: auto-flips placement if the popover
 *   would overflow any edge of the screen (prevents clipping near header/edges)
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
  // resolvedPlacement is recalculated after the popover mounts so it always fits
  const [resolvedPlacement, setResolvedPlacement] = useState(placement);
  const buttonRef = useRef(null);
  const popoverRef = useRef(null);

  const toggle = (e) => {
    e.stopPropagation();
    e.preventDefault();
    setIsOpen((prev) => !prev);
  };

  const close = () => {
    setIsOpen(false);
    // reset so next open starts fresh
    setResolvedPlacement(placement);
    buttonRef.current?.focus();
  };

  // ── Viewport boundary detection ─────────────────────────────────────────
  // Runs after the popover is painted. Measures whether it overflows any
  // viewport edge and picks the best fitting placement automatically.
  useEffect(() => {
    if (!isOpen || !popoverRef.current || !buttonRef.current) return;

    const popover  = popoverRef.current;
    const button   = buttonRef.current;
    const pRect    = popover.getBoundingClientRect();
    const bRect    = button.getBoundingClientRect();
    const vw       = window.innerWidth  || document.documentElement.clientWidth;
    const vh       = window.innerHeight || document.documentElement.clientHeight;
    const margin   = 8; // minimum gap from viewport edge

    // Space available in each direction from the button's centre
    const spaceAbove  = bRect.top;
    const spaceBelow  = vh - bRect.bottom;
    const spaceLeft   = bRect.left;
    const spaceRight  = vw - bRect.right;

    const popH = pRect.height;
    const popW = pRect.width;

    // Determine the best axis (vertical preferred, then horizontal)
    let best = placement;

    const fitsAbove = spaceAbove  >= popH + margin;
    const fitsBelow = spaceBelow  >= popH + margin;
    const fitsLeft  = spaceLeft   >= popW + margin;
    const fitsRight = spaceRight  >= popW + margin;

    if (placement === 'top' || placement === 'bottom') {
      if (placement === 'top' && !fitsAbove)  best = fitsBelow ? 'bottom' : fitsRight ? 'right' : 'left';
      if (placement === 'bottom' && !fitsBelow) best = fitsAbove ? 'top'  : fitsRight ? 'right' : 'left';
    } else {
      if (placement === 'left'  && !fitsLeft)  best = fitsRight ? 'right' : fitsBelow ? 'bottom' : 'top';
      if (placement === 'right' && !fitsRight) best = fitsLeft  ? 'left'  : fitsBelow ? 'bottom' : 'top';
    }

    if (best !== resolvedPlacement) {
      setResolvedPlacement(best);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isOpen]); // re-run whenever the popover opens (placement prop is stable)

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
        setResolvedPlacement(placement);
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
          className={`peta-info-popover placement-${resolvedPlacement}`}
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
