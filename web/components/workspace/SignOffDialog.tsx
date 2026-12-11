import { useEffect, useId, useRef, useState } from 'react';
import type { Language } from '../../copy';
import type { WorkspaceTranslate } from './copy';

interface SignOffProps {
  action: string;
  language: Language;
  t: WorkspaceTranslate;
  onConfirm: () => void;
  onClose: () => void;
}

export function SignOffDialog({ action, language, t, onConfirm, onClose }: SignOffProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  const [accepted, setAccepted] = useState<boolean>(false);

  useEffect(() => {
    const element = dialog.current;
    element?.showModal();
    return () => { element?.close(); };
  }, []);

  return <dialog ref={dialog} className="workspace-signoff" aria-labelledby={titleId} onClose={onClose}>
    <form onSubmit={(event) => {
      event.preventDefault();
      if (accepted) {
        onConfirm();
        dialog.current?.close();
      }
    }}>
      <h3 id={titleId}>{t('signOff')}</h3>
      <p dir="auto" lang={language}>{action}</p>
      <label><input type="checkbox" required checked={accepted}
        onChange={(event) => setAccepted(event.currentTarget.checked)} />{t('acknowledge')}</label>
      <div className="workspace-dialog-actions">
        <button type="button" className="button workspace-secondary" autoFocus onClick={() => dialog.current?.close()}>{t('cancel')}</button>
        <button type="submit" className="button workspace-primary" disabled={!accepted}>{t('confirmSignOff')}</button>
      </div>
    </form>
  </dialog>;
}
