import { useCallback, useEffect, useReducer, useRef, useState } from 'react';
import './App.css';

import { initialState, reducer } from './state.js';
import { createWsClient } from './ws.js';
import { isNight, WINNER_LABEL } from './constants.js';
import { playMock } from './mock/mockEvents.js';

import Lobby from './components/Lobby.jsx';
import PhaseBanner from './components/PhaseBanner.jsx';
import PlayerGrid from './components/PlayerGrid.jsx';
import SpeechLog from './components/SpeechLog.jsx';
import ActionPanel from './components/ActionPanel.jsx';
import DeathSplash from './components/DeathSplash.jsx';
import GameOverOverlay from './components/GameOverOverlay.jsx';

export default function App() {
  const [state, dispatch] = useReducer(reducer, initialState);
  const [debugOpen, setDebugOpen] = useState(false);
  const [mockMode, setMockMode] = useState(false);
  const [reviewMode, setReviewMode] = useState(false); // 結算後回顧思維,暫時收起結算畫面

  const wsRef = useRef(null);
  const stopMockRef = useRef(null);

  // ── 暫停 + 節奏佇列 ──
  // 所有事件先進佇列,由 ticker 依「事件類型 + 發言字數」間隔逐一播放,
  // 讓評審跟得上(即使 API 回很快也不會一閃而過)。死亡仍自動暫停。
  const [paused, setPaused] = useState(false);
  const [queued, setQueued] = useState(0);
  const pausedRef = useRef(false);
  const queueRef = useRef([]);
  const drainTimer = useRef(null);

  const syncQueued = () => setQueued(queueRef.current.length);

  const applyEvent = useCallback((event) => {
    dispatch(event);
    // 有人死亡時自動暫停,讓玩家看清楚(點「繼續」或按空白鍵恢復)
    if (event.type === 'death_announce' && event.deaths && event.deaths.length) {
      pausedRef.current = true;
      setPaused(true);
    }
  }, []);

  // 播完一個事件後,停留多久再播下一個
  const tick = useCallback(() => {
    drainTimer.current = null;
    if (pausedRef.current) return;
    const ev = queueRef.current.shift();
    syncQueued();
    if (!ev) return;
    applyEvent(ev); // 可能因 death_announce 自動暫停
    if (pausedRef.current) return; // 暫停了就停在這,等 resume
    if (queueRef.current.length) {
      drainTimer.current = setTimeout(tick, pacingDelay(ev));
    }
  }, [applyEvent]);

  const kick = useCallback(() => {
    if (pausedRef.current || drainTimer.current) return;
    if (queueRef.current.length) drainTimer.current = setTimeout(tick, 0);
  }, [tick]);

  const handleEvent = useCallback((event) => {
    queueRef.current.push(event);
    syncQueued();
    kick();
  }, [kick]);

  const resume = useCallback(() => {
    pausedRef.current = false;
    setPaused(false);
    kick();
  }, [kick]);

  const pause = useCallback(() => {
    pausedRef.current = true;
    setPaused(true);
    if (drainTimer.current) {
      clearTimeout(drainTimer.current);
      drainTimer.current = null;
    }
  }, []);

  const clearQueue = () => {
    if (drainTimer.current) {
      clearTimeout(drainTimer.current);
      drainTimer.current = null;
    }
    queueRef.current = [];
    pausedRef.current = false;
    setPaused(false);
    setQueued(0);
  };

  // ── WebSocket lifecycle (skipped entirely in mock mode) ──
  useEffect(() => {
    const wantMock = new URLSearchParams(window.location.search).has('mock');
    if (wantMock) {
      startMock();
      return;
    }

    const client = createWsClient({
      onMessage: (event) => handleEvent(event),
      onStatus: (status) => dispatch({ type: 'CONNECTION', status }),
    });
    wsRef.current = client;
    client.connect();
    return () => client.close();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // ── 鍵盤:D 切換思維透視、空白鍵暫停/繼續 ──
  useEffect(() => {
    const onKey = (e) => {
      if (isTyping(e)) return;
      if (e.key.toLowerCase() === 'd') {
        setDebugOpen((v) => !v);
      } else if (e.key === ' ') {
        e.preventDefault();
        pausedRef.current ? resume() : pause();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [resume, pause]);

  const send = useCallback((obj) => {
    if (mockMode) return; // mock is one-way; ignore outgoing
    wsRef.current?.send(obj);
  }, [mockMode]);

  function startMock() {
    setMockMode(true);
    setDebugOpen(true); // 範例播放自動開啟思維透視,方便展示/擷圖內心話
    clearQueue();
    dispatch({ type: 'RESET' });
    dispatch({ type: 'CONNECTION', status: 'open' });
    stopMockRef.current?.();
    // 讓 mock 也走暫停/佇列機制
    stopMockRef.current = playMock(handleEvent);
  }

  function restart() {
    stopMockRef.current?.();
    setMockMode(false);
    setReviewMode(false);
    clearQueue();
    dispatch({ type: 'RESET' });
    dispatch({ type: 'TOGGLE_SCREEN', screen: 'lobby' });
    if (!mockMode) wsRef.current?.connect();
  }

  // ── Human action senders ──
  const handleSpeech = (text) => {
    send({ type: 'human_speech', text });
    dispatch({ type: 'CLEAR_PENDING' });
  };
  const handleVote = (target) => {
    send({ type: 'human_vote', target });
    dispatch({ type: 'CLEAR_PENDING' });
  };
  const handleNight = (payload) => {
    send({ type: 'human_night_action', ...payload });
    dispatch({ type: 'CLEAR_PENDING' });
  };

  const night = isNight(state.phase);

  // ── Render ──
  if (state.screen === 'lobby') {
    return (
      <>
        <Lobby
          connection={state.connection}
          onStart={(msg) => send(msg)}
          onMock={startMock}
        />
        {state.lastError && (
          <ErrorToast
            message={state.lastError}
            onClose={() => dispatch({ type: 'CLEAR_ERROR' })}
          />
        )}
      </>
    );
  }

  return (
    <div className={`stage ${night ? 'stage--night' : 'stage--day'}`}>
      <div className="stage__aurora" aria-hidden="true" />

      <PhaseBanner phase={state.phase} day={state.day} />

      {mockMode && <div className="mock-badge">範例播放中 · MOCK</div>}

      {/* 暫停 / 繼續 控制 */}
      <div className="ctrl-cluster">
        <button
          className={`ctrl-btn ${paused ? 'ctrl-btn--on' : ''}`}
          onClick={() => (paused ? resume() : pause())}
          title="空白鍵"
        >
          {paused ? `▶ 繼續${queued ? `（${queued}）` : ''}` : '⏸ 暫停'}
        </button>
        <button
          className={`ctrl-btn ${debugOpen ? 'ctrl-btn--on' : ''}`}
          onClick={() => setDebugOpen((v) => !v)}
          title="D 鍵"
        >
          🧠 思維透視
        </button>
      </div>

      {paused && <div className="pause-veil" aria-hidden="true" />}

      <main className="stage__main">
        <div className="stage__table">
          <PlayerGrid
            players={state.players}
            thinkingSeat={state.thinkingSeat}
            speakingSeat={state.speakingSeat}
          />
        </div>

        <SpeechLog
          log={state.log}
          players={state.players}
          showThoughts={debugOpen}
        />
      </main>

      <footer className="stage__foot">
        <ActionPanel
          request={mockMode ? null : state.pendingAction}
          players={state.players}
          onSpeech={handleSpeech}
          onVote={handleVote}
          onNight={handleNight}
        />
      </footer>

      <DeathSplash
        splash={state.deathSplash}
        onDismiss={() => {
          dispatch({ type: 'DISMISS_DEATH_SPLASH' });
          resume();
        }}
      />

      {state.screen === 'over' && !reviewMode && (
        <GameOverOverlay
          result={state.result}
          onRestart={restart}
          onReview={() => {
            setReviewMode(true);
            setDebugOpen(true);
          }}
        />
      )}

      {state.screen === 'over' && reviewMode && (
        <div className="review-bar">
          <span className="review-bar__label">
            🏁 {WINNER_LABEL[state.result?.winner] || '遊戲結束'}
          </span>
          <button className="ctrl-btn" onClick={() => setReviewMode(false)}>
            再看結果
          </button>
          <button className="ctrl-btn ctrl-btn--on" onClick={restart}>
            ↺ 再來一局
          </button>
        </div>
      )}

      {state.lastError && (
        <ErrorToast
          message={state.lastError}
          onClose={() => dispatch({ type: 'CLEAR_ERROR' })}
        />
      )}
    </div>
  );
}

function ErrorToast({ message, onClose }) {
  useEffect(() => {
    const t = setTimeout(onClose, 5000);
    return () => clearTimeout(t);
  }, [onClose]);
  return (
    <div className="toast toast--error" onClick={onClose}>
      ⚠️ {message}
    </div>
  );
}

function isTyping(e) {
  const t = e.target;
  return (
    t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable)
  );
}

// 播放節奏:每個事件播完後停留的毫秒數。調 PACE_SCALE 可整體放慢/加快。
const PACE_SCALE = 1;
function pacingDelay(ev) {
  let d;
  switch (ev?.type) {
    case 'player_spoke': // 發言依字數拉長,給時間閱讀
      d = Math.min(3200, Math.max(1300, (ev.text || '').length * 65));
      break;
    case 'vote_result':
      d = 2000;
      break;
    case 'phase_change':
      d = 750;
      break;
    case 'ai_thinking':
      d = 450;
      break;
    case 'death_announce': // 會自動暫停,不需額外停留
    case 'debug_thought': // 只在思維面板,毋須停留
    case 'game_over':
      d = 0;
      break;
    default:
      d = 300;
  }
  return d * PACE_SCALE;
}
