import { useEffect, useRef } from 'react';
import { m } from 'motion/react';
import type { Translate } from '../copy';

export const launchSessionKey: string = 'masar-launch-seen';

export function LaunchScreen({ t, onFinish }: { t: Translate; onFinish: () => void }) {
  const screen = useRef<HTMLDivElement>(null);
  useEffect(() => {
    sessionStorage.setItem(launchSessionKey, '1');
    const timeout: number = window.setTimeout(onFinish, 485);
    const revealOnFocus = (event: FocusEvent): void => {
      if (event.target instanceof Node && !screen.current?.contains(event.target)) onFinish();
    };
    const skipOnEscape = (event: KeyboardEvent): void => {
      if (event.key === 'Escape') onFinish();
    };
    document.addEventListener('focusin', revealOnFocus);
    document.addEventListener('keydown', skipOnEscape);
    return () => {
      window.clearTimeout(timeout);
      document.removeEventListener('focusin', revealOnFocus);
      document.removeEventListener('keydown', skipOnEscape);
    };
  }, [onFinish]);

  return <m.div className="launch-screen" ref={screen}
    exit={{ clipPath: 'inset(0 0 100% 0)', transition: { duration: .16, ease: [.76, 0, .24, 1] } }}>
    <div className="launch-lockup" aria-hidden="true">
      <svg viewBox="0 0 96 96" fill="none">
        <m.path d="M12 31V12h19m34 0h19v19m0 34v19H65m-34 0H12V65M8 48h12m56 0h12M48 8v12m0 56v12"
          stroke="currentColor" initial={{ pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: .32 }} />
        <m.path d="M64 34H32L64 62H32" stroke="currentColor" strokeWidth="5" strokeLinejoin="bevel"
          initial={{ pathLength: 0, opacity: 0 }} animate={{ pathLength: 1, opacity: 1 }} transition={{ duration: .25, delay: .06 }} />
      </svg>
      <div className="launch-word"><m.strong initial={{ y: '105%' }} animate={{ y: 0 }}
        transition={{ duration: .28, delay: .06 }}>{t('brand')}</m.strong></div>
      <m.bdi dir="ltr" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: .16, delay: .1 }}>
        25.0113° N, 55.0612° E
      </m.bdi>
    </div>
    <button type="button" className="launch-skip" onClick={onFinish}>{t('skipLaunch')}</button>
  </m.div>;
}
