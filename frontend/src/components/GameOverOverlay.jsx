import { roleMeta, WINNER_LABEL } from '../constants.js';

export default function GameOverOverlay({ result, onRestart, onReview }) {
  if (!result) return null;
  const wolfWin = result.winner === 'WOLF';
  const roles = [...(result.roles || [])].sort((a, b) => a.seat - b.seat);

  return (
    <div className={`gameover ${wolfWin ? 'gameover--wolf' : 'gameover--village'}`}>
      <div className="gameover__veil" aria-hidden="true" />
      <div className="gameover__panel">
        <div className="gameover__crest" aria-hidden="true">
          {wolfWin ? '🐺' : '🌅'}
        </div>
        <div className="gameover__eyebrow">真相揭曉</div>
        <h1 className="gameover__title">
          {WINNER_LABEL[result.winner] || '遊戲結束'}
        </h1>

        <div className="gameover__roles">
          {roles.map((r) => {
            const meta = roleMeta(r.role);
            return (
              <div
                key={r.seat}
                className={`reveal ${meta.team === 'WOLF' ? 'reveal--wolf' : 'reveal--village'}`}
              >
                <span className="reveal__icon">{meta.icon}</span>
                <span className="reveal__name">{r.name}</span>
                <span className="reveal__role" style={{ color: meta.color }}>
                  {meta.label}
                </span>
              </div>
            );
          })}
        </div>

        <div className="gameover__actions">
          <button className="btn btn--ghost" onClick={onReview}>
            🧠 查看大家的思維
          </button>
          <button className="btn btn--gold" onClick={onRestart}>
            ↺ 再來一局
          </button>
        </div>
      </div>
    </div>
  );
}
