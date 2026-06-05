import { useEffect, useRef } from 'react';

export default function SpeechLog({ log, players, showThoughts = false }) {
  const endRef = useRef(null);
  const seatColor = (seat) => {
    // Stable per-seat hue accent for chat bubbles.
    const hues = [38, 0, 210, 150, 320, 265];
    return `hsl(${hues[(seat ?? 0) % hues.length]} 45% 60%)`;
  };
  const nameOf = (seat) =>
    players.find((p) => p.seat === seat)?.name;
  // 過濾掉空的/佔位的內心話,不顯示「(無)」這種噪音
  const hasThought = (t) => {
    const s = (t || '').trim();
    return s && s !== '(無)' && s !== '（無）';
  };

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }, [log.length]);

  return (
    <section className="speechlog" aria-label="發言紀錄">
      <div className="speechlog__head">
        <span className="speechlog__title">議事紀錄</span>
        {showThoughts && <span className="speechlog__think-on">🧠 內心透視中</span>}
        <span className="speechlog__count">{log.length}</span>
      </div>

      <div className="speechlog__scroll">
        {log.length === 0 && (
          <p className="speechlog__empty">尚無發言。靜待夜的開始⋯⋯</p>
        )}

        {log.map((e) => {
          if (e.kind === 'speech') {
            const human = players.find((p) => p.seat === e.seat)?.is_human;
            return (
              <div
                key={e.id}
                className={`bubble ${human ? 'bubble--me' : ''}`}
                style={{ '--seat-color': seatColor(e.seat) }}
              >
                <div className="bubble__head">
                  <span className="bubble__name">{e.name}</span>
                </div>
                <p className="bubble__text">{e.text}</p>
                {showThoughts && hasThought(e.thought) && (
                  <p className="bubble__thought">🧠 {e.thought}</p>
                )}
              </div>
            );
          }

          if (e.kind === 'thought') {
            if (!showThoughts || !hasThought(e.thought)) return null;
            return (
              <div key={e.id} className="thoughtline">
                <span className="thoughtline__name">{e.name}</span>
                <span className="thoughtline__text">🧠 {e.thought}</span>
              </div>
            );
          }

          if (e.kind === 'death') {
            return (
              <div key={e.id} className="syslog syslog--death">
                {e.deaths.length === 0 ? (
                  <span>🌙 昨夜平安，無人死亡</span>
                ) : (
                  <span>
                    💀{' '}
                    {e.deaths
                      .map((d) => `${d.name}（${d.cause}）`)
                      .join('、')}
                  </span>
                )}
              </div>
            );
          }

          if (e.kind === 'vote') {
            // 依「被投票對象」分組,列出投票連線(誰投誰)
            const byTarget = {};
            Object.entries(e.votes || {}).forEach(([voter, target]) => {
              (byTarget[target] ??= []).push(Number(voter));
            });
            const flows = Object.entries(byTarget).sort(
              (a, b) => b[1].length - a[1].length,
            );
            const label = (seat) => nameOf(Number(seat)) || `${Number(seat) + 1}號`;
            return (
              <div key={e.id} className="syslog syslog--vote">
                <div className="syslog__vote-head">🗳️ 投票結果</div>
                {flows.length > 0 && (
                  <div className="syslog__voteflow">
                    {flows.map(([target, voters]) => (
                      <div key={target} className="voteflow__row">
                        <span className="voteflow__from">
                          {voters.map(label).join('、')}
                        </span>
                        <span className="voteflow__arrow">➜</span>
                        <span
                          className={`voteflow__to ${
                            Number(target) === e.executed ? 'voteflow__to--out' : ''
                          }`}
                        >
                          {label(target)}
                        </span>
                        <span className="voteflow__cnt">{voters.length}</span>
                      </div>
                    ))}
                  </div>
                )}
                <div className="syslog__verdict">
                  {e.executed === null
                    ? '平票，無人出局'
                    : `⚖️ ${nameOf(e.executed) || ''} 被處決`}
                </div>
              </div>
            );
          }

          // system text
          return (
            <div key={e.id} className="syslog">
              <span>{e.text}</span>
            </div>
          );
        })}

        <div ref={endRef} />
      </div>
    </section>
  );
}
