import { useState } from 'react';

// 預設配置(依平衡研究:狼約佔 1/3)
const PRESETS = [
  { key: '6人 · 快速', comp: { WOLF: 2, SEER: 1, WITCH: 1, HUNTER: 0, GUARD: 0, VILLAGER: 2 } },
  { key: '8人 · 均衡', comp: { WOLF: 2, SEER: 1, WITCH: 1, HUNTER: 1, GUARD: 0, VILLAGER: 3 } },
  { key: '9人 · 經典', comp: { WOLF: 3, SEER: 1, WITCH: 1, HUNTER: 1, GUARD: 0, VILLAGER: 3 } },
];

const ROLE_DEFS = [
  { key: 'WOLF', icon: '🐺', name: '狼人', min: 1, max: 5 },
  { key: 'SEER', icon: '🔮', name: '預言家', min: 0, max: 1 },
  { key: 'WITCH', icon: '⚗️', name: '女巫', min: 0, max: 1 },
  { key: 'HUNTER', icon: '🏹', name: '獵人', min: 0, max: 1 },
  { key: 'GUARD', icon: '🛡️', name: '守衛', min: 0, max: 1 },
  { key: 'VILLAGER', icon: '👤', name: '平民', min: 0, max: 8 },
];

// 模型來源(key 對應後端 MODEL_PRESETS)
const MODELS = [
  { key: 'deepseek-flash', name: 'DeepSeek V4 Flash', desc: '雲端 · 快 · 便宜（推薦）' },
  { key: 'deepseek-pro', name: 'DeepSeek V4 Pro', desc: '雲端 · 最強 · 較貴' },
  { key: 'local-gemma3', name: '本機 gemma3:27b', desc: '實驗室 5090 · 需連線' },
];

function sameComp(a, b) {
  return ROLE_DEFS.every((r) => a[r.key] === b[r.key]);
}

export default function Lobby({ connection, onStart, onMock }) {
  const [mode, setMode] = useState('human');
  const [name, setName] = useState('玩家');
  const [model, setModel] = useState('deepseek-flash');
  const [comp, setComp] = useState(PRESETS[1].comp);

  const wolves = comp.WOLF;
  const good = comp.SEER + comp.WITCH + comp.HUNTER + comp.GUARD + comp.VILLAGER;
  const total = wolves + good;
  const valid = total >= 4 && total <= 12 && wolves >= 1 && wolves < good;

  const setRole = (key, delta) => {
    setComp((c) => {
      const def = ROLE_DEFS.find((r) => r.key === key);
      return { ...c, [key]: Math.max(def.min, Math.min(def.max, c[key] + delta)) };
    });
  };

  const start = () => {
    if (!valid) return;
    const base = { type: 'start_game', mode, model, composition: comp };
    if (mode === 'human') {
      onStart({ ...base, human_name: name.trim() || '玩家', human_seat: 0 });
    } else {
      onStart(base);
    }
  };

  return (
    <div className="lobby">
      <div className="lobby__sky" aria-hidden="true">
        <span className="lobby__moon" />
        {Array.from({ length: 40 }).map((_, i) => (
          <span
            key={i}
            className="lobby__star"
            style={{
              left: `${(i * 53) % 100}%`,
              top: `${(i * 37) % 70}%`,
              animationDelay: `${(i % 7) * 0.4}s`,
              opacity: 0.2 + ((i * 13) % 60) / 100,
            }}
          />
        ))}
      </div>

      <div className="lobby__content lobby__content--wide">
        <div className="lobby__brand">
          <span className="lobby__kana">狼 · 夜</span>
          <h1 className="lobby__title">狼人殺</h1>
          <p className="lobby__tagline">多智能體 LLM 推理之夜</p>
        </div>

        <div className="lobby__card">
          <div className="lobby__grid">
            {/* 左欄:模式 / 名字 / 模型 */}
            <div className="lobby__col">
              <div className="lobby__field">
                <span className="lobby__label">選擇模式</span>
                <div className="mode-switch">
                  <button
                    className={`mode-opt ${mode === 'human' ? 'is-on' : ''}`}
                    onClick={() => setMode('human')}
                  >
                    <span className="mode-opt__icon">🎭</span>
                    <span className="mode-opt__name">真人對戰</span>
                    <span className="mode-opt__desc">你扮 1 號</span>
                  </button>
                  <button
                    className={`mode-opt ${mode === 'all_ai' ? 'is-on' : ''}`}
                    onClick={() => setMode('all_ai')}
                  >
                    <span className="mode-opt__icon">👁️</span>
                    <span className="mode-opt__name">純 AI 觀戰</span>
                    <span className="mode-opt__desc">旁觀 AI 廝殺</span>
                  </button>
                </div>
              </div>

              {mode === 'human' && (
                <label className="lobby__field">
                  <span className="lobby__label">你的名字</span>
                  <input
                    className="lobby__input"
                    value={name}
                    maxLength={12}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="輸入暱稱"
                  />
                </label>
              )}

              <div className="lobby__field">
                <span className="lobby__label">AI 模型</span>
                <div className="model-list">
                  {MODELS.map((m) => (
                    <button
                      key={m.key}
                      className={`model-opt ${model === m.key ? 'is-on' : ''}`}
                      onClick={() => setModel(m.key)}
                    >
                      <span className="model-opt__name">{m.name}</span>
                      <span className="model-opt__desc">{m.desc}</span>
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {/* 右欄:職業配置 */}
            <div className="lobby__col">
              <div className="lobby__field">
                <span className="lobby__label">職業配置</span>

                <div className="preset-row">
                  {PRESETS.map((p) => (
                    <button
                      key={p.key}
                      className={`btn btn--ghost ${sameComp(comp, p.comp) ? 'is-on' : ''}`}
                      onClick={() => setComp({ ...p.comp })}
                    >
                      {p.key}
                    </button>
                  ))}
                </div>

                <div className="role-steppers">
                  {ROLE_DEFS.map((r) => (
                    <div key={r.key} className="role-stepper">
                      <span className="role-stepper__name">{r.icon} {r.name}</span>
                      <div className="role-stepper__ctrl">
                        <button
                          className="btn btn--ghost step-btn"
                          onClick={() => setRole(r.key, -1)}
                          disabled={comp[r.key] <= r.min}
                        >
                          −
                        </button>
                        <b className="role-stepper__num">{comp[r.key]}</b>
                        <button
                          className="btn btn--ghost step-btn"
                          onClick={() => setRole(r.key, +1)}
                          disabled={comp[r.key] >= r.max}
                        >
                          ＋
                        </button>
                      </div>
                    </div>
                  ))}
                </div>

                <div className={`comp-summary ${valid ? '' : 'comp-summary--bad'}`}>
                  {valid
                    ? `共 ${total} 人 — 狼人 ${wolves} : 好人 ${good}`
                    : wolves >= good
                      ? '⚠️ 狼人不可 ≥ 好人'
                      : '⚠️ 總人數需在 4–12'}
                </div>
              </div>
            </div>
          </div>

          {/* 底部:開始 / Mock / 連線狀態 */}
          <div className="lobby__foot">
            <button
              className="btn btn--gold btn--lg"
              onClick={start}
              disabled={connection !== 'open' || !valid}
            >
              {connection === 'open' ? '開始遊戲' : '連線中⋯'}
            </button>
            <button className="btn btn--ghost lobby__mock" onClick={onMock}>
              ▶ 播放範例（Mock）
            </button>
            <div className="lobby__conn">
              <span className={`dot dot--${connection}`} />
              {connStatus(connection)}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function connStatus(c) {
  switch (c) {
    case 'open': return '已連線到伺服器';
    case 'connecting': return '連線中⋯';
    case 'closed': return '連線中斷，重試中⋯';
    default: return '尚未連線';
  }
}
