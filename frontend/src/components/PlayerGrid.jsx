import { roleMeta } from '../constants.js';
import ThinkingIndicator from './ThinkingIndicator.jsx';

export default function PlayerGrid({ players, thinkingSeat, speakingSeat }) {
  // Arrange the 6 seats around an ellipse for a "round table" feel.
  const n = players.length || 6;

  return (
    <div className="player-ring" role="list" aria-label="玩家座位">
      <div className="player-ring__center" aria-hidden="true">
        <span className="player-ring__sigil">☾</span>
        <span className="player-ring__center-label">圍坐之夜</span>
      </div>

      {players.map((p, i) => {
        const angle = (i / n) * Math.PI * 2 - Math.PI / 2; // start at top
        // 桌面偏寬:水平半徑收小一點讓對角卡片更集中;垂直留足邊距避免上下被裁切
        const x = 50 + Math.cos(angle) * 32;
        const y = 50 + Math.sin(angle) * 34;
        return (
          <div
            key={p.seat}
            className="player-ring__slot"
            style={{ left: `${x}%`, top: `${y}%` }}
          >
            <PlayerCard
              player={p}
              thinking={thinkingSeat === p.seat}
              speaking={speakingSeat === p.seat}
            />
          </div>
        );
      })}
    </div>
  );
}

function PlayerCard({ player, thinking, speaking }) {
  const dead = player.alive === false;
  const revealed = !!player.role;
  const meta = revealed ? roleMeta(player.role) : null;

  const cls = [
    'pcard',
    dead && 'pcard--dead',
    speaking && !dead && 'pcard--speaking',
    thinking && !dead && 'pcard--thinking',
    player.is_human && 'pcard--human',
    revealed && `pcard--${meta.team === 'WOLF' ? 'wolf' : 'village'}`,
  ]
    .filter(Boolean)
    .join(' ');

  return (
    <article className={cls} role="listitem">
      <div className="pcard__ring" aria-hidden="true" />

      <div className="pcard__avatar">
        {dead ? (
          <span className="pcard__skull">☠</span>
        ) : revealed ? (
          <span className="pcard__role-icon">{meta.icon}</span>
        ) : (
          <span className="pcard__silhouette">{maskGlyph(player.seat)}</span>
        )}
        {dead && <span className="pcard__cross" aria-hidden="true" />}
      </div>

      <div className="pcard__meta">
        <span className="pcard__name">
          {player.name}
          {player.is_human && <span className="pcard__you">你</span>}
        </span>
      </div>

      {revealed && (
        <div className="pcard__role" style={{ color: meta.color }}>
          {meta.label}
        </div>
      )}

      {thinking && !dead && (
        <div className="pcard__thinking">
          <ThinkingIndicator compact />
        </div>
      )}

      {speaking && !dead && !thinking && (
        <div className="pcard__speaking">發言中</div>
      )}
    </article>
  );
}

// Decorative mask glyphs so hidden players still feel like characters.
const MASKS = ['🜂', '🜁', '🜃', '🜄', '☾', '✦'];
function maskGlyph(seat) {
  return MASKS[seat % MASKS.length];
}
