import { ArrowRight, Check, SlidersHorizontal } from '@phosphor-icons/react';
import { useLayoutEffect, useRef, type RefObject } from 'react';
import type { WorkspaceTranslate } from './copy';

interface ComposerProps {
  t: WorkspaceTranslate;
  input: RefObject<HTMLTextAreaElement | null>;
  question: string;
  onQuestion: (value: string) => void;
  missing: string[];
  disabled: boolean;
  onContext: () => void;
  onSend: () => void;
}

export function ChatComposer({ t, input, question, onQuestion, missing, disabled, onContext, onSend }: ComposerProps) {
  const form = useRef<HTMLFormElement>(null);
  useLayoutEffect(() => {
    const textarea = input.current;
    if (!textarea) return;
    function resize(element: HTMLTextAreaElement): void {
      element.style.height = 'auto';
      element.style.height = element.scrollHeight + 'px';
    }
    resize(textarea);
    const observer = new ResizeObserver(() => resize(textarea));
    if (form.current) observer.observe(form.current, { box: 'border-box' });
    return () => observer.disconnect();
  }, [input, question]);

  return <form ref={form} className="workspace-composer" onSubmit={(event) => { event.preventDefault(); onSend(); }}>
    <div className="workspace-composer-box">
      <label className="workspace-sr-only" htmlFor="disruption-question">{t('question')}</label>
      <textarea ref={input} id="disruption-question" dir="auto" rows={2} maxLength={2000} value={question}
        placeholder={t('question')} aria-describedby="scenario-completeness"
        onChange={(event) => onQuestion(event.currentTarget.value)}
        onKeyDown={(event) => {
          if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
            event.preventDefault();
            if (!disabled && !event.repeat) onSend();
          }
        }} />
      <div className="workspace-composer-controls">
        <div id="scenario-completeness">
          {missing.length ? <button type="button" className="workspace-link" onClick={onContext}>
            <SlidersHorizontal size={16} aria-hidden="true" />
            <span>{t('missingParameters')} {missing.join(' · ')}</span>
          </button> : <span className="workspace-ready"><Check size={16} aria-hidden="true" />{t('contextReady')}</span>}
        </div>
        <button type="submit" className="button workspace-primary" disabled={disabled}>
          {t('send')}<ArrowRight className="directional" size={16} aria-hidden="true" />
        </button>
      </div>
    </div>
  </form>;
}
