// Reducer: server event -> UI state. The frontend is a dumb renderer;
// every change to what's on screen flows through here.

import { PHASE } from './constants.js';

let _logSeq = 0;
const logId = () => `l${_logSeq++}`;

export const initialState = {
  connection: 'idle', // idle | connecting | open | closed
  screen: 'lobby', // lobby | game | over

  // Game snapshot
  players: [], // [{seat,name,alive,is_human,role?}]
  phase: PHASE.LOBBY,
  day: 0,

  // Transient indicators
  thinkingSeat: null, // seat currently "thinking"
  speakingSeat: null, // seat that most recently spoke

  // Feed of speeches + system announcements (chronological)
  log: [], // [{id, kind:'speech'|'system'|'death'|'vote', ...}]

  // Latest death announcement (for the splash overlay)
  deathSplash: null, // {deaths:[...], id} | null

  // Pending human action request
  pendingAction: null, // {kind, options, context} | null

  // End game
  result: null, // {winner, roles:[...]}

  lastError: null,
};

function upsertPlayers(prev, incoming) {
  // Merge by seat so a partial snapshot doesn't blow away known data.
  if (!incoming || incoming.length === 0) return prev;
  const bySeat = new Map(prev.map((p) => [p.seat, p]));
  for (const np of incoming) {
    const old = bySeat.get(np.seat) || {};
    bySeat.set(np.seat, { ...old, ...np });
  }
  return [...bySeat.values()].sort((a, b) => a.seat - b.seat);
}

function markDead(players, deaths) {
  const dead = new Set(deaths.map((d) => d.seat));
  return players.map((p) => (dead.has(p.seat) ? { ...p, alive: false } : p));
}

export function reducer(state, action) {
  switch (action.type) {
    // ── Local control actions ──
    case 'CONNECTION':
      return { ...state, connection: action.status };

    case 'RESET':
      return { ...initialState, connection: state.connection };

    case 'TOGGLE_SCREEN':
      return { ...state, screen: action.screen };

    case 'DISMISS_DEATH_SPLASH':
      return { ...state, deathSplash: null };

    case 'CLEAR_ERROR':
      return { ...state, lastError: null };

    // ── Server events ──
    case 'game_state': {
      const players = upsertPlayers(state.players, action.players);
      const screen = action.phase === PHASE.GAME_OVER ? 'over' : 'game';
      return {
        ...state,
        players,
        phase: action.phase ?? state.phase,
        day: action.day ?? state.day,
        screen: state.screen === 'lobby' ? screen : state.screen === 'over' ? 'over' : screen,
      };
    }

    case 'phase_change': {
      const label = phaseAnnounce(action.phase, action.day);
      return {
        ...state,
        phase: action.phase,
        day: action.day ?? state.day,
        thinkingSeat: null,
        speakingSeat: null,
        // A new phase usually voids any stale pending request unless re-issued.
        log: label
          ? [...state.log, { id: logId(), kind: 'system', text: label }]
          : state.log,
        screen: action.phase === PHASE.GAME_OVER ? 'over' : 'game',
      };
    }

    case 'ai_thinking':
      return { ...state, thinkingSeat: action.seat };

    case 'player_spoke':
      return {
        ...state,
        thinkingSeat: state.thinkingSeat === action.seat ? null : state.thinkingSeat,
        speakingSeat: action.seat,
        log: [
          ...state.log,
          {
            id: logId(),
            kind: 'speech',
            seat: action.seat,
            name: action.name,
            text: action.text,
            thought: action.thought || '', // 內心話,與發言一起呈現(思維透視)
          },
        ],
      };

    case 'death_announce': {
      const deaths = action.deaths || [];
      const splashId = logId();
      return {
        ...state,
        players: markDead(state.players, deaths),
        deathSplash: deaths.length ? { id: splashId, deaths } : state.deathSplash,
        log: [
          ...state.log,
          { id: logId(), kind: 'death', deaths },
        ],
      };
    }

    case 'vote_result':
      return {
        ...state,
        // 被投票處決者也要標記死亡(夜晚死亡走 death_announce,投票死亡走這裡)
        players:
          action.executed != null
            ? markDead(state.players, [{ seat: action.executed }])
            : state.players,
        log: [
          ...state.log,
          {
            id: logId(),
            kind: 'vote',
            votes: action.votes || {}, // {voter_seat: target_seat} 誰投誰
            tally: action.tally || {},
            executed: action.executed ?? null,
          },
        ],
      };

    case 'request_human_action':
      return {
        ...state,
        pendingAction: {
          kind: action.kind,
          options: action.options || [],
          context: action.context || '',
          // 女巫專用旗標:務必透傳,否則 WitchForm 會誤判兩瓶都不可用
          heal_available: action.heal_available,
          poison_available: action.poison_available,
          victim_name: action.victim_name,
        },
      };

    case 'CLEAR_PENDING':
      return { ...state, pendingAction: null };

    case 'debug_thought':
      // 內心話併入議事紀錄時間軸(反思、投票理由、夜晚行動…),由 SpeechLog 依開關顯示
      return {
        ...state,
        log: [
          ...state.log,
          {
            id: logId(),
            kind: 'thought',
            seat: action.seat,
            name: action.name,
            phase: action.phase,
            thought: action.thought,
          },
        ],
      };

    case 'game_over': {
      const players = upsertPlayers(
        state.players,
        (action.roles || []).map((r) => ({ ...r, alive: undefined })),
      );
      return {
        ...state,
        phase: PHASE.GAME_OVER,
        screen: 'over',
        thinkingSeat: null,
        speakingSeat: null,
        pendingAction: null,
        result: { winner: action.winner, roles: action.roles || [] },
        players,
      };
    }

    case 'error':
      return { ...state, lastError: action.message || '發生未知錯誤' };

    default:
      return state;
  }
}

// Short system-line text for a phase change, shown inline in the log.
function phaseAnnounce(phase, day) {
  const d = day && day > 0 ? `第 ${day} 天` : '';
  switch (phase) {
    case PHASE.NIGHT_WOLF:
      return `🌙 ${d} 入夜，全員閉眼`;
    case PHASE.DAY_ANNOUNCE:
      return `🌅 ${d} 天亮了`;
    case PHASE.DAY_DISCUSS:
      return `💬 ${d} 進入討論`;
    case PHASE.DAY_VOTE:
      return `🗳️ ${d} 開始投票`;
    case PHASE.DAY_EXECUTE:
      return `⚖️ ${d} 執行處決`;
    default:
      return null;
  }
}
