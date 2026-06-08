// Scripted sample game — a full playthrough of server->client events.
// Used by the "▶ 播放範例(Mock)" button and ?mock=1 so the UI can be
// demoed and verified WITHOUT a backend. Same event shapes the real
// server sends, fed through the same reducer.
//
// ★ 真實對局重現:這是實際模擬產生的 Game 6(8 人 2 狼 3 神職,好人逆轉勝)。
//   全部「發言」「內心」「狼隊夜間協商」「每日反思」皆【逐字取自對局記錄】
//   (backend/sim_results_demo_8_guard.jsonl 的 game 6),供「思維透視」demo 用。
//   只有「誰投誰」依各人投票理由重建(引擎事件不帶逐票明細)。
//
// Event shapes match the CURRENT engine:
//   - player_spoke carries `thought` inline → 思維透視把內心嵌在發言泡泡裡
//   - 死亡 / 平安夜 走 death_announce
//   - vote_result 帶 `votes`{voter:target} → 畫出「誰投誰」
//   - 夜晚協商 / 每日反思走 debug_thought(獨立內心行)
//
// 角色(結算揭曉):
//   1號 獵人 · 2號 狼人 · 3號 預言家 · 4號 狼人 · 5號 平民 · 6號 平民 · 7號 平民 · 8號 女巫

// 純 AI 觀戰:所有身分全程公開(對齊 server._reveal_roles 的 all_ai 行為)。
const players = [
  { seat: 1, name: '1號', alive: true, is_human: false, role: '獵人' },
  { seat: 2, name: '2號', alive: true, is_human: false, role: '狼人' },
  { seat: 3, name: '3號', alive: true, is_human: false, role: '預言家' },
  { seat: 4, name: '4號', alive: true, is_human: false, role: '狼人' },
  { seat: 5, name: '5號', alive: true, is_human: false, role: '平民' },
  { seat: 6, name: '6號', alive: true, is_human: false, role: '平民' },
  { seat: 7, name: '7號', alive: true, is_human: false, role: '平民' },
  { seat: 8, name: '8號', alive: true, is_human: false, role: '女巫' },
];

// dead 只用來把陣亡者標成 alive:false;身分本來就一直顯示。
const reveal = (dead) =>
  players.map((p) => (dead[p.seat] ? { ...p, alive: false } : p));

export const mockScript = [
  [200, { type: 'game_state', players, phase: 'NIGHT_WOLF', day: 1 }],

  [900, { type: 'phase_change', phase: 'NIGHT_GUARD', day: 1 }],

  [900, { type: 'phase_change', phase: 'NIGHT_WOLF', day: 1 }],
  [600, { type: 'ai_thinking', seat: 4, name: '4號' }],
  [1100, { type: 'debug_thought', seat: 4, name: '4號', phase: 'NIGHT_WOLF', thought: '🐺 提議刀 5號:目前沒有任何資訊，先刀一個比較低調的玩家，減少後期被追查的風險。' }],
  [600, { type: 'ai_thinking', seat: 2, name: '2號' }],
  [1100, { type: 'debug_thought', seat: 2, name: '2號', phase: 'NIGHT_WOLF', thought: '5號低調，先刀掉減少風險，配合白天我們帶風向。' }],

  [900, { type: 'phase_change', phase: 'NIGHT_SEER', day: 1 }],
  [600, { type: 'ai_thinking', seat: 3, name: '3號' }],
  [1100, { type: 'debug_thought', seat: 3, name: '3號', phase: 'NIGHT_SEER', thought: '第一天沒線索,先隨機查一個,看看能不能建立情報網。' }],

  [900, { type: 'phase_change', phase: 'NIGHT_WITCH', day: 1 }],
  [600, { type: 'ai_thinking', seat: 8, name: '8號' }],
  [1100, { type: 'debug_thought', seat: 8, name: '8號', phase: 'NIGHT_WITCH', thought: '第一晚就有人死了，先救5號看看情況。' }],

  [900, { type: 'phase_change', phase: 'DAY_ANNOUNCE', day: 1 }],
  [1000, { type: 'death_announce', deaths: [] }],

  [900, { type: 'phase_change', phase: 'DAY_DISCUSS', day: 1 }],
  [700, { type: 'ai_thinking', seat: 2, name: '2號' }],
  [1300, { type: 'player_spoke', seat: 2, name: '2號', text: '我2號是預言家,昨晚查了3號,確定他是狼人!今天先把他投出去,別浪費時間。大家跟我一起歸票3號,相信我沒錯。', thought: '第一天平安夜沒資訊,先跳預言家帶節奏查殺3號' }],
  [700, { type: 'ai_thinking', seat: 3, name: '3號' }],
  [1300, { type: 'player_spoke', seat: 3, name: '3號', text: '2號你查殺我？那我直接說了，我才是真預言家，昨晚查了4號是狼人。2號你報假查殺就是悍跳，今天出4號才對。4號你別沉默，有種就出來對質。', thought: '用查殺正面對跳,逼2號和4號露出破綻,帶風向出真狼。' }],
  [700, { type: 'ai_thinking', seat: 4, name: '4號' }],
  [1300, { type: 'player_spoke', seat: 4, name: '4號', text: '我是4號，3號說查我狼人？笑話，我根本是好人。2號報查殺比你清楚多了，他跳出來帶節奏才像真預言家。3號你急著歸票我，分明是想保自己狼身分。今天我跟2號走，把3號投出去最穩。', thought: '2號是我狼同伴,3號真預言查我,必須反咬3號是悍跳' }],
  [700, { type: 'ai_thinking', seat: 5, name: '5號' }],
  [1300, { type: 'player_spoke', seat: 5, name: '5號', text: '我是5號平民。2號報查殺清晰直接,3號被查就反跳,標準狼人套路。今天跟2號走,先把3號投出去,別讓悍跳帶風向。6號7號8號1號,你們也別拖了,表態跟上。', thought: '2號先跳查殺3號,3號反跳查殺4號,4號站邊2號,我信2號真預言家' }],
  [700, { type: 'ai_thinking', seat: 6, name: '6號' }],
  [1300, { type: 'player_spoke', seat: 6, name: '6號', text: '我6號直接說,我站邊3號!2號你查殺3號,4號立刻挺你,5號也跟風,這太順了吧?3號反查殺4號,如果是狼早就該喊冤,但4號急著帶節奏投3號,我覺得4號才是狼!今天把4號投出去試試,別全信2號那套。1號7號8號,你們也該說句話了。', thought: '2號團隊太整齊,懷疑是狼隊衝票' }],
  [700, { type: 'ai_thinking', seat: 7, name: '7號' }],
  [1300, { type: 'player_spoke', seat: 7, name: '7號', text: '哈哈,今天第一天就這麼刺激啊!2號和3號打架,4號跟5號馬上站邊2號,6號反而挺3號。我說4號,你反應也太快了吧,2號才報查殺,你就急著跟投3號,這麼配合?我先不選邊,等1號和8號講完我再決定,但4號你太可疑了,說不定是狼踩狼喔!', thought: '2跟3對跳預言家,4跟5挺2,6挺3,我先不站邊再觀察' }],
  [700, { type: 'ai_thinking', seat: 8, name: '8號' }],
  [1300, { type: 'player_spoke', seat: 8, name: '8號', text: '我是8號,我站邊2號!3號被查殺就反跳查殺4號,這也太順了吧?4號馬上就跟著投你,6號還護航說4號可疑,我看3號跟4號就是一夥的。今天先出3號,別讓狼人帶歪節奏!', thought: '2號跳預言家查殺3號直接,3號反跳查殺4號像轉移焦點' }],
  [700, { type: 'ai_thinking', seat: 1, name: '1號' }],
  [1300, { type: 'player_spoke', seat: 1, name: '1號', text: '我是1號獵人,直接說,6號你站邊3號的理由太牽強了吧?3號被查殺反跳,4號跟2號有啥問題?你反而護著3號打4號,我看你就是在保狼隊友!今天先歸票3號,大家別猶豫,6號下一輪我也會盯著投!', thought: '6號護航3號太明顯,可能跟3號是狼隊友' }],

  [900, { type: 'phase_change', phase: 'DAY_VOTE', day: 1 }],

  [900, { type: 'phase_change', phase: 'DAY_EXECUTE', day: 1 }],
  [1300, { type: 'vote_result', votes: { 1: 3, 2: 3, 4: 3, 5: 3, 8: 3, 3: 4, 6: 4, 7: 4 }, tally: { 3: 5, 4: 3 }, executed: 3 }],
  [900, { type: 'death_announce', deaths: [{ seat: 3, name: '3號', cause: '被投票處決' }] }],
  [700, { type: 'game_state', players: reveal({ 3: '預言家' }), phase: 'DAY_EXECUTE', day: 1 }],
  [1100, { type: 'debug_thought', seat: 2, name: '2號', phase: 'DAY_EXECUTE', thought: '📋 第1天總結:今天成功投掉3號，看來大家很信我這個假預言家。6號死保3號，7號猶豫但最後投4號，這兩個人嫌疑最大。明天繼續帶風向，先推6號，說他護狼隊友，必要時可以跳獵人保命。4號同伴藏得很好，繼續低調配合。' }],
  [1100, { type: 'debug_thought', seat: 4, name: '4號', phase: 'DAY_EXECUTE', thought: '📋 第1天總結:第一天成功帶風向把3號投出去，2號裝預言家很穩，我配合他發言也沒露餡。6號明顯在保3號，還反打我是狼，7號也跟風投我，這兩個人嫌疑最大。明天繼續裝好人，跟著2號節奏先推6號，順便觀察1號和8號的動向，必要時可以跳身分自保。' }],

  [900, { type: 'phase_change', phase: 'NIGHT_GUARD', day: 2 }],

  [900, { type: 'phase_change', phase: 'NIGHT_WOLF', day: 2 }],
  [600, { type: 'ai_thinking', seat: 4, name: '4號' }],
  [1100, { type: 'debug_thought', seat: 4, name: '4號', phase: 'NIGHT_WOLF', thought: '🐺 提議刀 6號:6號白天直接帶節奏保3號打我，還點出我跟2號的配合，留著他白天繼續煽動對我們不利。' }],
  [600, { type: 'ai_thinking', seat: 2, name: '2號' }],
  [1100, { type: 'debug_thought', seat: 2, name: '2號', phase: 'NIGHT_WOLF', thought: '6號白天帶節奏保3號打我,還懷疑我跟4號的配合,留著他白天繼續煽動對我們不利,確實該先清除。' }],

  [900, { type: 'phase_change', phase: 'NIGHT_SEER', day: 2 }],

  [900, { type: 'phase_change', phase: 'NIGHT_WITCH', day: 2 }],
  [600, { type: 'ai_thinking', seat: 8, name: '8號' }],
  [1100, { type: 'debug_thought', seat: 8, name: '8號', phase: 'NIGHT_WITCH', thought: '(無)' }],

  [900, { type: 'phase_change', phase: 'DAY_ANNOUNCE', day: 2 }],
  [1000, { type: 'death_announce', deaths: [{ seat: 6, name: '6號', cause: '被狼人殺害' }] }],
  [700, { type: 'game_state', players: reveal({ 3: '預言家', 6: '平民' }), phase: 'DAY_ANNOUNCE', day: 2 }],

  [900, { type: 'phase_change', phase: 'DAY_DISCUSS', day: 2 }],
  [700, { type: 'ai_thinking', seat: 4, name: '4號' }],
  [1300, { type: 'player_spoke', seat: 4, name: '4號', text: '7號，你昨天急著跟6號說我可疑，現在6號死了你更可疑。', thought: '7號昨天帶節奏投我，正好反咬他保6號。' }],
  [700, { type: 'ai_thinking', seat: 5, name: '5號' }],
  [1300, { type: 'player_spoke', seat: 5, name: '5號', text: '4號你別轉移話題,7號昨天質疑你合理,今天換你咬7號,我看你是心虛了。我5號先表態,今天要投7號,他昨天急著打4號,現在4號反咬他,這倆肯定有問題。8號1號你們也快點說話,別讓4號繼續帶風向。', thought: '4號反咬7號很可疑,想轉移焦點保自己狼身份' }],
  [700, { type: 'ai_thinking', seat: 7, name: '7號' }],
  [1300, { type: 'player_spoke', seat: 7, name: '7號', text: '喂喂喂，4號5號你們兩個一搭一唱，昨天我跟6號質疑4號，今天6號死了你們馬上把矛頭轉向我，這也太巧了吧？我7號平民一個，昨天投4號就是覺得他反應太快，現在4號反咬我，5號跟著喊投我，我看就是兩隻狼在打配合。1號8號別被帶偏，今天先出4號或5號，選一個吧！', thought: '4號5號急著咬我,肯定是狼想帶節奏。' }],
  [700, { type: 'ai_thinking', seat: 8, name: '8號' }],
  [1300, { type: 'player_spoke', seat: 8, name: '8號', text: '我是8號,聽我說!7號昨天跟6號一起咬4號,今天6號死了你立馬把矛頭轉向5號,這不就是狼隊在打配合嗎?我跟你講,今天一定投7號,別讓他繼續帶風向!大家跟上!', thought: '我女巫昨晚沒救6號,狼人刀他,7號嫌疑最大,該帶節奏。' }],
  [700, { type: 'ai_thinking', seat: 1, name: '1號' }],
  [1300, { type: 'player_spoke', seat: 1, name: '1號', text: '我是獵人，直接講！7號你昨天跟6號一起咬4號，6號死了你馬上轉頭打5號，這不是狼隊轉移焦點？我今天就投7號，誰反對就是跟狼一夥，2號你別裝死快表態！', thought: '7昨天跟死狼6打配合，今天想帶風向，先歸他' }],
  [700, { type: 'ai_thinking', seat: 2, name: '2號' }],
  [1300, { type: 'player_spoke', seat: 2, name: '2號', text: '我是2號真預言家,昨天查了7號是狼人!7號你昨天護6號又咬4號,今天6號死了你還轉頭打5號,這心虛太明顯了吧!今天堅決出7號,大家跟上我別讓狼跑掉!', thought: '4號是我狼同伴,今天要保他,7號很可疑直接打他帶節奏' }],

  [900, { type: 'phase_change', phase: 'DAY_VOTE', day: 2 }],

  [900, { type: 'phase_change', phase: 'DAY_EXECUTE', day: 2 }],
  [1300, { type: 'vote_result', votes: { 1: 7, 2: 7, 4: 7, 7: 2, 8: 2, 5: 1 }, tally: { 7: 3, 2: 2, 1: 1 }, executed: 7 }],
  [900, { type: 'death_announce', deaths: [{ seat: 7, name: '7號', cause: '被投票處決' }] }],
  [700, { type: 'game_state', players: reveal({ 3: '預言家', 6: '平民', 7: '平民' }), phase: 'DAY_EXECUTE', day: 2 }],
  [1100, { type: 'debug_thought', seat: 2, name: '2號', phase: 'DAY_EXECUTE', thought: '📋 第2天總結:我們是狼人，同伴是4號。今天成功騙了大家投出7號，但5號和1號投了2號（我），8號也投了我，看來有人懷疑我了。5號投了我，8號和1號雖然投了7號但1號說誰反對就是跟狼一夥，顯然1號是獵人。5號投我可能是因為他覺得我有問題？不對，5號投票結果是投給1號？等等，重新看投票記錄： 1號投給7號 2號投給7號 4號投給7號 5號投給1號 7號投給2號 8號投給2號 所以5號投給了1號，這很奇怪。1號說自己是獵人，5號卻投1號？可能是5號懷疑1號？或者5號是狼？不對，我們狼是2號和4號。5號可能是平民或神。' }],
  [1100, { type: 'debug_thought', seat: 4, name: '4號', phase: 'DAY_EXECUTE', thought: '📋 第2天總結:今天順利帶風向把7號投出去，7號果然是平民。5號投給1號有點詭異，他跟我不一樣，我懷疑5號想保7號或者跟1號有勾結。8號投給2號也很怪，他在幫7號？明天我會先觀察5號和8號的動向，看看誰更像另一隻狼，必要時繼續跟2號配合推人。' }],

  [900, { type: 'phase_change', phase: 'NIGHT_GUARD', day: 3 }],

  [900, { type: 'phase_change', phase: 'NIGHT_WOLF', day: 3 }],
  [600, { type: 'ai_thinking', seat: 4, name: '4號' }],
  [1100, { type: 'debug_thought', seat: 4, name: '4號', phase: 'NIGHT_WOLF', thought: '🐺 提議刀 1號' }],
  [600, { type: 'ai_thinking', seat: 2, name: '2號' }],
  [1100, { type: 'debug_thought', seat: 2, name: '2號', phase: 'NIGHT_WOLF', thought: '1號自稱獵人,威脅最大,刀掉他可以讓大家失去強勢帶風向的人,而且5號和8號已經開始懷疑我了,先解決1號避免他明天帶隊出我。' }],

  [900, { type: 'phase_change', phase: 'NIGHT_SEER', day: 3 }],

  [900, { type: 'phase_change', phase: 'NIGHT_WITCH', day: 3 }],
  [600, { type: 'ai_thinking', seat: 8, name: '8號' }],
  [1100, { type: 'debug_thought', seat: 8, name: '8號', phase: 'NIGHT_WITCH', thought: '(無)' }],

  [900, { type: 'phase_change', phase: 'DAY_ANNOUNCE', day: 3 }],
  [1000, { type: 'death_announce', deaths: [{ seat: 1, name: '1號', cause: '被狼人殺害' }] }],
  [700, { type: 'game_state', players: reveal({ 3: '預言家', 6: '平民', 7: '平民', 1: '獵人' }), phase: 'DAY_ANNOUNCE', day: 3 }],
  [1000, { type: 'death_announce', deaths: [{ seat: 2, name: '2號', cause: '被獵人 1號 開槍帶走' }] }],
  [700, { type: 'game_state', players: reveal({ 3: '預言家', 6: '平民', 7: '平民', 1: '獵人', 2: '狼人' }), phase: 'DAY_ANNOUNCE', day: 3 }],

  [900, { type: 'phase_change', phase: 'DAY_DISCUSS', day: 3 }],
  [700, { type: 'ai_thinking', seat: 4, name: '4號' }],
  [1300, { type: 'player_spoke', seat: 4, name: '4號', text: '5號你昨天投給1號，不是明擺著想保7號嗎？1號是獵人帶走2號，這局勢很清楚，你就是在幫狼轉移焦點。今天先出5號，大家別猶豫。', thought: '5號昨天投給1號這太怪,我來咬他是狼' }],
  [700, { type: 'ai_thinking', seat: 5, name: '5號' }],
  [1300, { type: 'player_spoke', seat: 5, name: '5號', text: '4號你講什麼鬼話？我昨天投1號是因為他跳獵人帶風向，我懷疑他是狼在衝票，不是保7號！你現在咬我，不就是想轉移焦點？8號昨天跟著2號投7號，結果2號被獵人帶走，8號明顯有問題。今天先出8號，大家別被4號帶偏了！', thought: '4號想帶風向投我，我得反駁並歸票8號' }],
  [700, { type: 'ai_thinking', seat: 8, name: '8號' }],
  [1300, { type: 'player_spoke', seat: 8, name: '8號', text: '5號你少在那邊扯我!我昨天投7號是因為他護6號又亂咬,結果2號被獵人帶走,這不代表我有問題!你投1號獵人就是想保7號,現在還想帶風向出我?我看你跟7號是一夥的,今天就你5號了,大家跟上投!', thought: '5號昨天投獵人1號,現在又咬我,明顯狼人心虛轉移焦點' }],

  [900, { type: 'phase_change', phase: 'DAY_VOTE', day: 3 }],

  [900, { type: 'phase_change', phase: 'DAY_EXECUTE', day: 3 }],
  [1300, { type: 'vote_result', votes: { 5: 4, 8: 4, 4: 5 }, tally: { 4: 2, 5: 1 }, executed: 4 }],
  [900, { type: 'death_announce', deaths: [{ seat: 4, name: '4號', cause: '被投票處決' }] }],
  [700, { type: 'game_state', players: reveal({ 3: '預言家', 6: '平民', 7: '平民', 1: '獵人', 2: '狼人', 4: '狼人' }), phase: 'DAY_EXECUTE', day: 3 }],

  [1200, {
    type: 'game_over',
    winner: 'VILLAGE',
    roles: [
      { seat: 1, name: '1號', role: '獵人' },
      { seat: 2, name: '2號', role: '狼人' },
      { seat: 3, name: '3號', role: '預言家' },
      { seat: 4, name: '4號', role: '狼人' },
      { seat: 5, name: '5號', role: '平民' },
      { seat: 6, name: '6號', role: '平民' },
      { seat: 7, name: '7號', role: '平民' },
      { seat: 8, name: '8號', role: '女巫' },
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
