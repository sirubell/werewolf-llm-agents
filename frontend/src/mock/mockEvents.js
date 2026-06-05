// Scripted sample game — a full playthrough of server->client events.
// Used by the "▶ 播放範例(Mock)" button and ?mock=1 so the UI can be
// demoed and verified WITHOUT a backend. Same event shapes the real
// server sends, fed through the same reducer.

// Each entry: [delayMsBeforeDispatch, event]
// Roles in this script (revealed at the end):
//   0 你(平民) 1 阿哲(狼人) 2 小柔(預言家) 3 大牛(女巫) 4 美玲(狼人) 5 老王(平民)

const players = [
  { seat: 0, name: '你', alive: true, is_human: true },
  { seat: 1, name: '阿哲', alive: true, is_human: false },
  { seat: 2, name: '小柔', alive: true, is_human: false },
  { seat: 3, name: '大牛', alive: true, is_human: false },
  { seat: 4, name: '美玲', alive: true, is_human: false },
  { seat: 5, name: '老王', alive: true, is_human: false },
];

export const mockScript = [
  [200, { type: 'game_state', players, phase: 'NIGHT_WOLF', day: 1 }],

  // ── Night 1 ──
  [600, { type: 'phase_change', phase: 'NIGHT_WOLF', day: 1 }],
  [700, { type: 'ai_thinking', seat: 1, name: '阿哲' }],
  [1100, { type: 'debug_thought', seat: 1, name: '阿哲', phase: 'NIGHT_WOLF', thought: '我跟美玲是狼。預言家最危險，但還沒跳，先殺看起來最會帶風向的老王，把好人領袖拔掉。' }],
  [900, { type: 'ai_thinking', seat: 4, name: '美玲' }],
  [1100, { type: 'debug_thought', seat: 4, name: '美玲', phase: 'NIGHT_WOLF', thought: '同意阿哲，刀老王。明天我就裝平民跟著投。' }],

  [700, { type: 'phase_change', phase: 'NIGHT_SEER', day: 1 }],
  [600, { type: 'ai_thinking', seat: 2, name: '小柔' }],
  [1100, { type: 'debug_thought', seat: 2, name: '小柔', phase: 'NIGHT_SEER', thought: '我是預言家，今晚查阿哲。直覺他位置很狼。' }],
  [600, { type: 'debug_thought', seat: 2, name: '小柔', phase: 'NIGHT_SEER', thought: '查驗結果：阿哲是【狼人】！明天我要不要跳？先看死人是誰。' }],

  [700, { type: 'phase_change', phase: 'NIGHT_WITCH', day: 1 }],
  [600, { type: 'ai_thinking', seat: 3, name: '大牛' }],
  [1100, { type: 'debug_thought', seat: 3, name: '大牛', phase: 'NIGHT_WITCH', thought: '我是女巫。今晚被刀的是老王。第一晚解藥留著還是用？老王發言通常很準，救他比較穩，這晚就解藥救人，毒藥先留。' }],

  // ── Day 1 announce ──
  [800, { type: 'phase_change', phase: 'DAY_ANNOUNCE', day: 1 }],
  [900, { type: 'death_announce', deaths: [] }],
  [1200, { type: 'player_spoke', seat: 3, name: '系統', text: '昨夜平安夜，無人死亡。' }],

  // ── Day 1 discuss ──
  [900, { type: 'phase_change', phase: 'DAY_DISCUSS', day: 1 }],
  [700, { type: 'ai_thinking', seat: 2, name: '小柔' }],
  [1300, { type: 'player_spoke', seat: 2, name: '小柔', text: '我跳預言家。昨晚我查的是 1 號阿哲，結果是狼人。今天請大家跟我投阿哲，平安夜代表女巫救了人，狼隊很急。' }],
  [600, { type: 'debug_thought', seat: 2, name: '小柔', phase: 'DAY_DISCUSS', thought: '直接報金水太冒險，先把阿哲的查殺甩出去施壓。' }],

  [700, { type: 'ai_thinking', seat: 1, name: '阿哲' }],
  [1300, { type: 'player_spoke', seat: 1, name: '阿哲', text: '小柔你血口噴人！我才是真預言家，昨晚我查的是 2 號你，你就是狼。大家別被她帶走，她急著跳就是心虛。' }],
  [600, { type: 'debug_thought', seat: 1, name: '阿哲', phase: 'DAY_DISCUSS', thought: '被查殺了，只能對跳硬咬她。把水攪渾，讓好人分不清誰真誰假。' }],

  [700, { type: 'ai_thinking', seat: 5, name: '老王' }],
  [1300, { type: 'player_spoke', seat: 5, name: '老王', text: '兩個預言家對跳。小柔的邏輯比較順，平安夜確實像女巫救人。阿哲反咬的時機太刻意，我傾向相信小柔。' }],

  [700, { type: 'ai_thinking', seat: 4, name: '美玲' }],
  [1300, { type: 'player_spoke', seat: 4, name: '美玲', text: '我是平民，我覺得不能急。萬一投錯真預言家就虧大了，建議再聽一輪發言。' }],
  [600, { type: 'debug_thought', seat: 4, name: '美玲', phase: 'DAY_DISCUSS', thought: '幫阿哲拖時間、製造猶豫，避免今天就把阿哲票出去。' }],

  [700, { type: 'ai_thinking', seat: 3, name: '大牛' }],
  [1300, { type: 'player_spoke', seat: 3, name: '大牛', text: '昨晚確實是我（女巫）用解藥救了人。狼隊第一晚就空刀，說明他們怕預言家。我站小柔，投阿哲。' }],

  // 你（seat 0）的發言
  [700, { type: 'ai_thinking', seat: 0, name: '你' }],
  [1300, { type: 'player_spoke', seat: 0, name: '你', text: '大牛跳女巫救人，邏輯通順我先信。阿哲一直閃躲不正面回應，我也覺得他最可疑。' }],

  // ── Day 1 vote ──
  [900, { type: 'phase_change', phase: 'DAY_VOTE', day: 1 }],
  [700, { type: 'player_spoke', seat: 0, name: '你', text: '我投阿哲。' }],
  [1200, { type: 'vote_result', tally: { 1: 4, 2: 2 }, executed: 1 }],

  [700, { type: 'phase_change', phase: 'DAY_EXECUTE', day: 1 }],
  [900, { type: 'death_announce', deaths: [{ seat: 1, name: '阿哲', cause: '被投票處決' }] }],
  [1100, { type: 'game_state', players: players.map((p) => p.seat === 1 ? { ...p, alive: false, role: '狼人' } : p), phase: 'DAY_EXECUTE', day: 1 }],
  [900, { type: 'player_spoke', seat: 5, name: '系統', text: '阿哲被票出，身分為【狼人】。好人陣營扳回一城！' }],

  // ── Night 2 ──
  [1100, { type: 'phase_change', phase: 'NIGHT_WOLF', day: 2 }],
  [700, { type: 'ai_thinking', seat: 4, name: '美玲' }],
  [1100, { type: 'debug_thought', seat: 4, name: '美玲', phase: 'NIGHT_WOLF', thought: '只剩我一匹狼了，必須刀掉預言家小柔，不然明天她繼續帶票我就死定了。' }],

  [700, { type: 'phase_change', phase: 'NIGHT_SEER', day: 2 }],
  [600, { type: 'ai_thinking', seat: 2, name: '小柔' }],
  [1100, { type: 'debug_thought', seat: 2, name: '小柔', phase: 'NIGHT_SEER', thought: '今晚查美玲，她白天那句拖時間很狼。' }],
  [600, { type: 'debug_thought', seat: 2, name: '小柔', phase: 'NIGHT_SEER', thought: '結果：美玲是【狼人】！如果我活到天亮一定要報出來。' }],

  [700, { type: 'phase_change', phase: 'NIGHT_WITCH', day: 2 }],
  [600, { type: 'ai_thinking', seat: 3, name: '大牛' }],
  [1100, { type: 'debug_thought', seat: 3, name: '大牛', phase: 'NIGHT_WITCH', thought: '解藥用過了。被刀的是小柔（預言家）⋯⋯我救不了她。毒藥要不要對美玲開？我沒實錘，先不亂毒。' }],

  // ── Day 2 announce ──
  [900, { type: 'phase_change', phase: 'DAY_ANNOUNCE', day: 2 }],
  [900, { type: 'death_announce', deaths: [{ seat: 2, name: '小柔', cause: '被狼人殺害' }] }],
  [1100, { type: 'game_state', players: players.map((p) => p.seat === 1 ? { ...p, alive: false, role: '狼人' } : p.seat === 2 ? { ...p, alive: false, role: '預言家' } : p), phase: 'DAY_ANNOUNCE', day: 2 }],
  [900, { type: 'player_spoke', seat: 0, name: '系統', text: '昨夜，2 號小柔（預言家）倒下了。' }],

  // ── Day 2 discuss ──
  [900, { type: 'phase_change', phase: 'DAY_DISCUSS', day: 2 }],
  [700, { type: 'ai_thinking', seat: 3, name: '大牛' }],
  [1300, { type: 'player_spoke', seat: 3, name: '大牛', text: '預言家被刀，說明狼還在場上而且怕她。剩下的可疑位就是昨天幫阿哲說話的美玲。我女巫實心話，今天就投美玲！' }],
  [700, { type: 'ai_thinking', seat: 4, name: '美玲' }],
  [1300, { type: 'player_spoke', seat: 4, name: '美玲', text: '大牛你冷靜點！沒有任何證據就咬我？小柔都死了死無對證，你會不會才是狼想嫁禍？' }],
  [600, { type: 'debug_thought', seat: 4, name: '美玲', phase: 'DAY_DISCUSS', thought: '反咬女巫是我唯一活路，把票拉到大牛身上。' }],
  [700, { type: 'ai_thinking', seat: 5, name: '老王' }],
  [1300, { type: 'player_spoke', seat: 5, name: '老王', text: '昨天美玲就一直拖時間護阿哲，現在又急著反咬女巫。狼味太重了，我投美玲。' }],

  [700, { type: 'ai_thinking', seat: 0, name: '你' }],
  [1300, { type: 'player_spoke', seat: 0, name: '你', text: '老王分析得有道理，美玲昨天就一直護阿哲，現在又急著反咬女巫，太刻意了。' }],

  // ── Day 2 vote ──
  [900, { type: 'phase_change', phase: 'DAY_VOTE', day: 2 }],
  [700, { type: 'player_spoke', seat: 0, name: '你', text: '我投美玲。' }],
  [1200, { type: 'vote_result', tally: { 4: 3, 3: 1 }, executed: 4 }],

  [700, { type: 'phase_change', phase: 'DAY_EXECUTE', day: 2 }],
  [900, { type: 'death_announce', deaths: [{ seat: 4, name: '美玲', cause: '被投票處決' }] }],

  // ── Game over ──
  [1200, {
    type: 'game_over',
    winner: 'VILLAGE',
    roles: [
      { seat: 0, name: '你', role: '平民' },
      { seat: 1, name: '阿哲', role: '狼人' },
      { seat: 2, name: '小柔', role: '預言家' },
      { seat: 3, name: '大牛', role: '女巫' },
      { seat: 4, name: '美玲', role: '狼人' },
      { seat: 5, name: '老王', role: '平民' },
    ],
  }],
];

// Play the script through `dispatch`, with the scripted inter-event delays.
// Returns a stop() function to cancel.
export function playMock(dispatch, { onDone } = {}) {
  let i = 0;
  let timer = null;
  let cancelled = false;

  function step() {
    if (cancelled) return;
    if (i >= mockScript.length) {
      onDone?.();
      return;
    }
    const [delay, event] = mockScript[i++];
    timer = setTimeout(() => {
      if (cancelled) return;
      dispatch(event);
      step();
    }, delay);
  }

  step();

  return () => {
    cancelled = true;
    clearTimeout(timer);
  };
}
