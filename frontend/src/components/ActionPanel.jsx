import { useEffect, useRef, useState } from 'react';

const COUNTDOWN = 90; // seconds, matches backend human timeout

export default function ActionPanel({ request, players, onSpeech, onVote, onNight }) {
  if (!request) {
    return (
      <div className="action action--idle">
        <span className="action__idle-glyph">⌛</span>
        <span>等待其他玩家行動⋯⋯</span>
      </div>
    );
  }

  return (
    <PanelInner
      key={request.kind + request.context}
      request={request}
      players={players}
      onSpeech={onSpeech}
      onVote={onVote}
      onNight={onNight}
    />
  );
}

function PanelInner({ request, players, onSpeech, onVote, onNight }) {
  const [left, setLeft] = useState(COUNTDOWN);
  const tick = useRef(null);

  useEffect(() => {
    tick.current = setInterval(() => {
      setLeft((s) => (s > 0 ? s - 1 : 0));
    }, 1000);
    return () => clearInterval(tick.current);
  }, []);

  const pct = (left / COUNTDOWN) * 100;
  const urgent = left <= 15;

  const nameOf = (seat) => players.find((p) => p.seat === seat)?.name || '';

  return (
    <div className={`action ${urgent ? 'action--urgent' : ''}`}>
      <div className="action__bar" aria-hidden="true">
        <span className="action__bar-fill" style={{ width: `${pct}%` }} />
      </div>

      <div className="action__head">
        <span className="action__kind">
          {request.kind === 'speech' && '✍️ 換你發言'}
          {request.kind === 'vote' && '🗳️ 換你投票'}
          {request.kind === 'night_action' && '🌙 你的夜晚行動'}
        </span>
        <span className="action__timer">{left}s</span>
      </div>

      <p className="action__context">{request.context}</p>

      {request.kind === 'speech' && <SpeechForm onSubmit={onSpeech} />}

      {request.kind === 'vote' && (
        <TargetButtons
          options={request.options}
          nameOf={nameOf}
          label={(s) => `投給 ${nameOf(s)}`}
          onPick={onVote}
        />
      )}

      {request.kind === 'night_action' && (
        <NightForm
          request={request}
          nameOf={nameOf}
          onNight={onNight}
        />
      )}
    </div>
  );
}

function SpeechForm({ onSubmit }) {
  const [text, setText] = useState('');
  const submit = () => {
    const t = text.trim();
    if (!t) return;
    onSubmit(t);
    setText('');
  };
  return (
    <div className="speechform">
      <textarea
        className="speechform__input"
        value={text}
        placeholder="說出你的推理、指控或辯護⋯⋯（Enter 送出，Shift+Enter 換行）"
        rows={2}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            submit();
          }
        }}
        autoFocus
      />
      <button className="btn btn--gold" onClick={submit} disabled={!text.trim()}>
        送出發言
      </button>
    </div>
  );
}

function TargetButtons({ options, nameOf, label, onPick }) {
  if (!options || options.length === 0) {
    return <p className="action__note">目前沒有可選的目標。</p>;
  }
  return (
    <div className="targets">
      {options.map((s) => (
        <button key={s} className="target-btn" onClick={() => onPick(s)}>
          <span className="target-btn__seat">{s + 1}</span>
          <span className="target-btn__name">{nameOf(s)}</span>
          <span className="target-btn__hint">{label(s)}</span>
        </button>
      ))}
    </div>
  );
}

// Night action: branch on context to decide 預言家 vs 女巫.
function NightForm({ request, nameOf, onNight }) {
  const ctx = request.context || '';
  const isWitch = ctx.includes('女巫') || ctx.includes('解藥');
  const isHunter = ctx.includes('獵人') || ctx.includes('開槍');
  const isGuard = ctx.includes('守衛') || ctx.includes('守護');
  const isWolf = ctx.includes('狼人');

  if (isWitch) {
    return <WitchForm request={request} nameOf={nameOf} onNight={onNight} />;
  }
  // 其餘皆為單一目標選擇,依角色給不同按鈕字樣。
  const label = isHunter ? '開槍帶走' : isGuard ? '守護' : isWolf ? '今晚獵殺' : '查驗身分';
  return (
    <TargetButtons
      options={request.options}
      nameOf={nameOf}
      label={() => label}
      onPick={(target) => onNight({ target })}
    />
  );
}

function WitchForm({ request, nameOf, onNight }) {
  const healAvail = request.heal_available === true;
  const poisonAvail = request.poison_available === true;
  const [heal, setHeal] = useState(false);
  const [poison, setPoison] = useState(null); // seat | null

  return (
    <div className="witchform">
      {healAvail ? (
        <label className="witch-toggle">
          <input
            type="checkbox"
            checked={heal}
            onChange={(e) => setHeal(e.target.checked)}
          />
          <span className="witch-toggle__box" />
          <span>使用解藥救 {request.victim_name || '今晚被襲者'}</span>
        </label>
      ) : (
        <p className="action__note">🧪 解藥無法使用（已用過，或今晚無人被襲）。</p>
      )}

      {poisonAvail ? (
        <div className="witch-poison">
          <div className="witch-poison__label">毒藥目標</div>
          <div className="targets targets--sm">
            <button
              className={`target-btn target-btn--none ${poison === null ? 'is-on' : ''}`}
              onClick={() => setPoison(null)}
            >
              不使用
            </button>
            {request.options.map((s) => (
              <button
                key={s}
                className={`target-btn ${poison === s ? 'is-on' : ''}`}
                onClick={() => setPoison(s)}
              >
                <span className="target-btn__seat">{s + 1}</span>
                <span className="target-btn__name">{nameOf(s)}</span>
              </button>
            ))}
          </div>
        </div>
      ) : (
        <p className="action__note">☠️ 毒藥已用過，無法使用。</p>
      )}

      <button
        className="btn btn--gold"
        onClick={() =>
          onNight({ heal: healAvail && heal, poison_target: poisonAvail ? poison : null })
        }
      >
        確認行動
      </button>
    </div>
  );
}
