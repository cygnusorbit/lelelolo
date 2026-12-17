'use client';
import { useEffect, useId, useRef, type ReactNode } from 'react';
import { colors, radius, sizes, spacing, textStyles } from '@lelelolo/tokens';
import { themeVar } from '../lib/webTheme';
import { Button } from './ui';

const FOCUSABLE = 'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])';

/** A pop-up over the page. Escape or the scrim closes it, Tab stays inside it, the page behind does not scroll, and focus returns to what opened it. */
export const Modal = ({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) => {
  const box = useRef<HTMLDivElement>(null);
  const titleId = useId();
  const closeRef = useRef(onClose);
  closeRef.current = onClose;
  useEffect(() => {
    const before = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const overflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    box.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') { e.stopPropagation(); closeRef.current(); return; }
      if (e.key !== 'Tab' || !box.current) return;
      const items = [...box.current.querySelectorAll<HTMLElement>(FOCUSABLE)].filter((el) => !el.hasAttribute('disabled') && el.getClientRects().length > 0);
      const first = items[0]; const last = items[items.length - 1];
      if (!first || !last) return;
      const now = document.activeElement;
      if (e.shiftKey && (now === first || now === box.current)) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && now === last) { e.preventDefault(); first.focus(); }
    };
    document.addEventListener('keydown', onKey);
    return () => { document.removeEventListener('keydown', onKey); document.body.style.overflow = overflow; before?.focus(); };
  }, []);
  return (
    <div style={{ position: 'fixed', top: 0, right: 0, bottom: 0, left: 0, zIndex: 1000, display: 'flex', alignItems: 'center', justifyContent: 'center', padding: spacing.md }}>
      <div aria-hidden onClick={() => closeRef.current()} style={{ position: 'absolute', top: 0, right: 0, bottom: 0, left: 0, background: colors.text, opacity: 0.45 }} />
      <div ref={box} role="dialog" aria-modal="true" aria-labelledby={titleId} tabIndex={-1}
        style={{ position: 'relative', width: '100%', maxWidth: sizes.pageDialog, maxHeight: 'calc(100vh - 32px)', display: 'flex', flexDirection: 'column', background: themeVar.card, color: themeVar.text, borderRadius: themeVar.cardRadius, boxShadow: themeVar.cardShadow, outline: 'none', overflow: 'hidden' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: spacing.md, padding: `${spacing.md}px ${spacing.lg}px`, borderBottom: `${sizes.borderThin}px solid ${themeVar.line}` }}>
          <h2 id={titleId} style={{ ...textStyles.h2, color: themeVar.text, margin: 0, borderRadius: radius.sm }}>{title}</h2>
          <Button label="Close" variant="secondary" onClick={() => closeRef.current()} />
        </div>
        <div style={{ overflowY: 'auto', padding: spacing.lg, display: 'flex', flexDirection: 'column', gap: spacing.md }}>{children}</div>
      </div>
    </div>
  );
};
