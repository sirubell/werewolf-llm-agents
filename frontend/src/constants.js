// Shared display constants & helpers. Pure presentation — no game logic.

export const PHASE = {
  LOBBY: 'LOBBY',
  NIGHT_GUARD: 'NIGHT_GUARD',
  NIGHT_WOLF: 'NIGHT_WOLF',
  NIGHT_SEER: 'NIGHT_SEER',
  NIGHT_WITCH: 'NIGHT_WITCH',
  DAY_ANNOUNCE: 'DAY_ANNOUNCE',
  DAY_DISCUSS: 'DAY_DISCUSS',
  DAY_VOTE: 'DAY_VOTE',
  DAY_EXECUTE: 'DAY_EXECUTE',
  GAME_OVER: 'GAME_OVER',
};

const NIGHT_PHASES = new Set([
  PHASE.NIGHT_GUARD,
  PHASE.NIGHT_WOLF,
  PHASE.NIGHT_SEER,
  PHASE.NIGHT_WITCH,
]);

export function isNight(phase) {
  return NIGHT_PHASES.has(phase);
}

// Map a raw phase + day number to a friendly Traditional-Chinese label.
export function phaseLabel(phase, day) {
  const d = day && day > 0 ? `第 ${day} 天` : '';
  switch (phase) {
    case PHASE.LOBBY:
      return { kana: '集結', main: '等待開始', sub: '玩家入座' };
    case PHASE.NIGHT_GUARD:
      return { kana: '夜 · 守', main: `${d} 夜晚`, sub: '守衛守護一名玩家' };
    case PHASE.NIGHT_WOLF:
      return { kana: '夜 · 狼', main: `${d} 夜晚`, sub: '狼人睜眼，選擇獵物' };
    case PHASE.NIGHT_SEER:
      return { kana: '夜 · 預', main: `${d} 夜晚`, sub: '預言家查驗身分' };
    case PHASE.NIGHT_WITCH:
      return { kana: '夜 · 巫', main: `${d} 夜晚`, sub: '女巫決定解藥與毒藥' };
    case PHASE.DAY_ANNOUNCE:
      return { kana: '曉', main: `${d} 天亮了`, sub: '公布昨夜結果' };
    case PHASE.DAY_DISCUSS:
      return { kana: '議', main: `${d} 討論`, sub: '輪流發言、互相推理' };
    case PHASE.DAY_VOTE:
      return { kana: '裁', main: `${d} 投票階段`, sub: '票選出局者' };
    case PHASE.DAY_EXECUTE:
      return { kana: '決', main: `${d} 處決`, sub: '執行投票結果' };
    case PHASE.GAME_OVER:
      return { kana: '終', main: '遊戲結束', sub: '真相揭曉' };
    default:
      return { kana: '？', main: phase || '未知階段', sub: '' };
  }
}

// Role display metadata. Roles arrive in Chinese from the backend.
export const ROLES = {
  狼人: { icon: '🐺', label: '狼人', team: 'WOLF', color: 'var(--blood)' },
  預言家: { icon: '🔮', label: '預言家', team: 'VILLAGE', color: 'var(--silver)' },
  女巫: { icon: '⚗️', label: '女巫', team: 'VILLAGE', color: 'var(--jade)' },
  獵人: { icon: '🏹', label: '獵人', team: 'VILLAGE', color: 'var(--jade)' },
  守衛: { icon: '🛡️', label: '守衛', team: 'VILLAGE', color: 'var(--silver)' },
  平民: { icon: '👤', label: '平民', team: 'VILLAGE', color: 'var(--fog-dim)' },
};

export function roleMeta(role) {
  return (
    ROLES[role] || { icon: '❔', label: role || '未知', team: '', color: 'var(--fog-faint)' }
  );
}

export const WINNER_LABEL = {
  WOLF: '狼人陣營勝利',
  VILLAGE: '好人陣營勝利',
};
