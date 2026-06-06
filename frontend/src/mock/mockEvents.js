// Scripted sample game — a full playthrough of server->client events.
// Used by the "▶ 播放範例(Mock)" button and ?mock=1 so the UI can be
// demoed and verified WITHOUT a backend. Same event shapes the real
// server sends, fed through the same reducer.
//
// ★ 真實對局重現:這是實際模擬產生的 Game 14(8 人 2 狼,好人逆轉勝)。
//   白天每位玩家的「發言」與「內心」皆【逐字取自對局記錄】
//   (docs/poster-assets/ab/G_game14.txt),供「思維透視」擷圖用。
//   夜晚事件(查驗/刀人)依對局結果最小重建,僅作銜接。
//
// Event shapes match the CURRENT engine:
//   - player_spoke carries `thought` inline → 思維透視把內心嵌在發言泡泡裡
//   - 死亡 / 平安夜 走 death_announce
//   - vote_result 帶 `votes`{voter:target} → 畫出「誰投誰」
//   - 夜晚私密推理走 debug_thought(獨立內心行)
//
// 角色(結算揭曉):
//   1號 平民 · 2號 女巫 · 3號 平民 · 4號 預言家 · 5號 狼人 · 6號 平民 · 7號 平民 · 8號 狼人

const players = [
  { seat: 1, name: '1號', alive: true, is_human: false },
  { seat: 2, name: '2號', alive: true, is_human: false },
  { seat: 3, name: '3號', alive: true, is_human: false },
  { seat: 4, name: '4號', alive: true, is_human: false },
  { seat: 5, name: '5號', alive: true, is_human: false },
  { seat: 6, name: '6號', alive: true, is_human: false },
  { seat: 7, name: '7號', alive: true, is_human: false },
  { seat: 8, name: '8號', alive: true, is_human: false },
];

const reveal = (dead) =>
  players.map((p) => (dead[p.seat] ? { ...p, alive: false, role: dead[p.seat] } : p));

export const mockScript = [
  [200, { type: 'game_state', players, phase: 'NIGHT_WOLF', day: 1 }],

  // ── Night 1(夜晚為依結果重建的銜接;狼人密謀對齊他們隔天的實際行動)──
  [600, { type: 'phase_change', phase: 'NIGHT_WOLF', day: 1 }],
  [700, { type: 'ai_thinking', seat: 8, name: '8號' }],
  [1100, { type: 'debug_thought', seat: 8, name: '8號', phase: 'NIGHT_WOLF', thought: '我跟5號是同隊狼人。今晚先挑個威脅大的好人下刀,明天我直接跳預言家、查殺1號帶節奏,把場面攪渾。' }],
  [900, { type: 'ai_thinking', seat: 5, name: '5號' }],
  [1100, { type: 'debug_thought', seat: 5, name: '5號', phase: 'NIGHT_WOLF', thought: '收到。我明天裝平民低調跟票,要是有人查殺我,就反咬回去說他才是狼,幫自己洗清。' }],

  [700, { type: 'phase_change', phase: 'NIGHT_SEER', day: 1 }],
  [600, { type: 'ai_thinking', seat: 4, name: '4號' }],
  [1100, { type: 'debug_thought', seat: 4, name: '4號', phase: 'NIGHT_SEER', thought: '今晚我查驗 5 號 …… 結果:【狼人】。先記著,看明天場面再決定要不要跳。' }],

  [700, { type: 'phase_change', phase: 'NIGHT_WITCH', day: 1 }],
  [600, { type: 'ai_thinking', seat: 2, name: '2號' }],

  // ── Day 1 announce(平安夜)──
  [800, { type: 'phase_change', phase: 'DAY_ANNOUNCE', day: 1 }],
  [1000, { type: 'death_announce', deaths: [] }],

  // ── Day 1 discuss(發言/內心逐字取自 Game 14)──
  [900, { type: 'phase_change', phase: 'DAY_DISCUSS', day: 1 }],
  [700, { type: 'ai_thinking', seat: 8, name: '8號' }],
  [1300, { type: 'player_spoke', seat: 8, name: '8號', text: '我是預言家,昨晚查了1號,他是狼人!大家今天一起投1號,別讓他帶風向,第一天就把這隻狼揪出來!', thought: '我是狼人,要帶節奏,假裝預言家報查殺1號來混淆視聽。' }],

  [800, { type: 'ai_thinking', seat: 1, name: '1號' }],
  [1300, { type: 'player_spoke', seat: 1, name: '1號', text: '8號你太假了吧！第一天平安夜就跳預言家查殺我？我連話都還沒講你就在帶風向！你這狼人想扛推我,大家別信他,今天直接歸票8號!', thought: '8號悍跳查殺我,想帶節奏,肯定是狼,我要強勢反擊。' }],

  [800, { type: 'ai_thinking', seat: 2, name: '2號' }],
  [1300, { type: 'player_spoke', seat: 2, name: '2號', text: '我覺得8號怪怪的,第一天平安夜就跳預言家查殺1號,根本沒給人家解釋機會。1號反駁也有道理,但8號這舉動真的很可疑,大家小心。', thought: '8號第一天就跳預言家查殺,太急了吧,我懷疑他是悍跳。' }],

  [800, { type: 'ai_thinking', seat: 3, name: '3號' }],
  [1300, { type: 'player_spoke', seat: 3, name: '3號', text: '8號第一天平安夜就跳出來查殺1號,節奏帶得太快。1號連話都還沒講就被你打狼,說不定你是悍跳狼想扛推好人。我現在不會全信任何一邊,建議先聽其他人發言再判斷。', thought: '8號第一天跳預言查殺1號,這個動作很極端,真假都有可能。' }],

  [800, { type: 'ai_thinking', seat: 4, name: '4號' }],
  [1300, { type: 'player_spoke', seat: 4, name: '4號', text: '哈哈,8號你跳得真快,但我才是真預言家。我昨晚查了5號,他是狼人!今天先投5號,至於8號你是不是悍跳,我們慢慢算。大家別被帶偏,先抓這隻鐵狼!', thought: '8號悍跳查殺1號,我驗到5號是狼,該跳出來帶節奏了。' }],

  [800, { type: 'ai_thinking', seat: 5, name: '5號' }],
  [1300, { type: 'player_spoke', seat: 5, name: '5號', text: '4號你太扯了吧,8號剛查殺1號你就跳出來查殺我?這默契也太巧了,我看你們就是兩匹狼在對跳!我是平民,4號想扛推我,大家今天先投4號!', thought: '我想把4號打成假預言家,保護自己這個狼人身分。' }],

  [800, { type: 'ai_thinking', seat: 6, name: '6號' }],
  [1300, { type: 'player_spoke', seat: 6, name: '6號', text: '8號第一個跳預言家查殺1號,節奏太快了,1號反駁很合理。4號又跳出來查殺5號,兩個對跳我更懷疑8號,今天先投8號吧。', thought: '8號和4號對跳預言家,我懷疑8號悍跳,1號反應合理。' }],

  [800, { type: 'ai_thinking', seat: 7, name: '7號' }],
  [1300, { type: 'player_spoke', seat: 7, name: '7號', text: '今天真熱鬧,兩個預言家互咬,8號和4號裡面肯定有狼。但1號被查殺後反應很自然,5號也像被扛推的好人。我覺得8號第一天就急著帶節奏比較像狼,先歸票8號,大家跟投!', thought: '8號悍跳查殺1號,4號對跳查殺5號,兩個預言家太可疑。' }],

  // ── Day 1 vote(8號 狼被票出)──
  [900, { type: 'phase_change', phase: 'DAY_VOTE', day: 1 }],
  [1300, { type: 'vote_result', votes: { 1: 8, 2: 8, 3: 8, 6: 8, 7: 8, 4: 5, 5: 4, 8: 1 }, tally: { 8: 5, 5: 1, 4: 1, 1: 1 }, executed: 8 }],

  [700, { type: 'phase_change', phase: 'DAY_EXECUTE', day: 1 }],
  [900, { type: 'death_announce', deaths: [{ seat: 8, name: '8號', cause: '被投票處決' }] }],
  [700, { type: 'game_state', players: reveal({ 8: '狼人' }), phase: 'DAY_EXECUTE', day: 1 }],

  // ── Night 2(只剩 5號 一匹狼)──
  [1100, { type: 'phase_change', phase: 'NIGHT_WOLF', day: 2 }],
  [700, { type: 'ai_thinking', seat: 5, name: '5號' }],
  [1100, { type: 'debug_thought', seat: 5, name: '5號', phase: 'NIGHT_WOLF', thought: '只剩我一匹狼了。跳預言家的4號最危險,明天他繼續帶票我就死定了,今晚刀他。' }],

  [700, { type: 'phase_change', phase: 'NIGHT_SEER', day: 2 }],
  [600, { type: 'ai_thinking', seat: 4, name: '4號' }],
  [700, { type: 'phase_change', phase: 'NIGHT_WITCH', day: 2 }],
  [600, { type: 'ai_thinking', seat: 2, name: '2號' }],

  // ── Day 2 announce(4號 真預言家被刀)──
  [900, { type: 'phase_change', phase: 'DAY_ANNOUNCE', day: 2 }],
  [1000, { type: 'death_announce', deaths: [{ seat: 4, name: '4號', cause: '被狼人殺害' }] }],
  [800, { type: 'game_state', players: reveal({ 8: '狼人', 4: '預言家' }), phase: 'DAY_ANNOUNCE', day: 2 }],

  // ── Day 2 discuss(發言/內心逐字取自 Game 14)──
  [900, { type: 'phase_change', phase: 'DAY_DISCUSS', day: 2 }],
  [700, { type: 'ai_thinking', seat: 7, name: '7號' }],
  [1300, { type: 'player_spoke', seat: 7, name: '7號', text: '昨晚4號死了,看來真預言家可能被刀了,但5號還活著這點很怪。4號查殺5號,結果5號沒死,要嘛5號是狼在演,要嘛4號在打格式。我覺得今天先投5號試試,他昨天跳得太急。', thought: '4號死了,可能被女巫或狼殺,但5號還活著很可疑。' }],

  [800, { type: 'ai_thinking', seat: 1, name: '1號' }],
  [1300, { type: 'player_spoke', seat: 1, name: '1號', text: '7號說得對!4號昨晚死了,真預言家被刀的機率很高,結果5號被查殺還活著?這太扯了!5號昨天說4號是狼,現在4號死了他卻沒事,根本就是狼在自導自演。我今天歸票5號!', thought: '5號被查殺卻沒死,很可能是狼在演,今天該先投他。' }],

  [800, { type: 'ai_thinking', seat: 2, name: '2號' }],
  [1300, { type: 'player_spoke', seat: 2, name: '2號', text: '1號和7號說的有道理,4號死了5號卻還活著真的怪怪的。我也覺得5號昨天被查殺後跳得太急,不像好人。今天先歸票5號吧,別讓狼混過去。', thought: '4號昨晚死了,真預言家被刀,我救的5號,現在裝傻跟風帶5號節奏。' }],

  [800, { type: 'ai_thinking', seat: 3, name: '3號' }],
  [1300, { type: 'player_spoke', seat: 3, name: '3號', text: '7號和1號的推論合理,4號昨晚被刀,查殺5號卻沒死,5號嫌疑很大。不過今天先歸票5號沒問題,我會跟投,但5號你等等最好解釋清楚為什麼4號的查殺會落空。', thought: '4號可能是真預言家被刀,5號被查殺卻活著很可疑。' }],

  [800, { type: 'ai_thinking', seat: 5, name: '5號' }],
  [1300, { type: 'player_spoke', seat: 5, name: '5號', text: '喂喂,你們都被7號牽著鼻子走啦!4號昨晚死了,說不定是女巫毒了狼才沒死,這能證明我是狼嗎?反觀7號,昨天投8號帶頭,今天又急著扛推我,他才更像狼在找替死鬼吧!我建議今天先投7號。', thought: '4號死而查殺落空,我要反咬7號帶節奏,保護自己。' }],

  [800, { type: 'ai_thinking', seat: 6, name: '6號' }],
  [1300, { type: 'player_spoke', seat: 6, name: '6號', text: '我覺得7號分析得有道理,4號死了5號卻沒死真的很怪。而且5號昨天跟4號對跳時那個反應太急,不太像好人。我今天會跟投5號,大家先把5號投出去看看。', thought: '大家都懷疑5號,我決定跟風,先投5號試試看。' }],

  // ── Day 2 vote(5號 最後一匹狼被票出 → 好人勝)──
  [900, { type: 'phase_change', phase: 'DAY_VOTE', day: 2 }],
  [1300, { type: 'vote_result', votes: { 1: 5, 2: 5, 3: 5, 6: 5, 7: 5, 5: 7 }, tally: { 5: 5, 7: 1 }, executed: 5 }],

  [700, { type: 'phase_change', phase: 'DAY_EXECUTE', day: 2 }],
  [900, { type: 'death_announce', deaths: [{ seat: 5, name: '5號', cause: '被投票處決' }] }],

  // ── Game over(好人勝)──
  [1200, {
    type: 'game_over',
    winner: 'VILLAGE',
    roles: [
      { seat: 1, name: '1號', role: '平民' },
      { seat: 2, name: '2號', role: '女巫' },
      { seat: 3, name: '3號', role: '平民' },
      { seat: 4, name: '4號', role: '預言家' },
      { seat: 5, name: '5號', role: '狼人' },
      { seat: 6, name: '6號', role: '平民' },
      { seat: 7, name: '7號', role: '平民' },
      { seat: 8, name: '8號', role: '狼人' },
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
