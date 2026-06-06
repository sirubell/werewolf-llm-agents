"""所有繁體中文 prompt 模板。"""
from __future__ import annotations

from .models import ROLE_ZH, TEAM_ZH, GameState, Player, Role

ROLE_RULES = {
    Role.WOLF: "你是狼人。每晚和同伴一起殺一名玩家。白天要假裝好人,誤導大家、保護同伴。",
    Role.SEER: "你是預言家。每晚可以查驗一名玩家是『好人』或『狼人』。你的查驗結果是好人方最重要的情報,但跳出來也會被狼人盯上。",
    Role.WITCH: "你是女巫。你有一瓶解藥(可救當晚被殺的人)和一瓶毒藥(可毒死一人),整局各限用一次。",
    Role.HUNTER: "你是獵人。當你被狼人殺死或被投票出局時,可以開槍帶走場上一名玩家(但若是被女巫毒死則無法開槍)。",
    Role.GUARD: "你是守衛。每晚可守護一名玩家使其當晚免於狼刀,但不可連續兩晚守同一人;若你守的人同時被女巫解藥救,會『同守同救』反而死亡。",
    Role.VILLAGER: "你是平民,沒有特殊能力。靠觀察發言與投票推理出狼人。",
}


# ── Prompt 重排:靜態在前(可跨呼叫共用 → 提升 LLM context cache 命中)、動態在後 ──
# 第 1 層:全域語言/行為規則(所有呼叫、所有玩家共用)
LANG_RULES = ("你正在玩桌遊「狼人殺」,全程使用繁體中文,"
              "請保持簡短、口語、像真人玩家在講話。")


def _role_identity(player: Player) -> str:
    """第 2~3 層:角色規則(同角色共用)+ 玩家身分/性格(同玩家整場共用)。"""
    extra = "\n切記:你絕對不可以承認自己是狼人,要全程假裝成好人。" if player.role == Role.WOLF else ""
    persona = f"你的性格:{player.personality}。" if player.personality else ""
    return (
        f"{ROLE_RULES[player.role]}{extra}\n"
        f"你是「{player.name}」,身分是{ROLE_ZH[player.role]},屬於{TEAM_ZH[player.team]}。{persona}"
    )


def system_prompt(player: Player) -> str:
    """非發言類(投票/夜晚/反思)的 system:全域 → 角色+身分。動態局勢放在各自的 user prompt。"""
    return f"{LANG_RULES}\n{_role_identity(player)}"


def _context(player: Player, state: GameState) -> str:
    alive = "、".join(p.name for p in state.alive_players())
    # 公開 log 取最近 15 行(當天即時細節);長期記憶靠下面的私人筆記累積,兩者互補
    log = "\n".join(state.public_log[-15:]) or "(目前沒有公開資訊)"
    mem = "\n".join(player.memory) or "(無)"
    return (
        f"目前是第 {state.day} 天。存活玩家:{alive}\n"
        f"【公開資訊(最近)】\n{log}\n"
        f"【你的私人筆記(整場累積:角色情報、你說過的話、每日總結)】\n{mem}"
    )


def wolf_discuss_prompt(player: Player, state: GameState, teammates: str) -> str:
    return (
        f"{_context(player, state)}\n\n"
        f"現在是夜晚,狼人們正在『商量』今晚要殺誰。你的同伴:{teammates or '(無)'}。\n"
        f"提出你『建議』襲擊的對象與簡短理由(例如:對好人威脅最大、可能是預言家、很會帶節奏)。\n"
        f"這只是討論提議,最後由其中一人拍板;不可提議同伴或你自己。\n"
        f"嚴格依照格式輸出:\n思考: <一句你建議刀這個人的理由>\n選擇: <玩家號碼>"
    )


def wolf_kill_prompt(player: Player, state: GameState, teammates: str, proposals: str = "") -> str:
    extra = f"\n同伴的提議:{proposals}" if proposals and "沒有同伴" not in proposals else ""
    return (
        f"{_context(player, state)}\n\n"
        f"現在是夜晚,輪到狼人行動,由你拍板。你的同伴:{teammates or '(無)'}。{extra}\n"
        f"綜合同伴的提議做出最終決定,選擇今晚要襲擊殺掉的對象(不可以是同伴或你自己)。\n"
        f"嚴格依照格式輸出:\n思考: <一句你的考量,不公開>\n選擇: <玩家號碼>"
    )


def seer_check_prompt(player: Player, state: GameState) -> str:
    return (
        f"{_context(player, state)}\n\n"
        f"現在是夜晚,輪到你(預言家)查驗。請選擇今晚要查驗身分的對象(不可查自己,盡量別重複查過的人)。\n"
        f"嚴格依照格式輸出:\n思考: <一句>\n選擇: <玩家號碼>"
    )


def witch_prompt(player: Player, state: GameState, victim_name: str | None,
                 heal_available: bool, poison_available: bool) -> str:
    victim = f"今晚被狼人襲擊的是:{victim_name}。" if victim_name else "今晚沒有人被狼人襲擊。"
    return (
        f"{_context(player, state)}\n\n"
        f"現在是夜晚,輪到你(女巫)。{victim}\n"
        f"你的解藥{'可用' if heal_available else '已用完'},毒藥{'可用' if poison_available else '已用完'}。\n"
        f"請決定:是否用解藥救今晚被殺的人?是否用毒藥毒死某人?\n"
        f"提醒:毒藥很珍貴,前期資訊不足時通常先別亂毒人;除非你很有把握某人是狼人,否則毒人請填『無』。\n"
        f"嚴格依照格式輸出:\n思考: <一句>\n救人: <是/否>\n毒人: <玩家號碼,或『無』>"
    )


SPEECH_HINTS = {
    Role.SEER: (
        "你是預言家,你已經有查驗結果(見上方私人筆記)。好人陣營要靠你的情報才能贏——"
        "不要一直沉默!適時跳出來公開宣布『我是預言家,我查驗 X號 是好人/狼人』,"
        "帶領大家投票抓狼。若已查到狼人,白天務必把這個資訊講出來。"
    ),
    Role.WITCH: (
        "你是女巫,你知道昨晚誰被攻擊(若你救了人)。可用這資訊幫好人推理,"
        "但要小心暴露身分被狼人針對。"
    ),
    Role.WOLF: (
        "你是狼人,目標是誤導好人、保護狼隊友。你可以大膽說謊:假裝自己是平民、"
        "甚至假跳預言家報假查驗、把好人(尤其真預言家)誣陷成狼、幫隊友洗白、製造對立。"
        "絕不可承認自己是狼人;被真預言家查到時,要反咬對方是假預言家。"
    ),
    Role.HUNTER: (
        "你是獵人(好人方),手上有開槍反制的能力,可以較強勢地表態、對你最懷疑的人施壓。"
    ),
    Role.GUARD: (
        "你是守衛(好人方),你知道昨晚守護了誰、有沒有擋下狼刀(見私人筆記),"
        "可用這個資訊推理,但小心暴露身分。"
    ),
    Role.VILLAGER: (
        "你是平民,沒有特殊情報。靠邏輯分析大家的發言找出狼人,"
        "並保護你相信的真預言家。"
    ),
}


def guard_prompt(player: Player, state: GameState, last_target_name: str | None) -> str:
    avoid = f"注意:昨晚你守的是 {last_target_name},今晚不可以再守同一人。" if last_target_name else ""
    return (
        f"{_context(player, state)}\n\n"
        f"現在是夜晚,輪到你(守衛)。請選擇今晚要守護的對象,使他免於狼人襲擊(可以守自己)。{avoid}\n"
        f"嚴格依照格式輸出:\n思考: <一句>\n選擇: <玩家號碼>"
    )


def hunter_shoot_prompt(player: Player, state: GameState) -> str:
    return (
        f"{_context(player, state)}\n\n"
        f"你(獵人)剛剛死亡,觸發開槍技能!請選擇要開槍帶走的一名存活玩家(通常射你最懷疑是狼的人)。\n"
        f"嚴格依照格式輸出:\n思考: <一句>\n選擇: <玩家號碼>"
    )


# 結構化輸出標籤。預設英文 <thought>/<speech>(LLM 格式遵循更貼近訓練語料;內容仍為繁中)。
# 可呼叫 set_tag_lang('zh') 切回中文做對照;同一場/同一批內固定 → 不影響 cache 前綴。
TAG_THOUGHT = "thought"
TAG_SPEECH = "speech"


def set_tag_lang(lang: str) -> None:
    """切換結構化輸出標籤語言:'en' → <thought>/<speech>;其餘 → 中文 <思考>/<發言>。"""
    global TAG_THOUGHT, TAG_SPEECH
    if lang == "en":
        TAG_THOUGHT, TAG_SPEECH = "thought", "speech"
    else:
        TAG_THOUGHT, TAG_SPEECH = "思考", "發言"


def _speech_global() -> str:
    """發言用的全域靜態前綴(策略/格式/範例);依目前標籤語言產生。"""
    t, s = TAG_THOUGHT, TAG_SPEECH
    return (
        f"{LANG_RULES}\n"
        "現在是白天討論,你要發言。這是推理與心理戰,發言要『有遊戲內容』,"
        "不要只講『再觀察』『某人很急』這種空話。\n"
        "可用策略(挑適合的用):跳身分報情報(預言家/女巫/守衛可公開喊出帶節奏)、"
        "說謊(狼可假跳預言家、報假查驗、誣陷真預言家、幫隊友洗白)、對跳對質、明確歸票並號召跟投。\n"
        f"【輸出格式】請『嚴格』用 <{t}> 與 <{s}> 兩個標籤把內容包起來,標籤外不要有任何其他文字。"
        f"<{t}> 只能『一句、25 字以內』(內心真實盤算,不公開,別寫長以免佔掉發言);"
        f"<{s}> 才是重點,是你要公開講出口的話(2-4 句、講完整不要中斷),"
        "裡面不可出現分析過程,也不可出現『我需要分析』『我作為…』這種內心獨白。\n"
        "範例 →\n"
        f"<{t}>6號跳預言家但邏輯怪,我懷疑他悍跳</{t}>\n"
        f"<{s}>我覺得6號很可疑,他查殺3號卻說不清理由,我先歸票6號,大家看看。</{s}>"
    )


def speech_system(player: Player) -> str:
    """發言的 system message:全域發言規則(全場共用) → 角色提示 + 角色規則 + 身分(同角色/同玩家共用)。"""
    hint = SPEECH_HINTS.get(player.role, "")
    return f"{_speech_global()}\n\n{_role_identity(player)}\n{hint}"


def speech_user(player: Player, state: GameState,
                spoken: list[str] | None = None,
                remaining: list[str] | None = None) -> str:
    """發言的 user message:只放動態(局勢 + 發言順序 + 簡短提醒)。"""
    spoken = spoken or []
    remaining = remaining or []
    if spoken:
        order_note = (
            f"今天(第 {state.day} 天)已經發言過的玩家:{'、'.join(spoken)}。"
            f"還沒發言的:{('、'.join(remaining)) or '(沒有了,你是今天最後一個)'}。\n"
            f"可針對『已發言』的人回應(認同/反駁/追問),但【絕不要】替還沒發言的人捏造發言。"
        )
    else:
        first_extra = ("現在才第一天,在你之前『沒有任何人發言或表態過』——"
                       "不要假裝有人講過話、也不要憑空評論別人的發言。"
                       if state.day == 1 else "今天還沒有人發言,你是今天第一個。")
        order_note = (f"你是這一輪第一個發言的人。{first_extra}"
                      "請『開場』直接給出你的判斷/懷疑方向/想帶的節奏。")
    return (
        f"{_context(player, state)}\n\n"
        f"{order_note}\n"
        f"請至少點名一位『存活』玩家並明確表態(懷疑/相信/要投他)且給理由,"
        f"符合你的性格、像真人在吵架推理。\n"
        f"依格式輸出:<{TAG_THOUGHT}>...</{TAG_THOUGHT}> 換行 <{TAG_SPEECH}>...</{TAG_SPEECH}>"
    )


def reflect_prompt(player: Player, state: GameState) -> str:
    """每天結束的私人反思:濃縮成一段備忘,存進該玩家自己的私人筆記。"""
    return (
        f"{_context(player, state)}\n\n"
        f"今天(第 {state.day} 天)的討論與投票已經結束。請用『你自己的視角』簡短總結今天,"
        f"作為只有你看得到的私人備忘(可以寫真實盤算、不必假裝):\n"
        f"・你現在最懷疑誰?為什麼?\n"
        f"・誰你比較相信?有沒有人被洗清或加深嫌疑?\n"
        f"・你明天打算怎麼做(主推誰、跳不跳身分、怎麼投)?\n"
        f"用 2-3 句話濃縮,直接寫總結內容本身,不要加任何標籤或前綴。"
    )


def vote_prompt(player: Player, state: GameState) -> str:
    return (
        f"{_context(player, state)}\n\n"
        f"現在進入投票,要票選出一名玩家處決。請投給你最懷疑的人(不可投自己)。\n"
        f"嚴格依照格式輸出:\n思考: <一句>\n投票: <玩家號碼>"
    )
