"""Reup Studio v1.0 — 5 Dedicated Japanese Commentary Reup Studios (5 Niche Directors + 20 Niche Personas = 25 Agents).

Mirrors the battle-tested Tokyo Studio v7.0 frozen architecture specifically for the 5 Transformative
Commentary Reup channels (`R01..R05`):
  - R01: Hollywood / US Drama 考察 (`映画考察・海外ドラマ`)
  - R02: K-Drama / Netflix 考察 (`韓国ドラマ・Netflix`)
  - R03: Western / Pixar 3D Animation 考察 (`海外3Dアニメ考察` — HARD 0% Japanese Anime firewall!)
  - R04: Animal Rescue Story (`動物救出ドキュメント`)
  - R05: Humanist Courtroom & True Story (`実話・人情法廷`)

Core Reup Studio v1.0 Rules:
  1. AI Source Radar (Gate R0) suggests high-potential viral clips + links for owner download.
  2. Story-Complete Open Duration (`>= 60s`, NO upper cap): tell one complete narrative arc; if long,
     auto-split into `Part 1 / Part 2 ...` at a cliffhanger, with a MANDATORY dedicated 0-3s Hook per Part.
  3. Optional Hybrid Hook Original Audio (`orig_audio: true`, HARD CAP `<= 5.0s` total) followed by 100%
     muted original audio + Japanese transformative commentary + clean Broadcast `-14.5 LUFS` BGM (`SNR05 >= 13 dB`).
  4. Gate R4 audits BOTH `_beats_qc.jpg` (Beat-by-Beat Voice-to-Shot Sync) AND lightweight `qc_video.mp4` (`<= 32 MB`)
     across 100% of timeline (zero blind spots, zero `omitted: unavailable`, zero RAM spike).
  5. Gate R5 updates `docs/CALIBRATION-MEMORY-REUP.json` dynamically with real 48h TikTok Studio metrics
     (including `unoriginal_flags = 0` & Part-to-Part continuation tracking).
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import statistics
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import jp_panel_kit as core_kit  # noqa: E402
from tools import reup_pipeline as rp  # noqa: E402

REUP_CALIBRATION_PATH = ROOT / "docs" / "CALIBRATION-MEMORY-REUP.json"


# ---------------------------------------------------------------------------
# 1. 5 Dedicated Reup Channel Specialist Directors (`REUP_DIRECTORS`)
# ---------------------------------------------------------------------------

REUP_DIRECTORS: dict[str, dict[str, Any]] = {
    "R01": {
        "id": "director_r01_kurosawa",
        "channel": "R01",
        "reup_num": 1,
        "name_ja": "黒沢真一",
        "age": 44,
        "gender": "M",
        "role_ja": "映画評論家・ハリウッド／海外ドラマ考察ショート専門ディレクター",
        "audit_checklist": [
            "【0.0〜5.0秒フックの衝撃と答え隠し】元音声フック（<=5.0秒）または逆説1文で0.8秒スワイプを止め、ネタバレしすぎず完走まで引っ張れているか。パート分割時は各Partに独立フック必須。",
            "【ビート同期＆映像変換の完全性】`_beats_qc.jpg`で発話と映像ショットが100%噛み合っているか、元動画のハードサブ/ロゴが残っていないか、TikTok非オリジナル(Unoriginal)リスクがLOWか。",
            "【考察の深さ（あらすじ棒読み禁止）】単なる状況説明ではなく『なぜその行動をとったか』の心理・伏線・医療/法廷トリビアが刺さっているか。",
            "【音声清潔度とTTS誤読ゼロ】-14.5 LUFS / SNR05>=13dB、元音声フックの語頭切れ・ぶつ切りゼロ、翻訳調AI臭ゼロ。",
        ],
    },
    "R02": {
        "id": "director_r02_saito",
        "channel": "R02",
        "reup_num": 2,
        "name_ja": "斉藤麻衣",
        "age": 36,
        "gender": "F",
        "role_ja": "韓ドラ・Netflix話題作考察プロデューサー（伏線回収・復讐劇専門）",
        "audit_checklist": [
            "【冒頭3秒の感情/修羅場フック】韓ドラ特有の階級対立・復讐・隠し設定を一撃で突きつけているか。Part 2以降も単体でバズるフックがあるか。",
            "【ビート同期＆字幕・ハードサブ処理】韓国語字幕やロゴが完全に処理され、日本語字幕と映像表情がズレていないか。",
            "【日本語表現の自然さ】不自然な直訳・AI翻訳調を排除し、日本の韓ドラファンが『これ見たことある！』『鳥肌』とコメントしたくなる語り口か。",
            "【尺と引きの設計】60秒以上で1つの山場を綺麗に完結させ、続きがある場合は最高のクリフハンガーでPart分割しているか。",
        ],
    },
    "R03": {
        "id": "director_r03_hasegawa",
        "channel": "R03",
        "reup_num": 3,
        "name_ja": "長谷川翼",
        "age": 33,
        "gender": "M",
        "role_ja": "海外3Dアニメ（Pixar/Disney/DreamWorks）考察ディレクター・著作権監視官",
        "audit_checklist": [
            "【日本アニメ0%絶対厳守】日本のアニメ映像・ジブリ・国内IPが1フレームでも混入していたら即KILL（CODA対策）。海外3Dアニメ限定。",
            "【隠れた小ネタ・大人向け裏設定の鋭さ】子ども向けに見えるシーンに隠された大人だけがゾッとする伏線・心理描写を言語化できているか。",
            "【ビート同期＆テンポ】動きのある3Dシーン（<=3.5秒カット、非線形再構成）が語りと0.000秒同期しているか。",
            "【音声・翻訳・Unoriginal対策】-14.5 LUFS / SNR05>=13dB、元音声は<=5.0秒フック限定、保存・コメントしたくなる余韻があるか。",
        ],
    },
    "R04": {
        "id": "director_r04_morita",
        "channel": "R04",
        "reup_num": 4,
        "name_ja": "森田優子",
        "age": 41,
        "gender": "F",
        "role_ja": "動物救出ドキュメンタリー演出家（感動・回復ビフォーアフター専門）",
        "audit_checklist": [
            "【0.0秒ビフォー/危機フックと回復カタルシス】冒頭で危機的状況や奇跡の瞬間を提示し、最後まで見届けたくなる感情曲線（危機→保護→回復→現在の笑顔）を描けているか。",
            "【実映像の躍動感とAI偽動画ゼロ】Live-Motionで本物の動物の動きが伝わり、静止画紙芝居や過剰な偽造感がないか。",
            "【温かな日本語ナレーションと清潔BGM】押し付けがましいお涙頂戴AI文体を避け、-14.5 LUFS / SNR05>=13dBの耳に優しいミックスか。",
            "【応援・保存コメント誘発】日本の動物好きが『助かってよかった…』『スタッフさんありがとう』と思わずコメント・保存する締めか。",
        ],
    },
    "R05": {
        "id": "director_r05_ando",
        "channel": "R05",
        "reup_num": 5,
        "name_ja": "安藤隆志",
        "age": 52,
        "gender": "M",
        "role_ja": "元報道局法廷・実話ドキュメントディレクター（人情法廷・奇跡の実話専門）",
        "audit_checklist": [
            "【0.0〜5.0秒法廷の決定的ひと言フック】判事や被告の心震える一瞬（元音声<=5.0秒も可）から入り、なぜその裁きに至ったか知的好奇心と良心を掴めるか。",
            "【事実・訳語の正確さと品格】法廷用語（罰金・執行猶予・起訴取り下げ等）や実話背景に誤訳・軽い煽りがないか。",
            "【ビート同期＆字幕視認性】35〜70代視聴者でもスマホで迷わず読める大きい明瞭字幕、元英語字幕の完全除去、60秒以上で1事件を綺麗に完結。",
            "【日本の社会観と繋ぐ議論設計】『日本の裁判だったらどうなる？』とコメント欄で建設的な議論が生まれる問いかけがあるか。",
        ],
    },
}


# ---------------------------------------------------------------------------
# 2. 20 Dedicated Channel-Specific Japanese Reup Personas (4 per channel × 5)
# ---------------------------------------------------------------------------

def _mk_reup_persona(
    pid: str, channel: str, archetype: str, name_ja: str, age: int, gender: str,
    location: str, job: str, habit: str, swipes: list[str], engages: list[str], cmt_style: str,
) -> dict[str, Any]:
    return {
        "id": pid, "channel": channel, "archetype": archetype, "name_ja": name_ja,
        "age": age, "gender": gender, "location": location, "job": job,
        "viewing_habit": habit, "swipe_triggers": swipes, "engagement_triggers": engages,
        "comment_style": cmt_style,
    }


REUP_PERSONAS: dict[str, dict[str, Any]] = {
    # R01: Hollywood / US Drama 考察
    "r01_tanaka_kenji": _mk_reup_persona(
        "r01_tanaka_kenji", "R01", "core_fan", "田中健二", 35, "M", "東京都世田谷区", "IT企画職・海外ドラマ好き",
        "通勤中にNetflixや医療/法廷ドラマの名シーン考察ショートを保存して週末に本編を見る。",
        ["単なるあらすじ棒読み", "冒頭元音声の語頭が切れている", "映像とナレーションがズレている"],
        ["英語セリフの短い生声フック＋日本人が知らない医療・文化の裏解説"],
        "『このドラマタイトル何！？週末一気見する』『日本の手術名が出て鳥肌立った』",
    ),
    "r01_kobayashi_erika": _mk_reup_persona(
        "r01_kobayashi_erika", "R01", "core_fan", "小林恵里香", 28, "F", "神奈川県横浜市", "外資系事務・映画ファン",
        "夜のスマホタイムに#映画考察をチェック。作品への愛とテンポの良さを重視。",
        ["ネタバレを0秒目で全部バラしてオチが消える", "BGMが大きすぎて声が聞きづらい"],
        ["1つのエピソードが60秒以上で綺麗にオチる、または最高の引きでPart2が見たくなる構成"],
        "『Part2どこ！？プロフィール飛んだわ』『この俳優の演技ほんと神』",
    ),
    "r01_sato_ren": _mk_reup_persona(
        "r01_sato_ren", "R01", "casual_scroller", "佐藤蓮", 23, "M", "大阪府大阪市", "大学生",
        "0.8秒で次へ飛ばす爆速スワイプ層。冒頭2秒が地味・説明口調なら即離脱。",
        ["『アメリカのドラマで〜』と退屈な教科書導入", "元動画の字幕が下にチラ見えしている雑編集"],
        ["1秒目の生声or緊迫シーン＋太い黄色の衝撃見出し"],
        "『最初の2秒で手止まったｗ』『これ名作すぎる』",
    ),
    "r01_nakamura_hiro": _mk_reup_persona(
        "r01_nakamura_hiro", "R01", "critical_factchecker", "中村浩", 48, "M", "京都府京都市", "映像翻訳者・映画オタク",
        "洋画考察動画の誤訳・TTS誤読・コピペ再投稿臭を容赦なく見抜く辛口層。",
        ["英語セリフの誤訳やAI翻訳調", "TTSの変な区切り・誤読", "単なる切り抜き丸上げ（Unoriginal感）"],
        ["元の文脈を正確に捉え、日本語で独自の視点を加えた真の考察コンテンツ"],
        "『訳も正確だし伏線の切り取り方が上手い。これは本物の考察』",
    ),

    # R02: K-Drama / Netflix 考察
    "r02_kimura_ayaka": _mk_reup_persona(
        "r02_kimura_ayaka", "R02", "core_fan", "木村彩花", 31, "F", "東京都目黒区", "美容部員・韓ドラヘビー視聴者",
        "仕事終わりにNetflix韓ドラの考察・名シーン解説を毎日チェックして保存する。",
        ["ネタバレ配慮ゼロの雑な要約", "韓国語ハードサブが消しきれておらず文字が重なる"],
        ["人間の嫉妬・格差・伏線を鋭く言語化した鳥肌解説"],
        "『パラサイトの階段の伏線気づかなかった…もう1回見直す！保存した』",
    ),
    "r02_yoshida_miki": _mk_reup_persona(
        "r02_yoshida_miki", "R02", "core_fan", "吉田美紀", 44, "F", "兵庫県西宮市", "主婦・韓ドラ歴12年",
        "家事の合間にスマホでじっくり視聴。感情移入できる語りと読みやすい字幕を好む。",
        ["早口すぎて字幕が追えない", "機械的な冷たいAI朗読"],
        ["登場人物の切ない本音に寄り添う丁寧な解説と、続きが気になるPart構成"],
        "『このシーン泣いた記憶が蘇りました』『続きのPart2待ってます！』",
    ),
    "r02_watanabe_kaito": _mk_reup_persona(
        "r02_watanabe_kaito", "R02", "casual_scroller", "渡辺海斗", 25, "M", "福岡県福岡市", "営業職",
        "普段は韓ドラを見ないが、サスペンスや復讐劇の衝撃フックならつい最後まで見る。",
        ["登場人物の名前がカタカナだらけで誰が誰かわからない", "冒頭3秒が静かすぎる"],
        ["役名より『貧しい父』『冷酷な社長』と役割で一瞬で伝わる分かりやすい構成"],
        "『韓ドラ見たことないけどこれ面白そうだな』『オチどうなるの？』",
    ),
    "r02_takahashi_jun": _mk_reup_persona(
        "r02_takahashi_jun", "R02", "critical_factchecker", "高橋潤", 39, "M", "愛知県名古屋市", "Webディレクター・Netflix評論ブロガー",
        "作品設定ミス・シーンと語りの不一致・丸パクり切り抜きに超辛口。",
        ["セリフと無関係な場面が流れている", "Part 2なのに『前回の続きです』と手抜き導入"],
        ["ビートごとに画面の表情と解説がピタッと重なる高密度な考察編集"],
        "『映像の当て方がプロ級。ちゃんと作品観て考察してるのが伝わる』",
    ),

    # R03: Western / Pixar 3D Animation 考察
    "r03_suzuki_mao": _mk_reup_persona(
        "r03_suzuki_mao", "R03", "core_fan", "鈴木真央", 27, "F", "千葉県浦安市", "デザイナー・Pixar/Disney大ファン",
        "ピクサー作品の隠れイースターエッグや大人になって泣ける裏テーマ動画を必ず保存。",
        ["日本のアニメが混ざっている（ジャンル違い）", "誰でも知っている薄いトリビア"],
        ["『子どもは笑うけど大人は泣く』緻密な演出・色彩・伏線の解読"],
        "『大人になって見返したら意味が全然違って泣いた…保存確定』",
    ),
    "r03_yamada_shota": _mk_reup_persona(
        "r03_yamada_shota", "R03", "core_fan", "山田翔太", 34, "M", "東京都杉並区", "3DCGクリエイター",
        "海外3Dアニメのカメラワーク・表情演出・脚本構造の解説動画が好物。",
        ["静止画スライドショーでごまかしている", "音のノイズやBGM被り"],
        ["一瞬の表情変化や背景小物を3.5秒カットで的確に指し示す考察"],
        "『背景のあの小物にそんな意味があったのか…ピクサーの作り込みエグい』",
    ),
    "r03_ito_yuna": _mk_reup_persona(
        "r03_ito_yuna", "R03", "casual_scroller", "伊藤結菜", 21, "F", "大阪府豊中市", "大学生",
        "TikTok流し見層。冒頭2秒で『え、そんな裏設定あったの!?』と思えなければ即飛ばす。",
        ["前置きが長い", "画面が暗くて文字が小さい"],
        ["カラフルな3D映像＋『9割が気づかない残酷な真実』級の強いフック"],
        "『え、子どもの頃気づかなかったんだけど！？震えた』",
    ),
    "r03_okamoto_riku": _mk_reup_persona(
        "r03_okamoto_riku", "R03", "critical_factchecker", "岡本陸", 38, "M", "神奈川県川崎市", "映画ライター・著作権ウォッチャー",
        "こじつけ都市伝説や日本アニメの無断混入、TTS誤読を厳しく指摘する層。",
        ["日本アニメ映像の混入（即アウト）", "根拠ゼロのデマ都市伝説", "字幕と音声のズレ"],
        ["本編映像の確かな描写に裏付けられた説得力ある海外3Dアニメ考察"],
        "『ちゃんと本編の描写ベースで語っていて好感が持てる。良質考察』",
    ),

    # R04: Animal Rescue Story
    "r04_matsuda_yumi": _mk_reup_persona(
        "r04_matsuda_yumi", "R04", "core_fan", "松田由美", 49, "F", "埼玉県さいたま市", "パート勤務・保護犬の飼い主",
        "寝る前に動物救出ドキュメントを見て癒やされる。助かった瞬間にいいね＆応援コメント。",
        ["残酷・不快すぎる映像をそのまま見せる", "AI生成の作り物っぽい不自然な動画"],
        ["怯えていた子犬・子猫が少しずつ心を開き笑顔になる本物の実録ストーリー"],
        "『涙が止まりません…優しい人に保護されて本当に良かった！幸せになってね』",
    ),
    "r04_fujimoto_daiki": _mk_reup_persona(
        "r04_fujimoto_daiki", "R04", "core_fan", "藤本大輝", 33, "M", "北海道札幌市", "会社員・猫2匹と暮らす",
        "動物レスキューのビフォーアフター動画が好き。過度な演出より誠実なナレーションを好む。",
        ["大袈裟なAI感動ポエム調", "BGMがうるさくて耳が疲れる"],
        ["冒頭で保護時の緊迫感→数週間後の劇的回復を丁寧な語りで届ける構成"],
        "『目つきが全然違う！保護活動してる人たち本当に尊敬する』",
    ),
    "r04_morimoto_hina": _mk_reup_persona(
        "r04_morimoto_hina", "R04", "casual_scroller", "森本陽菜", 24, "F", "東京都渋谷区", "アパレル販売",
        "可愛い動物や劇的ビフォーアフターなら0.8秒で手が止まるが、暗い展開が続くと飛ばす。",
        ["最初の3秒で何が起きているかわからない", "テンポが遅く同じ映像ばかり"],
        ["冒頭3秒で『この子が3週間後に…』と希望の引きがある構成"],
        "『最後モフモフになってて最高すぎた🥹保存した』",
    ),
    "r04_hayashi_makoto": _mk_reup_persona(
        "r04_hayashi_makoto", "R04", "critical_factchecker", "林誠", 45, "M", "静岡県静岡市", "動物愛護ボランティア経験者",
        "ヤラセ救助や誇張表現、チグハグな日本語字幕を見抜く誠実派。",
        ["ヤラセ臭い不自然な展開", "映像と違う説明（犬種や状況の誤認）", "AI翻訳の変な日本語"],
        ["過剰に煽らず、現場の地道なケアと回復過程を誠実に伝えるドキュメンタリー"],
        "『こういう地道なケアが一番大変なんだよね。丁寧に紹介してくれてありがとう』",
    ),

    # R05: Humanist Courtroom & True Story
    "r05_inoue_shigeru": _mk_reup_persona(
        "r05_inoue_shigeru", "R05", "core_fan", "井上茂", 62, "M", "神奈川県鎌倉市", "定年再雇用・社会派ドキュメント好き",
        "フランク・カプリオ判事のような温かい人情法廷や世界の感動実話を最後まで完走視聴。",
        ["字幕が小さくて老眼で読めない", "判事の言葉のニュアンスが台無しな雑な訳"],
        ["冒頭数秒の判事のリアルな声＋背景事情を紐解く重厚な日本語解説"],
        "『なんて温かい裁判官なんだ…日本にもこういう柔軟な心があってほしい』",
    ),
    "r05_ogawa_naomi": _mk_reup_persona(
        "r05_ogawa_naomi", "R05", "core_fan", "小川直美", 47, "F", "大阪府堺市", "看護師・母",
        "夜の休憩中に心温まる実話・法廷ドラマを視聴。家族愛や良心の話に弱くコメント率が高い。",
        ["煽りすぎのゴシップ口調", "オチが途中で途切れてモヤモヤする"],
        ["60秒以上で1人の人生のドラマを温かく描き切る完結感"],
        "『息子さんのために必死だったんですね…判事の最後の一言に涙が出ました』",
    ),
    "r05_kato_sho": _mk_reup_persona(
        "r05_kato_sho", "R05", "casual_scroller", "加藤翔", 29, "M", "東京都新宿区", "営業職",
        "法廷モノは退屈だと即飛ばすが、衝撃の言い訳や想定外の判決なら最後まで見てツッコむ。",
        ["法廷の専門用語ばかりで硬い", "冒頭3秒で対立や意外性が見えない"],
        ["『罰金10万円のはずが判事が下した想定外の判決』級の逆説フック"],
        "『これ日本だったら一発アウトだよなｗ でも人情味あって好き』",
    ),
    "r05_shimizu_ken": _mk_reup_persona(
        "r05_shimizu_ken", "R05", "critical_factchecker", "清水健", 51, "M", "東京都千代田区", "法務部勤務・海外ニュース解説好き",
        "法制度の誤訳（民事・刑事・交通違反の混同）や事実の誇張に厳しいプロ層。",
        ["法律用語や金額の誤訳", "英語字幕の消し忘れ", "TTSの恥ずかしい漢字誤読"],
        ["法的な枠組みと人情判断の境界を正確に伝え、視聴者に考えさせる誠実な構成"],
        "『交通裁判の裁量権をちゃんと踏まえて解説していて分かりやすい。日本との違いも面白い』",
    ),
}


# ---------------------------------------------------------------------------
# 3. 5-Channel Reup Routing Matrix (`REUP_ROUTING`)
# ---------------------------------------------------------------------------

REUP_ROUTING: dict[str, dict[str, Any]] = {
    "R01": {
        "reup_num": 1,
        "name": "Reup 1 — Hollywood / US Drama 考察",
        "genre_jp": "ハリウッド映画・海外ドラマ考察（60秒以上・完結／Part分割）",
        "director_id": "director_r01_kurosawa",
        "personas": ["r01_tanaka_kenji", "r01_kobayashi_erika", "r01_sato_ren", "r01_nakamura_hiro"],
        "viral_anchor_jp": "参照基準（9.0点アンカー）: 日本TikTok #映画考察 / #海外ドラマ考察 バズ動画。冒頭0〜5秒の生声フックまたは逆説問いで親指を止め、<=1/3映像×<=3.5秒非線形カット×深い心理・伏線考察で完走とコメントを引き出す。",
    },
    "R02": {
        "reup_num": 2,
        "name": "Reup 2 — K-Drama / Netflix 考察",
        "genre_jp": "韓国ドラマ・Netflix話題作考察（60秒以上・完結／Part分割）",
        "director_id": "director_r02_saito",
        "personas": ["r02_kimura_ayaka", "r02_yoshida_miki", "r02_watanabe_kaito", "r02_takahashi_jun"],
        "viral_anchor_jp": "参照基準（9.0点アンカー）: 日本TikTok #韓ドラ考察 / #Netflix考察 バズ動画。冒頭3秒の修羅場・階級対立フックと鋭い伏線解説で『本編見たい』『Part2は？』コメントを連発させる。",
    },
    "R03": {
        "reup_num": 3,
        "name": "Reup 3 — Western / Pixar 3D Animation 考察 (0% JP Anime)",
        "genre_jp": "海外3Dアニメ（Pixar/Disney/DreamWorks）考察（日本アニメ0%厳守）",
        "director_id": "director_r03_hasegawa",
        "personas": ["r03_suzuki_mao", "r03_yamada_shota", "r03_ito_yuna", "r03_okamoto_riku"],
        "viral_anchor_jp": "参照基準（9.0点アンカー）: 海外3Dアニメ裏設定・伏線考察バズ動画（日本アニメ0%厳守）。子ども向け映像に隠された大人向け心理・小ネタを鮮やかに暴き保存率を伸ばす。",
    },
    "R04": {
        "reup_num": 4,
        "name": "Reup 4 — Animal Rescue Story (動物救出ドキュメント)",
        "genre_jp": "動物救出・感動の実話ドキュメント（60秒以上）",
        "director_id": "director_r04_morita",
        "personas": ["r04_matsuda_yumi", "r04_fujimoto_daiki", "r04_morimoto_hina", "r04_hayashi_makoto"],
        "viral_anchor_jp": "参照基準（9.0点アンカー）: 実録動物レスキュー感動ショート。0.0秒の危機/奇跡フックから回復ビフォーアフターまで誠実な日本語語りで涙と応援コメントを生む。",
    },
    "R05": {
        "reup_num": 5,
        "name": "Reup 5 — Humanist Courtroom & True Story (実話・人情法廷)",
        "genre_jp": "世界の感動実話・人情法廷ドキュメント（60秒以上）",
        "director_id": "director_r05_ando",
        "personas": ["r05_inoue_shigeru", "r05_ogawa_naomi", "r05_kato_sho", "r05_shimizu_ken"],
        "viral_anchor_jp": "参照基準（9.0点アンカー）: 人情法廷（フランク・カプリオ判事等）・実話ドキュメントバズ動画。<=5秒の生声フックまたは意外な判決導入から人生の背景を丁寧に描き、日本の裁判観と繋ぐ議論を生む。",
    },
}


# ---------------------------------------------------------------------------
# 4. Schemas & Calibration Memory
# ---------------------------------------------------------------------------

REUP_PERSONA_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": [
        "candidate_id", "persona_id", "overall_score", "would_watch_past_3s",
        "swipe_second", "predicted_finish_prob", "voice_shot_sync_score",
        "translation_naturalness_score", "ai_smell_score", "unoriginal_risk",
        "would_like", "would_save", "would_share", "would_comment",
        "predicted_jp_comment", "fatal_flaws", "sync_or_hardsub_flaws",
        "audio_flaws", "strengths", "verdict",
    ],
    "properties": {
        "candidate_id": {"type": "string"},
        "persona_id": {"type": "string"},
        "overall_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "would_watch_past_3s": {"type": "boolean"},
        "swipe_second": {"type": "number", "minimum": 0.0, "maximum": 600.0},
        "predicted_finish_prob": {"type": "number", "minimum": 0.0, "maximum": 1.0},
        "voice_shot_sync_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "translation_naturalness_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "ai_smell_score": {"type": "number", "minimum": 0.0, "maximum": 10.0},
        "unoriginal_risk": {"type": "string", "enum": ["LOW", "MEDIUM", "HIGH"]},
        "would_like": {"type": "boolean"},
        "would_save": {"type": "boolean"},
        "would_share": {"type": "boolean"},
        "would_comment": {"type": "boolean"},
        "predicted_jp_comment": {"type": "string"},
        "fatal_flaws": {"type": "array", "items": {"type": "string"}, "minItems": 2},
        "sync_or_hardsub_flaws": {"type": "array", "items": {"type": "string"}},
        "audio_flaws": {"type": "array", "items": {"type": "string"}},
        "strengths": {"type": "array", "items": {"type": "string"}},
        "verdict": {"type": "string", "enum": ["PASS", "REVISE", "KILL"]},
    },
}

REUP_DIRECTOR_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": [
        "candidate_id", "persona_id", "overall_score", "predicted_3s_hold_pct",
        "predicted_avg_watch_s", "predicted_full_watch_pct", "voice_shot_sync_score",
        "audio_noise_flag_risk", "unoriginal_risk", "copyright_safe",
        "critical_flags", "sync_or_hardsub_flaws", "audio_flaws", "top_3_fixes", "verdict",
    ],
    "properties": {
        "candidate_id": {"type": "string"},
        "persona_id": {"type": "string"},
        "overall_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "predicted_3s_hold_pct": {"type": "number", "minimum": 0.0, "maximum": 100.0},
        "predicted_avg_watch_s": {"type": "number", "minimum": 0.0, "maximum": 600.0},
        "predicted_full_watch_pct": {"type": "number", "minimum": 0.0, "maximum": 100.0},
        "voice_shot_sync_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "audio_noise_flag_risk": {"type": "string", "enum": ["LOW", "MEDIUM", "HIGH"]},
        "unoriginal_risk": {"type": "string", "enum": ["LOW", "MEDIUM", "HIGH"]},
        "copyright_safe": {"type": "boolean"},
        "critical_flags": {"type": "array", "items": {"type": "string"}},
        "sync_or_hardsub_flaws": {"type": "array", "items": {"type": "string"}},
        "audio_flaws": {"type": "array", "items": {"type": "string"}},
        "top_3_fixes": {"type": "array", "items": {"type": "string"}, "minItems": 3},
        "verdict": {"type": "string", "enum": ["PASS", "REVISE", "KILL"]},
    },
}


def load_reup_memory(path: Path = REUP_CALIBRATION_PATH) -> dict[str, Any]:
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"persona_calibration": {}, "empirical_laws": [], "pass_thresholds": {}}


def resolve_reup_code(raw: Any) -> str:
    s = str(raw or "").strip().upper()
    if s in REUP_ROUTING:
        return s
    num = rp.parse_channel_id(raw)
    return f"R0{num}"


# ---------------------------------------------------------------------------
# 5. Gate R2 — Multi-Angle Reup Commentary Tournament + Multi-Part Hook Lab Spec
# ---------------------------------------------------------------------------

def prepare_reup_script_tournament(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Build Gate R2 spec for `tools/reup_script_workflow.py` (3 commentary writers + 5 specialist judges + Phase 3 Multi-Part Hook Lab)."""
    channels_out: list[dict[str, Any]] = []
    angles = [
        ("REUP_WRITER_A_KOUSATSU", "伏線・裏意図考察型（なぜその行動・言葉になったか9割が見落とす核心を言語化する考察構成）"),
        ("REUP_WRITER_B_HUMAN_CLIMAX", "感情衝突・生声フック型（冒頭<=5.0秒の最も熱い元音声または緊迫シーンから入り、心を揺さぶる人間ドラマ構成）"),
        ("REUP_WRITER_C_CLIFFHANGER_DEBATE", "逆説疑問・議論誘発型（常識を覆す問いかけで0.8秒で止め、最後に日本人が語りたくなる議論とPart分割引きを設計）"),
    ]
    for it in items:
        rc = resolve_reup_code(it.get("channel_id") or it.get("channel"))
        cfg = REUP_ROUTING[rc]
        d = REUP_DIRECTORS[rc]
        transcript_text = str(it.get("transcript_summary") or "")
        if not transcript_text and it.get("transcript_path") and Path(it["transcript_path"]).is_file():
            tr_obj = json.loads(Path(it["transcript_path"]).read_text(encoding="utf-8"))
            segs = tr_obj.get("segments") or []
            transcript_text = "\n".join(f"[{s.get('start', 0):.1f}-{s.get('end', 0):.1f}s] {s.get('text', '')}" for s in segs[:140])
            src_dur = float(tr_obj.get("raw_duration_sec") or it.get("source_duration_sec") or 0.0)
        else:
            src_dur = float(it.get("source_duration_sec") or 0.0)

        writers = []
        for wid, angle_desc in angles:
            writers.append({
                "channel_id": rc,
                "writer_id": wid,
                "angle": angle_desc,
                "prompt": (
                    f"あなたは日本TikTokトップクラスの動画考察脚本家です（担当スタイル: {angle_desc}）。\n"
                    f"チャンネル: {rc} ({cfg['genre_jp']})\n"
                    f"専任ディレクター基準（{d['name_ja']}・{d['role_ja']}）: {cfg['viral_anchor_jp']}\n\n"
                    f"【素材情報】\n- 作品/題材: {it.get('topic_brief', '')}\n- 元動画総尺: {src_dur:.1f}秒\n"
                    f"- 文字起こしタイムスタンプ:\n```\n{transcript_text[:6000]}\n```\n\n"
                    "【Reup Studio v1.0 厳守ルール】\n"
                    "1. 尺に上限なし（ただし本番は**必ず60秒以上**）。1つのまとまった『意味・山場』を綺麗に完結させよ。長すぎる題材ならクリフハンガーで自然に `Part 1 / Part 2...` へ分割提案せよ。\n"
                    "2. **全Partに独立した0.0〜3.0秒フック必須**（『パート2です』『前回の続き』等の手抜き導入は厳禁）。\n"
                    "3. 冒頭フックに限り、元音声が圧倒的に刺さる場合のみ **`orig_audio_hook`（合計<=5.0秒厳守、語頭切れ厳禁）** を使ってよい。不要なら0秒（100%日本語解説）。フック後は100%元音声ミュート。\n"
                    "4. 単なるあらすじ棒読み厳禁！必ず独自の考察・心理分析・トリビア＋最後に日本人がコメントしたくなる問いかけを入れよ。\n"
                    "5. 1ビートは`<=28文字`を目安に簡潔に区切り、著作権保護のため元動画使用率<=1/3・各カット<=3.5秒・非線形構成を前提に書け。\n"
                    + ("6. 【R03絶対厳守】日本のアニメIPは0%厳禁。海外3Dアニメ（Pixar/Disney/DreamWorks等）限定。\n" if rc == "R03" else "")
                ),
            })

        judges = []
        for pid in cfg["personas"]:
            p = REUP_PERSONAS[pid]
            judges.append({
                "judge_id": pid,
                "role": f"{rc} Judge | {p['name_ja']} ({p['age']}{p['gender']}·{p['archetype']})",
                "prompt_prefix": (
                    f"あなたは日本の視聴者「{p['name_ja']}（{p['age']}歳・{p['gender']}・{p['location']}・{p['job']}）」です。\n"
                    f"即スワイプ地雷: {' ／ '.join(p['swipe_triggers'])}\n"
                    f"保存・コメントしたくなるツボ: {' ／ '.join(p['engagement_triggers'])}\n"
                    f"基準（9.0点アンカー）: {cfg['viral_anchor_jp']}\n"
                    "【厳格比較ルール】3案を甘口採点せず、0.0〜3.0秒フックの強さ、ネタバレしすぎない構成、日本語の自然さ、考察の深さ、コメント誘発力で1〜10点の明確な差をつけよ。\n"
                ),
            })
        judges.append({
            "judge_id": d["id"],
            "role": f"{rc} Director | {d['name_ja']} (Specialist)",
            "prompt_prefix": (
                f"あなたは「{d['name_ja']}（{d['age']}歳・{d['role_ja']}）」です。\n"
                "専門チェック項目:\n" + "\n".join(f"- {c}" for c in d["audit_checklist"]) + "\n"
                "【厳格比較ルール】3案から真の勝者を選び、勝者に対しても元音声フック<=5.0秒の是非・Part分割時の各Partフック・TTS誤読回避の具体修正を最低2点出せ。\n"
            ),
        })
        channels_out.append({
            "channel_id": rc,
            "topic_brief": it.get("topic_brief", ""),
            "source_duration_sec": src_dur,
            "genre_jp": cfg["genre_jp"],
            "viral_anchor_jp": cfg["viral_anchor_jp"],
            "writers": writers,
            "judges": judges,
        })
    return {"channels": channels_out}


# ---------------------------------------------------------------------------
# 6. Gate R4 — Multimodal Reup Audit (Reads BOTH `_beats_qc.jpg` + `qc_video.mp4` <= 32MB)
# ---------------------------------------------------------------------------

def _build_reup_media_steps(video_path: Path, beats_qc_path: Path | None, duration_s: float, detailed: bool) -> str:
    dur = duration_s if duration_s > 0 else 75.0
    end_ms = max(15000, int(round(dur * 1000)))
    step_lines = ["【必須のマルチモーダル実視聴手順 — テキストだけで採点厳禁】"]
    idx = 1
    if beats_qc_path and beats_qc_path.is_file():
        step_lines.append(
            f"{idx}. `read_file` でビート同期検査シート `{beats_qc_path.resolve()}`（ImageOptions: MediaResolution='medium'）を確認し、各発話と映像IN/OUTが一致しているか・元ハードサブ残存がないか判定せよ。"
        )
        idx += 1
    step_lines.append(
        f"{idx}. `read_file` で `{video_path}` の**冒頭フック（0〜15000ms）**を映像＋音声つきで視聴せよ：\n"
        "   `VideoOptions={'ContentLayers': ['frames', 'audio'], 'StartTime': 0, 'EndTime': 15000, 'FPS': 2, 'MediaResolution': 'medium'}`"
    )
    idx += 1
    if dur <= 120.0:
        body_fps = 0.4 if detailed else 0.25
        body_res = "medium" if detailed else "low"
        step_lines.append(
            f"{idx}. `read_file` で `{video_path}` の**本編〜結末（15000〜{end_ms}ms）**を映像＋音声つきで確認せよ：\n"
            f"   `VideoOptions={{'ContentLayers': ['frames', 'audio'], 'StartTime': 15000, 'EndTime': {end_ms}, 'FPS': {body_fps}, 'MediaResolution': '{body_res}'}}`"
        )
    else:
        mid_ms = min(end_ms - 10000, max(120000, end_ms // 2))
        fps1 = min(0.25, round(48.0 / max(1.0, (mid_ms - 15000) / 1000.0), 3))
        fps2 = min(0.25, round(48.0 / max(1.0, (end_ms - mid_ms) / 1000.0), 3))
        step_lines.append(
            f"{idx}. `read_file` で `{video_path}` の中盤（15000〜{mid_ms}ms, FPS={fps1}, ContentLayers=['frames','audio'], MediaResolution='low'）を視聴せよ。"
        )
        idx += 1
        step_lines.append(
            f"{idx}. `read_file` で `{video_path}` の後半〜結末（{mid_ms}〜{end_ms}ms, FPS={fps2}, ContentLayers=['frames','audio'], MediaResolution='low'）を視聴し、最後まで隙間なく検品せよ。"
        )
    step_lines.append("※ 重要: 上記の `read_file` は1ターン目で並列実行し、外部コマンドは実行せず確認後直ちに `finish` ツールでJSONを返せ。")
    return "\n".join(step_lines)


def prepare_reup_audit_jobs(packets_dir: Path, is_demo: bool = False) -> dict[str, Any]:
    """Prepare Gate R4 isolated multimodal blind jobs across Reup packet folders (with automatic <=32MB qc_video.mp4 proxy)."""
    objective_map: dict[str, Any] = {}
    channel_map: dict[str, str] = {}
    jobs: list[dict[str, Any]] = []

    for sub in sorted(packets_dir.iterdir()):
        if not sub.is_dir():
            continue
        cid = sub.name
        meta = json.loads((sub / "meta.json").read_text(encoding="utf-8")) if (sub / "meta.json").is_file() else {}
        rc = resolve_reup_code(meta.get("channel") or cid)
        cfg = REUP_ROUTING[rc]
        d = REUP_DIRECTORS[rc]
        channel_map[cid] = rc

        video_p = sub / "video.mp4"
        beats_qc_p = sub / "beats_qc.jpg"
        cap = (sub / "caption.txt").read_text(encoding="utf-8") if (sub / "caption.txt").is_file() else ""
        scr = (sub / "script.txt").read_text(encoding="utf-8") if (sub / "script.txt").is_file() else ""

        obj = core_kit.analyze_video_objective(video_p, None, caption_text=cap, script_text=scr, genre_jp=cfg["genre_jp"])
        # Reup v1.0 open duration (>=60s, NO 74.5s ceiling!): remove Short bloated-duration flag & check >=60s floor for production
        obj["auto_flags"] = [f for f in (obj.get("auto_flags") or []) if not f.startswith("SHORT_BLOATED_DURATION")]
        dur_s = float(obj.get("duration_s") or 0.0)
        if not is_demo and not meta.get("is_demo") and 0.0 < dur_s < 59.5:
            obj["auto_flags"].append(f"REUP_UNDER_60S_FLOOR ({dur_s:.1f}s < 60s)")
        objective_map[cid] = obj

        audit_video = core_kit._ensure_qc_proxy(video_p) if video_p.is_file() else video_p

        for pid in cfg["personas"]:
            p = REUP_PERSONAS[pid]
            detailed = p.get("archetype") == "critical_factchecker"
            media_steps = _build_reup_media_steps(audit_video, beats_qc_p if beats_qc_p.is_file() else None, dur_s, detailed)
            prompt = (
                f"あなたは日本の視聴者「{p['name_ja']}（{p['age']}歳・{p['gender']}・{p['location']}・{p['job']}）」です。\n"
                f"即スワイプ地雷: {' ／ '.join(p['swipe_triggers'])}\n"
                f"保存・コメントしたくなるツボ: {' ／ '.join(p['engagement_triggers'])}\n"
                f"基準（9.0点アンカー）: {cfg['viral_anchor_jp']}\n\n"
                f"{media_steps}\n\n"
                f"【審査対象（完全ブラインド）】候補ID: `{cid}` | ジャンル: {cfg['genre_jp']}\n"
                f"キャプション:\n```\n{cap.strip()}\n```\nスクリプト:\n```\n{scr.strip()}\n```\n"
                f"確認後、`candidate_id`=\"{cid}\"、`persona_id`=\"{pid}\" で指定JSONスキーマを `finish` に渡せ。"
            )
            jobs.append({
                "candidate_id": cid, "channel_id": rc, "persona_id": pid, "kind": "persona",
                "role": f"{cid} | {p['name_ja']} ({p['age']}{p['gender']}·{p['archetype']})",
                "prompt": prompt, "schema": REUP_PERSONA_SCHEMA,
            })

        eb = obj.get("ebur128") or {}
        pcm = obj.get("pcm_audio") or {}
        mot = obj.get("motion") or {}
        dir_media = _build_reup_media_steps(audit_video, beats_qc_p if beats_qc_p.is_file() else None, dur_s, True)
        dir_prompt = (
            f"あなたは「{d['name_ja']}（{d['age']}歳・{d['role_ja']}）」です。\n"
            "【専任ディレクター厳格チェック】\n" + "\n".join(f"- {c}" for c in d["audit_checklist"]) + "\n"
            f"【FFmpeg事前計測（再計測不要）】総尺={dur_s}s | LUFS={eb.get('integrated_lufs')} | TP={eb.get('true_peak_dbtp')} | SNR05={pcm.get('speech_to_bed_snr_db')} dB | Frame0 Δ={mot.get('delta_0_06s')} | 自動警告={obj.get('auto_flags')}\n\n"
            f"{dir_media}\n\n"
            f"【審査対象】候補ID: `{cid}` | ジャンル: {cfg['genre_jp']}\n"
            f"キャプション:\n```\n{cap.strip()}\n```\nスクリプト:\n```\n{scr.strip()}\n```\n"
            f"確認後、`candidate_id`=\"{cid}\"、`persona_id`=\"{d['id']}\" で指定JSONスキーマを `finish` に渡せ。"
        )
        jobs.append({
            "candidate_id": cid, "channel_id": rc, "persona_id": d["id"], "kind": "director",
            "role": f"{cid} | Director {d['name_ja']} ({rc} Specialist)",
            "prompt": dir_prompt, "schema": REUP_DIRECTOR_SCHEMA,
        })

    return {
        "packets_dir": str(packets_dir.resolve()),
        "channel_map": channel_map,
        "objective": objective_map,
        "jobs": jobs,
    }


def aggregate_reup_verdicts(
    candidate_id: str,
    persona_verdicts: list[dict[str, Any]],
    director_verdict: dict[str, Any] | None = None,
    objective: dict[str, Any] | None = None,
    memory: dict[str, Any] | None = None,
) -> dict[str, Any]:
    mem = memory or load_reup_memory()
    cal = mem.get("persona_calibration", {})
    thresh = mem.get("pass_thresholds", {}).get("reup_commentary", {})

    p_scores, swipe_secs, ai_smells = [], [], []
    w_sum, w_tot = 0.0, 0.0
    past_3s = like_cnt = save_cnt = cmt_cnt = 0
    high_unorig_votes = 0
    jp_comments: list[str] = []

    for v in persona_verdicts:
        pid = v.get("persona_id", "")
        entry = cal.get(pid, {})
        w = float(entry.get("weight", 1.0))
        bias = float(entry.get("score_bias_offset", 0.0))
        sc = max(1.0, min(10.0, float(v.get("overall_score", 5.0)) + bias))
        p_scores.append(sc)
        w_sum += sc * w
        w_tot += w
        swipe_secs.append(float(v.get("swipe_second", 3.0)))
        if v.get("would_watch_past_3s"):
            past_3s += 1
        if v.get("would_like"):
            like_cnt += 1
        if v.get("would_save"):
            save_cnt += 1
        if v.get("would_comment"):
            cmt_cnt += 1
        if v.get("unoriginal_risk") == "HIGH":
            high_unorig_votes += 1
        ai_smells.append(float(v.get("ai_smell_score", 5.0)))
        c_txt = str(v.get("predicted_jp_comment") or "").strip()
        if c_txt:
            jp_comments.append(f"[{pid}] {c_txt}")

    n_p = max(len(persona_verdicts), 1)
    med_p = round(statistics.median(p_scores), 2) if p_scores else 0.0
    dir_sc = float(director_verdict.get("overall_score", med_p)) if director_verdict else med_p
    d_pid = (director_verdict or {}).get("persona_id", "director_r01_kurosawa")
    d_w = float(cal.get(d_pid, {}).get("weight", 1.35))
    if director_verdict:
        w_sum += dir_sc * d_w
        w_tot += d_w
    comp = round(w_sum / max(w_tot, 1e-6), 2)

    p_3s = (past_3s / n_p) * 100.0
    p_watch = statistics.mean(swipe_secs) if swipe_secs else 0.0
    if director_verdict:
        pred_3s = round(0.5 * p_3s + 0.5 * float(director_verdict.get("predicted_3s_hold_pct", p_3s)), 1)
        pred_watch = round(0.45 * p_watch + 0.55 * float(director_verdict.get("predicted_avg_watch_s", p_watch)), 2)
        pred_full = round(float(director_verdict.get("predicted_full_watch_pct", 0.0)), 1)
    else:
        pred_3s = round(p_3s, 1)
        pred_watch = round(p_watch, 2)
        pred_full = (
            round(100.0 * statistics.mean([float(v.get("predicted_finish_prob", 0.0)) for v in persona_verdicts]), 1)
            if persona_verdicts
            else 0.0
        )

    engage_rate = round(sum(1 for v in persona_verdicts if v.get("would_save") or v.get("would_comment")) / n_p, 2)
    avg_ai = round(statistics.mean(ai_smells), 2) if ai_smells else 0.0

    critical_flags: list[str] = []
    if director_verdict:
        critical_flags.extend([str(x) for x in (director_verdict.get("critical_flags") or []) if str(x).strip()])
        if director_verdict.get("audio_noise_flag_risk") == "HIGH":
            critical_flags.append("DIRECTOR_HIGH_AUDIO_NOISE_RISK")
        if director_verdict.get("unoriginal_risk") == "HIGH":
            critical_flags.append("DIRECTOR_HIGH_UNORIGINAL_RISK")
        if director_verdict.get("copyright_safe") is False:
            critical_flags.append("COPYRIGHT_FIREWALL_VIOLATION")
    if high_unorig_votes >= 2:
        critical_flags.append(f"PANEL_UNORIGINAL_WARNING ({high_unorig_votes}/{len(persona_verdicts)})")
    if objective:
        critical_flags.extend([f"OBJ:{x}" for x in (objective.get("auto_flags") or [])])

    min_med = float(thresh.get("median_overall_score_min", 7.8))
    min_dir = float(thresh.get("director_score_min", 7.5))
    min_3s = float(thresh.get("watch_past_3s_rate_min", 0.75)) * 100.0
    min_watch = float(thresh.get("predicted_avg_watch_s_min", 20.0))
    min_eng = float(thresh.get("organic_comment_or_save_rate_min", 0.40))
    max_ai = float(thresh.get("max_ai_smell_score", 3.5))

    failed: list[str] = []
    if med_p < min_med:
        failed.append(f"median_score {med_p} < {min_med}")
    if dir_sc < min_dir:
        failed.append(f"director_score {dir_sc:.2f} < {min_dir}")
    if pred_3s < min_3s:
        failed.append(f"3s_hold {pred_3s}% < {min_3s:.0f}%")
    if pred_watch < min_watch:
        failed.append(f"avg_watch {pred_watch}s < {min_watch:.0f}s")
    if engage_rate < min_eng:
        failed.append(f"save_or_comment {engage_rate:.2f} < {min_eng:.2f}")
    if avg_ai > max_ai:
        failed.append(f"ai_smell {avg_ai} > {max_ai}")
    if critical_flags:
        failed.append(f"critical_flags={len(critical_flags)}")

    if not failed:
        verdict = "PASS"
    elif comp < 5.5 or (director_verdict and director_verdict.get("verdict") == "KILL") or any("COPYRIGHT" in f for f in critical_flags):
        verdict = "KILL"
    else:
        verdict = "REVISE"

    return {
        "candidate_id": candidate_id,
        "composite_score": comp,
        "median_persona_score": med_p,
        "director_score": round(dir_sc, 2),
        "predicted_3s_hold_pct": pred_3s,
        "predicted_avg_watch_s": pred_watch,
        "predicted_full_watch_pct": pred_full,
        "save_or_comment_rate": engage_rate,
        "avg_ai_smell": avg_ai,
        "audio_noise_flag_risk": (director_verdict or {}).get("audio_noise_flag_risk", "UNKNOWN"),
        "unoriginal_risk": (director_verdict or {}).get("unoriginal_risk", "UNKNOWN"),
        "copyright_safe": (director_verdict or {}).get("copyright_safe", True),
        "critical_flags": critical_flags,
        "failed_thresholds": failed,
        "predicted_jp_comments": jp_comments,
        "top_3_fixes": (director_verdict or {}).get("top_3_fixes", []),
        "gate_verdict": verdict,
        "n_personas": len(persona_verdicts),
    }


def apply_reup_calibration(
    summary: dict[str, Any],
    memory_path: Path = REUP_CALIBRATION_PATH,
    batch_id: str | None = None,
    date_str: str | None = None,
) -> dict[str, Any]:
    mem = load_reup_memory(memory_path)
    today_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    eff_date = str(date_str or summary.get("date") or today_iso)
    eff_batch = str(batch_id or summary.get("batch_id") or f"reup_batch_{eff_date}")
    mem["updated_at"] = eff_date

    pcal = mem.setdefault("persona_calibration", {})
    for pid, adj in (summary.get("persona_adjustments") or {}).items():
        entry = pcal.setdefault(pid, {"weight": 1.0, "score_bias_offset": 0.0, "notes": ""})
        entry["score_bias_offset"] = adj.get("recommended_bias_offset", 0.0)
        entry["notes"] = f"Calibrated via {eff_batch} ({eff_date})"

    hist = mem.setdefault("backtest_history", [])
    rec = {
        "date": eff_date,
        "batch_id": eff_batch,
        "spearman_rho_score_vs_retention": summary.get("spearman_rho_score_vs_retention", 0.0),
        "unoriginal_flag_count": int(summary.get("unoriginal_flag_count", 0)),
        "avg_watch_mae_s": summary.get("avg_watch_mae_s", 0.0),
    }
    for i, old in enumerate(hist):
        if old.get("batch_id") == eff_batch:
            hist[i] = rec
            break
    else:
        hist.append(rec)

    memory_path.write_text(json.dumps(mem, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return mem


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Reup Studio v1.0 — 5 Dedicated Japanese Commentary Reup Studios (25 Agents)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_st = sub.add_parser("prepare-script-tournament")
    p_st.add_argument("--items", required=True)
    p_st.add_argument("--out", required=True)

    p_au = sub.add_parser("prepare-audit-jobs")
    p_au.add_argument("--packets-dir", required=True)
    p_au.add_argument("--out", required=True)
    p_au.add_argument("--demo", action="store_true")

    p_ag = sub.add_parser("aggregate")
    p_ag.add_argument("--verdicts", required=True)
    p_ag.add_argument("--out", default="")

    args = ap.parse_args(argv)
    if args.cmd == "prepare-script-tournament":
        raw = json.loads(Path(args.items).read_text(encoding="utf-8"))
        items = raw.get("items", raw) if isinstance(raw, dict) else raw
        doc = prepare_reup_script_tournament(items)
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Prepared Gate R2 Reup tournament: {len(doc['channels'])} channel(s) -> {out}")
        return 0
    if args.cmd == "prepare-audit-jobs":
        doc = prepare_reup_audit_jobs(Path(args.packets_dir), is_demo=args.demo)
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Prepared Gate R4 Reup audit: {len(doc['jobs'])} specialist jobs -> {out}")
        return 0
    if args.cmd == "aggregate":
        vdoc = json.loads(Path(args.verdicts).read_text(encoding="utf-8"))
        raw_map = vdoc.get("raw", vdoc)
        obj_map = vdoc.get("objective", {})
        agg = {
            cid: aggregate_reup_verdicts(cid, p.get("personas", []), p.get("director"), obj_map.get(cid))
            for cid, p in sorted(raw_map.items())
        }
        if args.out:
            Path(args.out).write_text(json.dumps({"objective": obj_map, "aggregated": agg}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(agg, ensure_ascii=False, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
