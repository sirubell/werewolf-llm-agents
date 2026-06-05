import { useEffect } from 'react';

// Prominent, auto-dismissing announcement of overnight deaths.
export default function DeathSplash({ splash, onDismiss }) {
  useEffect(() => {
    if (!splash) return;
    const t = setTimeout(onDismiss, 4200);
    return () => clearTimeout(t);
  }, [splash, onDismiss]);

  if (!splash) return null;
  const { deaths } = splash;
  const peaceful = deaths.length === 0;

  return (
    <div className="death-splash" onClick={onDismiss} role="alert">
      <div className="death-splash__card">
        <div className="death-splash__glyph">{peaceful ? '🌙' : '🩸'}</div>
        {peaceful ? (
          <>
            <h2 className="death-splash__title">平 安 夜</h2>
            <p className="death-splash__sub">昨夜無人死亡</p>
          </>
        ) : (
          <>
            <h2 className="death-splash__title">天 亮 了</h2>
            <ul className="death-splash__list">
              {deaths.map((d) => (
                <li key={d.seat} className="death-splash__row">
                  <span className="death-splash__name">{d.name}</span>
                  <span className="death-splash__cause">{d.cause}</span>
                </li>
              ))}
            </ul>
          </>
        )}
        <span className="death-splash__hint">點擊以繼續</span>
      </div>
    </div>
  );
}
