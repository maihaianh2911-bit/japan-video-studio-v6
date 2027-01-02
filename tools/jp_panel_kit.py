"""Tokyo Studio v6.5 — 9 Dedicated Channel Studios (9 Niche Directors + 36 Niche Japanese Personas = 45 Agents).

Upgrades the shared-panel v6.0 prototype into 9 completely dedicated, niche-native Japanese
editorial & audience studios — one per active Content Channel (`K01, K05, K10, K11, K12, K13, K14, K08, K06`):

  - 9 Dedicated Channel-Specific Japanese Directors (`CHANNEL_DIRECTORS`):
    Each Director is a domain specialist for THAT exact channel's Japanese TikTok/YouTube genre
    (e.g. NHK Political Archive Director for K01, @makotosan1.3 Tax Producer for K05,
    @yofukashi_misuteri Nocturnal Mystery Director for K10, @shinrinomado Watercolor Anime Director
    for K12, 35mm Family Cinema Director for K13, @nekosukizugi Geodesic Map Designer for K11/K14,
    NHK Historia / Century of Images Showrunners for 16:9 Long K08 & K06).
  - 36 Dedicated Channel-Specific Japanese Audience Personas (`PERSONAS`, 4 per channel):
    Every channel gets its OWN exact demographic mix:
      * 2 Core Target Fans (exact age/gender/region/save triggers for that channel)
      * 1 Impatient Scroll-Thumb Casual Viewer (0.0-2.5s scroll-stop stress test)
      * 1 Hyper-Critical Native Fact-Checker / Comment Tsukkomi (hunts TTS misreads, math/history
        errors, AI smell, caption bugs, and triggers real debate comments!)
  - Objective Scroll-Stop & Signal Meter (`analyze_video_objective`):
    Measures `LUFS / True Peak / LRA`, calibrated `PCM SNR05` (`p85 - p05 >= 13.0 dB`),
    `Frame-0 Motion Δ`, `Cover 35% Mobile Contrast / White-Void / Dark-Luma`, and caption lint.
  - Multi-Agent Aggregator, 3-Writer Script Tournament Builder & Empirical Backtest Calibrator.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import io
import json
import math
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
from typing import Any

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import tiktok_preflight as preflight  # noqa: E402

CALIBRATION_MEMORY_PATH = ROOT / "docs" / "CALIBRATION-MEMORY.json"


# ---------------------------------------------------------------------------
# 1. 9 Dedicated Channel-Specific Directors (`CHANNEL_DIRECTORS`)
# ---------------------------------------------------------------------------

CHANNEL_DIRECTORS: dict[str, dict[str, Any]] = {
    "K01": {
        "id": "director_k01_kuroda",
        "channel": "K01",
        "name_ja": "黒田誠",
        "age": 46,
        "gender": "M",
        "role_ja": "元NHK政治報道・皇室特番ディレクター（週刊文春・@iginkoe系アーカイブ縦型動画専門）",
        "audit_checklist": [
            "【皇室・政治の品格と史実/誤読検査】政治家名・役職名・憲法条文のTTS誤読（例: 島村農水大臣→薄い大臣）や漢字脱字（例: 罷免権→罷権）は一発で報道信頼を殺すため即KILL。",
            "【0.0秒実写顔アップ＆権力衝突フック】実在人物の鮮明な顔アップ＋赤年代バッジ＋権力対立の導入で3秒継続55%超を狙えているか。AI生成絵や戦国ネタ混入は禁止。",
            "【音声・カバー品質】-14.5 LUFS / SNR05>=13dBの抜けの良い男声、カバー画像に途中字幕の重複焼き込みがないか。",
            "【議論・保存誘発】名言「…」のキレと、昭和・平成・令和の視聴者が当時の記憶を語りたくなるコメント導線。",
        ],
    },
    "K05": {
        "id": "director_k05_morishita",
        "channel": "K05",
        "name_ja": "森下亮",
        "age": 39,
        "gender": "M",
        "role_ja": "元マネー現代編集長／@makotosan1.3・@burugori系 税金・手取り風刺動画プロデューサー",
        "audit_checklist": [
            "【円・％数値と保存表の破壊力】年収・税率・社保控除の具体的な円/％比較（保存率40〜62%の源泉）が正確か。フワッとした自己啓発AI論は即KILL。",
            "【無音通勤視聴者への字幕連続性】章見出し表示中も発話字幕が1秒も消えないこと（25秒字幕欠落は致命傷）。白地×白文字などの視認性事故ゼロ。",
            "【35%縮小カバー視認性】白背景カバーに74〜82px特大黒見出し＋深紅帯#C8102E＋強烈な風刺画がスマホ一覧で一撃で読めるか。",
            "【音声清潔度】重苦しいホラー低音ドローンBGMの混入厳禁。クリアな解説音声＋-14.5 LUFS / SNR05>=13dB。",
        ],
    },
    "K10": {
        "id": "director_k10_kamiya",
        "channel": "K10",
        "name_ja": "神谷怜",
        "age": 33,
        "gender": "M",
        "role_ja": "オカルト・禁足地・歴史ミステリー専門ディレクター（@yofukashi_misuteri・@zoku.zoku8系）",
        "audit_checklist": [
            "【TikTokノイズ警告『背景のノイズを減らす』ゼロ厳守】不気味BGMの低域うなりや甲高い笛ピークが声を濁らせていないか（SNR05>=13dB、-14.5 LUFS）。",
            "【TTS誤読による雰囲気崩壊チェック】『巨大墓だ→きょだいバカだ』等の失笑誤読は即KILL。重厚なミステリーの緊張感を維持せよ。",
            "【中央大見出しの滞留時間と暗さ管理】122px鮮紅見出し＋ルビは3.0〜3.8秒で潔く消し、黄金の甲冑や石室など主役映像を塞がないこと。暗部潰れ（平均輝度<45）警告。",
            "【Subject-First導入と史料考証】最初の2秒で禁足地・オーパーツの主役と謎を突きつけ、中国兵馬俑風の埴輪など雑なAI考証ミスを防ぐ。",
        ],
    },
    "K11": {
        "id": "director_k11_hayakawa",
        "channel": "K11",
        "name_ja": "早川駿",
        "age": 29,
        "gender": "M",
        "role_ja": "世界地図・地政学モーションデザイナー（@nekosukizugi・@naruhodo_chiri系 1,100万再生メソッド）",
        "audit_checklist": [
            "【Frame 0からの即座ポリゴン移動＆10〜14カット高速テンポ】0.0秒から球面ドラッグが動き出し、60〜66秒で中だるみなく比較を連打できているか。",
            "【地図ハイライトと説明の100%一致】ナレーションにない国（例: 無関係な緑のエジプト）が誤ハイライトされていないか、250国旗とメルカトル歪み解説が正確か。",
            "【世界地理キャプション整合性】国内テンプレ『あなたの県では』や内部名『credits.txt』の誤混入は即KILL。",
            "【音声・カバー品質】単調な電子マリンバ爆音ループ（SNR<13dB）禁止、カバーに途中字幕なし、TTS『全長は約→はやく』誤読ゼロ。",
        ],
    },
    "K12": {
        "id": "director_k12_shiraishi",
        "channel": "K12",
        "name_ja": "白石彩乃",
        "age": 34,
        "gender": "F",
        "role_ja": "深夜アニメ・心の言葉エッセイ演出家（@shinrinomado系 保存率43.5%メソッド）",
        "audit_checklist": [
            "【大人の声質適合性】38〜56歳女性視聴者が23:30に聴いて安らぐ落ち着いた大人トーンか（幼く甲高い360Hzアニメ少女声の違和感がないか）。",
            "【冒頭2.2秒フック＆60〜66秒の締まり】4秒超の静止ノート表紙引き延ばし・79秒の冗長尺は即KILL。2秒以内に感情が動く絵と言葉へ入れ。",
            "【字幕の顔面回避＆暗室可読性】62px明朝＋自然なぼかし背景幕が人物の顔・口を避けた下部安全帯（y~1280）に収まり、明るさ30%のスマホでもくっきり読めるか。",
            "【押し付けない余韻】説教臭いAI自己啓発臭を消し、思わず『保存』したくなる静かな気づきで締めているか。",
        ],
    },
    "K13": {
        "id": "director_k13_fujimoto",
        "channel": "K13",
        "name_ja": "藤本健太",
        "age": 45,
        "gender": "M",
        "role_ja": "35mm実写短編映画監督・夫婦家族ドラマ脚本監修（@true_minty・大人ドラマ系）",
        "audit_checklist": [
            "【冒頭文字三重衝突＆ネタバレ禁止】Scene 1に上部カード＋重複字幕＋下部ピルの3重詰め込みがないか（下部和紙ピルは結末シーン限定）。",
            "【Kodak Portra 35mmの温かな光】全編が陰鬱・真っ暗（平均輝度<80）で気分が沈む映像になっていないか。温かみのある生活光と自然な表情を評価。",
            "【致命的誤植・会話の自然さ】『無駄だ→無職だ』等の誤変換や、夫婦のリアルな温度感を壊す平坦AI朗読を徹底検品。2声会話演出の自然さも確認。",
            "【共感→いいね/コメント爆発力】中高年・既婚層が『まさにうちだ』とコメント欄に本音を書きたくなるリアルな日常描写か。",
        ],
    },
    "K14": {
        "id": "director_k14_yoshimura",
        "channel": "K14",
        "name_ja": "吉村拓海",
        "age": 31,
        "gender": "M",
        "role_ja": "47都道府県マップ雑学プロデューサー（@nekosukizugi国内・@moshimo_chizu系 コメント率30%設計）",
        "audit_checklist": [
            "【0.0秒都道府県ポリゴン即起動＆見切れ防止】冒頭0〜2秒で主役の県が画面外に飛び出さず、即座に比較対象へ重なり始めるか。",
            "【衛星地図シーム＆断面図ラベル完全検品】画面上端に衛星タイルの北端切れ目（単色紺帯）がないか、断面図に『海面0m・最高標高/山名』の数値ラベルがあるか。",
            "【TTS誤読＆キャプション整合性】『人口は約→じんこうはやく』誤読、沿岸県に『海なし県の方も』等のチグハグコピペは即KILL。",
            "【全国47都道府県ツッコミ誘発】東京中心バイアスを避け、北海道・関西・九州など全国の視聴者が地元コメントを投げたくなる比較か。",
        ],
    },
    "K08": {
        "id": "director_k08_nishimura",
        "channel": "K08",
        "name_ja": "西村正樹",
        "age": 54,
        "gender": "M",
        "role_ja": "元NHK歴史ドキュメンタリー総合演出（『8分でわかる日本史』16:9長尺専門）",
        "audit_checklist": [
            "【0.0秒歴史逆説フック＆5章8分構成】冒頭15秒で『なぜ最強集団が6年で散ったのか』と知的緊張を張り、第一章〜第五章の緩急で8分間ダレずに完走させるか。",
            "【16:9古写真単一滑走＆3D GSI DEM地形図】1写真1回の滑らかな+30%カメラワーク、国旗/隊旗（JP/MAKOTO/KINKI）付き3D戦場地形図の戦略的わかりやすさ。",
            "【ルビ付き明朝字幕＆希少漢字読み】幕末・戦国・明治の難読人名・地名に誤読やルビ抜けがないか（AivisSpeech 阿井田茂/Calmの風格と間合い）。",
            "【9:16縦カバーのNetflix級訴求力】実在人物の鮮烈な顔アップ＋墨黒×朱赤×金タイトルが縦フィードでも一撃で目を引くか。",
        ],
    },
    "K06": {
        "id": "director_k06_takayanagi",
        "channel": "K06",
        "name_ja": "高柳悠人",
        "age": 48,
        "gender": "M",
        "role_ja": "国際報道・『映像の世紀』系世界史ドキュメンタリー総合演出（『8分でわかる世界史』16:9長尺専門）",
        "audit_checklist": [
            "【0.0秒1文逆説疑問フック厳守】最初の1息で帝国・戦争の致命的矛盾を直接突きつけているか（14秒ダラダラ前置き紹介は即KILL）。",
            "【NARA/Public Domain実写資料＆250国旗3D世界地図】一次資料の迫力、3D世界地形図上の国旗・進軍矢印・地政学コールアウトの正確さ。",
            "【地政学・現代史の洞察と発音精度】外国地名・将軍名・軍事用語のカタカナ/ルビ発音（Shinjou Tomoharu/ノーマル）と、現代の東アジア・世界に繋がる余韻。",
            "【8分間の視聴維持設計】各章1.5分ごとの転換点（電撃崩壊→大逆転→消耗戦→現代の傷跡）で飽きさせない密度か。",
        ],
    },
    "K15": {
        "id": "director_k15_takahashi",
        "channel": "K15",
        "name_ja": "高橋直樹",
        "age": 37,
        "gender": "M",
        "role_ja": "鉄道・都市インフラ3Dマップ専門ディレクター（@kininaru_24 謎マップ・@nekomomo01 基準）",
        "audit_checklist": [
            "【国土地理院3D傾斜地形×OSM線路×2D図解の3層構成】静止写真スライドではなく、3D地形ブロック・発光線路/走る列車・中盤の2D仕組み図解で『なるほど！』を連打できているか。",
            "【商業合法クレジット＆鉄道考証】『出典：国土地理院／© OpenStreetMap contributors』表示、駅名・路線名・交直切替や連結分離の事実正確性。",
            "【音声清潔度と独自性】女性アナウンス声（VOICEVOX:No.7）の明瞭なテンポと -14.5 LUFS / SNR05>=13dB、専門用語のTTS誤読ゼロ。",
            "【保存＆地元コメント誘発】通勤・旅行で『今度確認したくなる』保存価値と、地元の不思議な駅・路線コメントが自然に生まれる締めか。",
        ],
    },
    "K16": {
        "id": "director_k16_kurokawa",
        "channel": "K16",
        "name_ja": "黒川遼",
        "age": 44,
        "gender": "M",
        "role_ja": "『戦場マップ』・60秒歴史ジオラマ専門ディレクター（古写真紙芝居ゼロ・100%動く3D戦場地形図専門）",
        "audit_checklist": [
            "【古写真スライド完全ゼロ・100%動く3D戦場地図】K01の二の舞（静止画スライド失格）を徹底回避し、3D地形・旧国領土色分け・動く進軍矢印・年号クロックで戦局が一目でわかるか。",
            "【明朝字幕＋自動ルビ＆難読武将名発音】戦国・幕末の難読地名・武将名にTTS誤読がなく、墨黒×金×朱赤の威厳ある品格を保てているか。",
            "【0.0秒戦局逆説フック＆一次史実】冒頭2秒で兵力差や地形の罠を突きつけ、創作セリフや誇張を排した一次史実ベースの構成か。",
            "【音声＆余韻】重厚な男声（青山龍星）＋横笛BGMの澄んだミックス（SNR05>=13dB）、押し付けCTAなしの余韻ある締めか。",
        ],
    },
    "K17": {
        "id": "director_k17_mizuno",
        "channel": "K17",
        "name_ja": "水野紗季",
        "age": 36,
        "gender": "F",
        "role_ja": "気象・防災・地球科学3Dマップ演出家（国土地理院・気象庁・防災科研J-SHIS準拠）",
        "audit_checklist": [
            "【煽り・偽予言ゼロの科学誠実性】『明日大地震が起きる』等の恐怖煽りは即KILL。気象庁・国土地理院・J-SHISの観測データに基づく冷静な仕組み解説か。",
            "【DEM標高・活断層・気流/津波可視化の説得力】3D地形上に活断層・P/S波・気流ストリーミング・実標高DEM浸水や2D断面図解が噛み合い、中学理科レベルで腑に落ちるか。",
            "【音声・視認性】落ち着いた科学ナレーション（AivisSpeech Morioki）＋暗色レーダー地図上の高コントラスト数値表示、SNR05>=13dB。",
            "【防災保存価値】『家族や地元のために保存しよう』と自然に思わせる実益と前向きな地域コメント導線があるか。",
        ],
    },
}

# Backward-compatible default Director alias (used when no explicit channel is passed)
DIRECTOR_KURODA: dict[str, Any] = CHANNEL_DIRECTORS["K01"]


# ---------------------------------------------------------------------------
# 2. 36 Dedicated Channel-Specific Japanese Audience Personas (`4` per channel × `9` channels)
#    Every channel has: [Core Fan 1, Core Fan 2, Impatient Casual Scroller, Hyper-Critical Fact/Comment Troll]
# ---------------------------------------------------------------------------

def _mk_persona(
    pid: str, channel: str, archetype: str, name_ja: str, age: int, gender: str,
    location: str, job: str, habit: str, swipes: list[str], engages: list[str], cmt_style: str,
) -> dict[str, Any]:
    return {
        "id": pid,
        "channel": channel,
        "archetype": archetype,
        "name_ja": name_ja,
        "age": age,
        "gender": gender,
        "location": location,
        "job": job,
        "viewing_habit": habit,
        "swipe_triggers": swipes,
        "engagement_triggers": engages,
        "comment_style": cmt_style,
    }


PERSONAS: dict[str, dict[str, Any]] = {
    # ===================== K01: Hoàng thất & Chính trị gia Nhật =====================
    "k01_sato_kenichi": _mk_persona(
        "k01_sato_kenichi", "K01", "core_fan", "佐藤健一", 54, "M", "埼玉県さいたま市", "製造業の部長",
        "埼京線の通勤電車で無音または小音量で政治・昭和平成史のショートを見る。",
        ["政治家の役職や人名の読み間違い", "ネットの噂レベルの薄い内容", "画面が眩しい白紙テンプレ感"],
        ["昭和・平成の政局裏話で当時の記憶が蘇る一次史実", "政治家の名言の背景にある権力衝突"],
        "『小泉劇場懐かしい、当時ニュース釘付けだったな』『憲法68条まで知らなかった』",
    ),
    "k01_watanabe_kazuko": _mk_persona(
        "k01_watanabe_kazuko", "K01", "core_fan", "渡辺和子", 64, "F", "愛知県名古屋市", "パート勤務・孫2人",
        "夕食後にリビングでiPhoneの文字大きめ設定で皇室・昭和史チャンネルを最後まで視聴。",
        ["皇室や歴史人物に対する敬意が欠ける軽い語り", "細くて読みにくい字幕・白抜け画面", "音声がこもって聞き取れない"],
        ["実在写真から伝わる品格と落ち着いた語り口", "思わず保存・家族に話したくなる知られざる逸話"],
        "『本当に立派な時代でしたね』『涙が出ました、ありがとうございます』",
    ),
    "k01_mori_ryota": _mk_persona(
        "k01_mori_ryota", "K01", "casual_scroller", "森亮太", 27, "M", "東京都中野区", "IT企業営業",
        "昼休みに0.8秒反射でスワイプ。政治に詳しくないので冒頭2秒で面白そうじゃなければ即飛ばす。",
        ["冒頭2秒が新聞の社説みたいに退屈", "誰の顔なのか・何が揉めているのか一瞬でわからない"],
        ["『自民党をぶっ壊す』級の1秒で伝わる劇的な対立フック", "60秒で戦後政治の大事件がスッキリわかる快感"],
        "『今の政治家より迫力エグくて草』『これ学校の授業でやってほしかった』",
    ),
    "k01_ishida_masaru": _mk_persona(
        "k01_ishida_masaru", "K01", "critical_factchecker", "石田勝", 61, "M", "東京都杉並区", "元新聞記者・現代史オタク",
        "歴史・政治動画の誤字・誤読・時系列ミスを即座に見抜いてコメント欄で厳しく指摘する辛口視聴者。",
        ["漢字の誤字脱字（例: 罷免権→罷権）", "TTSの恥ずかしい誤読（例: 農水大臣→薄い大臣）", "不自然なAI翻訳調・credits.txt漏れ"],
        ["一次資料・年代・発言引用が1ミリも狂っていない硬派な構成"],
        "『0:24「のうすい」だろ、AI任せでチェックしてないな』『罷免権の免が抜けてるぞ』",
    ),

    # ===================== K05: Kinh tế thực chiến & Thuế Yên =====================
    "k05_takahashi_yuji": _mk_persona(
        "k05_takahashi_yuji", "K05", "core_fan", "高橋雄二", 41, "M", "千葉県市川市", "年収800万台の会社員（課長代理）",
        "総武線の満員電車で無音視聴が多い。手取り・年収の壁・確定申告・社保節約ネタは即保存する。",
        ["章見出し中に字幕が消えて無音だと内容が途切れる", "具体的な手取り額の計算がないフワッとした話", "暗くてホラーっぽい不気味BGM"],
        ["年収800万→900万で手取りがどれだけ消えるか一目でわかる比較表（即保存）"],
        "『まさに今年これ食らったわ…保存した』『昇給して手取り率下がるの本当バグ』",
    ),
    "k05_nakano_ayumi": _mk_persona(
        "k05_nakano_ayumi", "K05", "core_fan", "中野歩美", 35, "F", "神奈川県横浜市", "共働き経理職・2児の母",
        "夜の家計簿チェック後に@makotosan1.3やお金系ショートをチェック。実益重視。",
        ["白地に小さい文字でスマホ一覧で何が書いてあるか読めない", "白帯に白文字など視認性崩壊", "説教臭い自己啓発トーン"],
        ["家族の控除や児童手当の所得制限など明日から使えるリアルな数字"],
        "『旦那に見せる用に保存しました！』『これ知らないと普通に数十万損するよね』",
    ),
    "k05_endo_kaito": _mk_persona(
        "k05_endo_kaito", "K05", "casual_scroller", "遠藤海斗", 24, "M", "大阪府大阪市", "新卒2年目の営業職",
        "帰宅後の布団で流し見。冒頭2秒が地味な紙芝居なら1.5秒でスワイプ。",
        ["冒頭5秒も同じ白カバー静止画が居座る", "専門用語だらけでテンポが遅く眠くなる"],
        ["風刺イラストの皮肉が効いていて『マジかよ日本の税金エグ』と1秒で掴まれる構成"],
        "『日本オワタｗ』『これから年収上がる気失せたわ』",
    ),
    "k05_kato_shingo": _mk_persona(
        "k05_kato_shingo", "K05", "critical_factchecker", "加藤真吾", 49, "M", "東京都港区", "税理士事務所勤務・FP1級",
        "TikTokのお金系動画の誤情報や過剰煽りを厳しくチェックするプロ視聴者。",
        ["累進課税の仕組みを誤解させる雑な計算（超過分のみ適用等を無視）", "国税庁出典と書きつつ中身がスカスカ", "BGMノイズが酷い"],
        ["税率・社保上限・控除額の数字が正確で、会社員の構造的罠を的確に突いている"],
        "『厳密には超過累進税率だから全体にかかるわけじゃないけど、社保と控除減はガチ』",
    ),

    # ===================== K10: Bí ẩn lịch sử & Cấm địa Nhật =====================
    "k10_tanaka_daisuke": _mk_persona(
        "k10_tanaka_daisuke", "K10", "core_fan", "田中大輔", 34, "M", "千葉県船橋市", "法人営業・都市伝説＆禁足地ファン",
        "夜22時以降に@yofukashi_misuteriや@zoku.zoku8をイヤホンで一気見するコアファン。",
        ["BGMに不快なノイズ・笛の甲高いピーク・声との干渉", "冒頭26秒も教科書スペックばかりで本命の謎が遅い", "70秒超のダレる尺"],
        ["0.0秒から禁足地・封印された黄金の甲冑の核心へ踏み込むゾクゾク感"],
        "『宮内庁が絶対調査させない理由マジでロマンある』『明治5年の記録ガチなの鳥肌』",
    ),
    "k10_suzuki_hina": _mk_persona(
        "k10_suzuki_hina", "K10", "core_fan", "鈴木陽菜", 23, "F", "東京都世田谷区", "広告代理店プランナー",
        "深夜にダーク系ショートを視聴。クリエイティブの安っぽさとAI量産臭に異常に敏感。",
        ["画面が真っ暗でスマホだと何が映っているかわからない", "中央見出しが14秒も居座って肝心の絵に被る", "全編1カット7秒の紙芝居AI画"],
        ["鮮烈な赤タイポ＋ルビ、実景とダークシネマの緩急、音の抜けの良さ"],
        "『鳥肌立った…最初の1秒の入り方うますぎる』『これ保存して夜また見よ』",
    ),
    "k10_nakamura_shota": _mk_persona(
        "k10_nakamura_shota", "K10", "casual_scroller", "中村翔太", 26, "M", "大阪府吹田市", "Webエンジニア",
        "爆速スワイプ層。冒頭3秒でAI感や読み間違いを感じたら即笑い飛ばしてスワイプ。",
        ["0:05『巨大墓→きょだいバカだ』等の致命的TTS誤読", "ミステリーと噛み合わない明るい和風笛BGM", "credits.txt漏れ"],
        ["『え、日本のど真ん中にそんな禁足地あるの？』と理系目線でも気になる実在ミステリー"],
        "『きょだいバカだで盛大に吹いたｗ』『音割れ直してくれたら最高なのに』",
    ),
    "k10_okada_tomoya": _mk_persona(
        "k10_okada_tomoya", "K10", "critical_factchecker", "岡田智也", 44, "M", "奈良県奈良市", "考古学好きの高校歴史教師",
        "古墳・古代史・オーパーツ動画の考証ミス（兵馬俑風の埴輪など）に一発で気づく専門家。",
        ["古墳時代なのに中国兵馬俑や戦国兜が出るAI絵の考証ミス", "史実と都市伝説を混同した断定表現"],
        ["史実（明治5年崩落記録など）と未解明の謎を誠実に分けて語る硬派なミステリー"],
        "『埴輪が完全に兵馬俑で草、でも明治5年のボストン美術館の甲冑話は本当なんだよな』",
    ),

    # ===================== K11: Địa lý Thế giới (chiri / world) =====================
    "k11_aoki_ren": _mk_persona(
        "k11_aoki_ren", "K11", "core_fan", "青木蓮", 22, "M", "京都府京都市", "大学生（国際関係専攻）",
        "@nekosukizugiと@naruhodo_chiriのヘビー視聴者。世界地図の錯覚や国境雑学を毎日見る。",
        ["0〜8秒も地図がノロノロ遅く動く・カット数が4シーンしかない", "メルカトル解説なのに地球儀展開図がない"],
        ["0.0秒からポリゴンが気持ちよく重なって『日本デカっ！ロシア縮んだ！』と視覚で驚く快感"],
        "『メルカトル図法ほんと詐欺レベルだよなｗ』『日本がロンドンからローマまで届くのヤバ』",
    ),
    "k11_yamamoto_koji": _mk_persona(
        "k11_yamamoto_koji", "K11", "core_fan", "山本浩二", 47, "M", "福岡県福岡市", "中小企業経営者・世界地理マニア",
        "晩酌しながら地理・地政学ショートをチェック。数値と面積比の正確さを重視。",
        ["チープな電子マリンバBGMがうるさく声に被る", "後半20秒同じ地図の使い回しでダレる", "TTS『全長は約→はやく』誤読"],
        ["面積・緯度・EEZなどのデータと地図ビジュアルが完全にシンクロする知的満足感"],
        "『アフリカ大陸のデカさは毎回驚くよな。グリーンランド比較もやってほしい』",
    ),
    "k11_hayashi_mia": _mk_persona(
        "k11_hayashi_mia", "K11", "casual_scroller", "林美亜", 29, "F", "東京都目黒区", "旅行会社勤務",
        "通勤中に海外ネタ・旅行系ショートを流し見。視覚が暗くてごちゃつくと2秒で飛ばす。",
        ["地図が暗く文字がTikTok右アイコン列に被る", "最初の2秒で何の比較か一目でわからない"],
        ["国旗バッジと都市名ラベルが一瞬でわかり、海外旅行トリビアとして友達に話したくなる"],
        "『え、イタリアからイギリスまで日本と同じ長さなの！？初めて知った！』",
    ),
    "k11_fukuda_kenji": _mk_persona(
        "k11_fukuda_kenji", "K11", "critical_factchecker", "福田健司", 36, "M", "神奈川県藤沢市", "GISエンジニア・地図警察",
        "地図動画の地理ミス・キャプションミスを容赦なくツッコむ『地図警察』。",
        ["世界地図なのにキャプションに『あなたの県では』コピペ事故", "関係ない国（エジプト等）が謎に緑ハイライトされるバグ", "面積比の曖昧な誇張"],
        ["球面等積移動（Geodesic）が正確で、ハイライト国とナレーションが100%一致"],
        "『世界地図動画なのに「あなたの県では」ってコピペ丸出しｗ』『なんでエジプトだけ緑なの？』",
    ),

    # ===================== K12: Tâm lý & Chữa lành Anime (kotoba) =====================
    "k12_takahashi_misaki": _mk_persona(
        "k12_takahashi_misaki", "K12", "core_fan", "高橋美咲", 38, "F", "神奈川県川崎市", "共働き・2児の母",
        "23:30の暗い寝室（画面明るさ30%）で心の疲れを癒やす言葉動画を見て、刺さったら保存する。",
        ["大人のエッセイなのにアニメ少女みたいな甲高い幼い声", "4秒以上ずっと本の表紙が止まっていて退屈", "字幕が薄く顔に被って読みづらい"],
        ["落ち着いた優しい声と温かな水彩アニメ、自分の本音を代弁してくれる静かな言葉"],
        "『ちょうど今日限界だったから涙出た…保存して見返します』",
    ),
    "k12_kobayashi_naomi": _mk_persona(
        "k12_kobayashi_naomi", "K12", "core_fan", "小林直美", 56, "F", "神奈川県横浜市", "病院勤務の看護師",
        "夜勤明けの静かな朝に心系チャンネルを視聴。耳に優しい音質と余韻を最重視。",
        ["耳が疲れるキンキンした高音TTS・過圧縮ミックス", "79秒もダラダラ同じことを繰り返す説教臭い構成"],
        ["60秒前後の過不足ない余韻、優しい人ほど黙って離れる心理への深い共感"],
        "『夜勤明けに刺さりすぎました。怒らなくなった時が本当に終わりですよね…』",
    ),
    "k12_saito_yuna": _mk_persona(
        "k12_saito_yuna", "K12", "casual_scroller", "斉藤結菜", 25, "F", "東京都渋谷区", "アパレル広報",
        "@shinrinomadoのファン。サムネと1秒目の雰囲気・色味・フォントの洗練度で0.5秒判断。",
        ["文字が画面ど真ん中でキャラの目や口に直撃している", "前のシーンの文字が薄く残るバグ", "いかにも量産AIっぽいテンプレ"],
        ["映画のワンシーンのような光と余白、スッと心に入る下部配置の美しい明朝字幕"],
        "『作画と空気感めっちゃ好き、これ誰にも言えなかった気持ちそのまんま』",
    ),
    "k12_miura_kaho": _mk_persona(
        "k12_miura_kaho", "K12", "critical_factchecker", "三浦香穂", 33, "F", "愛知県名古屋市", "臨床心理士・Webライター",
        "TikTokの量産ポエム・AI自己啓発の浅さや翻訳調の日本語に超辛口。",
        ["『実は〇〇なんです』等の薄っぺらいAIポエム量産臭", "credits.txt流出など雑な自動投稿感", "具体例ゼロの抽象論の繰り返し"],
        ["心理の機微を具体的な日常仕草（返信の速度・笑顔の奥）で描く本物の言葉の力"],
        "『よくあるコピペ心理学じゃなくて、具体的な行動描写がリアルで腑に落ちた』",
    ),

    # ===================== K13: Gia đình & Vợ chồng 35mm (otona) =====================
    "k13_matsumoto_keiko": _mk_persona(
        "k13_matsumoto_keiko", "K13", "core_fan", "松本恵子", 51, "F", "大阪府豊中市", "パート勤務・結婚24年",
        "夜の家事終わりに夫婦・熟年離婚・親子の実話ショートを視聴。共感すると即いいね＆コメント。",
        ["冒頭0秒で上・中・下に文字が3重に重なってゴチャゴチャ", "全編真っ暗で陰気くさい部屋", "誤植（例: 無駄→無職）で冷める"],
        ["35mmフィルムの温かな日常光の中で描かれる、結婚20年目のリアルなすれ違いと本音"],
        "『まさにうち。雑談しなくなった時からもう同居人です…』『これ夫に見てほしい』",
    ),
    "k13_watanabe_haruo": _mk_persona(
        "k13_watanabe_haruo", "K13", "core_fan", "渡辺春夫", 58, "M", "静岡県静岡市", "会社員・結婚30年",
        "定年が近づき夫婦関係や老後を意識し始めた男性層。説教ではなくハッとする気づきに反応。",
        ["夫だけを一方的に悪者にする極端な煽り", "平坦な棒読みAI音声で人間味がない"],
        ["『悪気なく雑談を聞き流していた』と自分の胸に刺さる等身大の夫婦描写・2声会話"],
        "『耳が痛い…今日帰ったら妻の話ちゃんと聞こうと思った』『ありがとう、気づかされた』",
    ),
    "k13_kubo_shiori": _mk_persona(
        "k13_kubo_shiori", "K13", "casual_scroller", "久保栞", 34, "F", "兵庫県神戸市", "結婚6年目の会社員",
        "寝る前にスマホ流し見。冒頭2秒が微動だにしない暗い静止画スライドショーだと即スワイプ。",
        ["冒頭4.5秒も同じ暗いAI静止画が止まったまま", "冒頭0秒で下部ピルが動画全体のオチをネタバレしている"],
        ["妻と夫のリアルな一言掛け合いから一気に引き込まれる短編ドラマ感"],
        "『結婚6年目だけどもう兆候あるかも…怖いから保存した』",
    ),
    "k13_ohashi_naoko": _mk_persona(
        "k13_ohashi_naoko", "K13", "critical_factchecker", "大橋直子", 46, "F", "東京都練馬区", "編集プロダクション校閲担当",
        "字幕の誤字脱字・文体ブレ・AI量産ドラマの不自然な日本語を許さない校閲のプロ。",
        ["『無駄だ→無職だ』等の致命的誤変換", "同じ意味の文を言い換えて引き伸ばすAI構成", "credits.txt漏れ"],
        ["一言一句にムダがなく、余韻ある結末ピルまで完璧に磨かれた脚本"],
        "『0:36「無職だ」になってて涙引っ込んだわｗ』『文字の配置がスッキリして見やすい』",
    ),

    # ===================== K14: Địa lý 47 Tỉnh Nhật (chiri / japan) =====================
    "k14_sasaki_daiki": _mk_persona(
        "k14_sasaki_daiki", "K14", "core_fan", "佐々木大輝", 32, "M", "岩手県盛岡市", "地元自治体職員・東北出身",
        "都道府県比較・地元ネタショートの大ファン。地元や隣県が出ると即コメント＆シェア。",
        ["主役の県が冒頭1秒で画面外に見切れる", "沿岸の岩手県なのにキャプションに『海なし県の方も』等の頓珍漢ミス"],
        ["『岩手って1都3県よりデカいのかよ！』と他県民が驚く立体マップ比較"],
        "『盛岡から宮古まで行くだけで県境越えるレベルで広いんよｗ』『岩手県民として誇らしい』",
    ),
    "k14_inoue_takumi": _mk_persona(
        "k14_inoue_takumi", "K14", "core_fan", "井上拓海", 28, "M", "神奈川県横浜市", "首都圏勤務のSE",
        "@nekosukizugiと@moshimo_chizuの登録者。通勤中に47都道府県ランキングや飛び地ネタを視聴。",
        ["0.0〜1.3秒が静止フリーズして動き出しが遅い", "66秒ずっと同じ眠いBGMループ"],
        ["自分の住む1都3県に他県がドカンと重なる視覚的インパクトとテンポの良さ"],
        "『首都圏3,700万人が岩手1県に収まるのバグすぎるだろｗ』『千葉と東京ちっさ！』",
    ),
    "k14_yamada_kenta": _mk_persona(
        "k14_yamada_kenta", "K14", "casual_scroller", "山田健太", 21, "M", "福岡県北九州市", "大学生",
        "九州目線でTikTok流し見。冒頭2秒が地味・暗い・ごちゃついていると即スワイプ。",
        ["画面上端に衛星地図の切れ目（紺の直線帯）が出ている素人バグ", "カバーに途中字幕『実は首都圏の1都3県を』が焼き込まれている"],
        ["3秒以内に『へぇマジか！』と視覚で理解できて、地元（福岡・九州）とも比べたくなる"],
        "『九州と比べたらどうなるんだろ？』『北海道抜きでこれヤバすぎ』",
    ),
    "k14_kobayashi_tetsu": _mk_persona(
        "k14_kobayashi_tetsu", "K14", "critical_factchecker", "小林徹", 50, "M", "長野県松本市", "測量・地理マニア（地形図コレクター）",
        "断面図・標高・人口データ・TTS読み間違いを徹底検証するガチ地理オタク。",
        ["断面図に標高・山名・単位ラベルが一切ない無地の三角線画", "TTS『人口は約→じんこうはやく』誤読", "面積や人口データの古さ・曖昧さ"],
        ["奥羽山脈・北上高地の標高や海面0m基準が明記された説得力ある断面図＋正確な統計"],
        "『0:21「人口早く115万人」って誤読してるぞ』『断面図に岩手山2,038mとか数値入れろよ』",
    ),

    # ===================== K08: Long-01 8分でわかる日本史 (16:9) =====================
    "k08_takeda_hiroshi": _mk_persona(
        "k08_takeda_hiroshi", "K08", "core_fan", "武田博", 57, "M", "兵庫県西宮市", "会社役員・NHK大河＆歴史秘話ファン",
        "夜にタブレットやスマホ横画面で8分日本史ドキュメンタリーをじっくり楽しむ層。",
        ["冒頭15秒で核心の問いが立たずダラダラ前置きする", "古写真の動きがカクつく・チープなAI絵ばかり"],
        ["墨黒×朱赤の重厚な画面設計、3D地形図による戦局解説、阿井田茂の落ち着いた語り"],
        "『8分でここまで濃密にまとめるの凄すぎる。西南戦争編も見たい』『鳥羽伏見の立体地図わかりやすい』",
    ),
    "k08_nakajima_yumi": _mk_persona(
        "k08_nakajima_yumi", "K08", "core_fan", "中島由美", 43, "F", "京都府宇治市", "司書・幕末史好き",
        "家事の合間や寝る前に歴史解説の長尺動画を完走視聴。難読漢字にルビがあると嬉しい。",
        ["幕末の人名・地名の読み間違いやルビ欠落", "BGMが大きすぎてナレーションの余韻を邪魔する"],
        ["一次史料の手紙や最期の言葉を誠実に引用し、歴史の無常とロマンを残す構成"],
        "『ルビがあってすごく見やすかったです。土方歳三の最期に涙が出ました』",
    ),
    "k08_ogawa_sho": _mk_persona(
        "k08_ogawa_sho", "K08", "casual_scroller", "小川翔", 29, "M", "東京都品川区", "コンサルタント（タイパ重視）",
        "TikTok縦フィードで9:16カバーを見て横画面8分を見るか3秒で決めるタイパ重視層。",
        ["9:16縦カバーの顔やタイトルが弱くて8分見る価値を感じない", "第2章以降でテンポが落ちて同じ話の繰り返しになる"],
        ["『なぜ最強集団はたった6年で散ったのか』とビジネス・組織論としても刺さる構造分析"],
        "『組織の硬直化と技術革新（剣vs大砲）の話として今の会社にも刺さるわ』",
    ),
    "k08_shimizu_akira": _mk_persona(
        "k08_shimizu_akira", "K08", "critical_factchecker", "清水晃", 66, "M", "鹿児島県鹿児島市", "元高校日本史教諭",
        "日本史長尺の史実考証・年号・地理関係・軍旗の正確さを厳格にチェック。",
        ["年号の誤りや俗説を史実のように語る雑な脚本", "3D地図の進軍方向や城の位置ズレ", "難読史料名の読みミス"],
        ["一次史料に基づき5章の因果関係（背景→転換→崩壊→遺産）が揺るぎない正統派構成"],
        "『田原坂の地形と徴兵軍の火力差をここまで正確に図解した動画は珍しい。見事だ』",
    ),

    # ===================== K06: Long-02 8分でわかる世界史 (16:9) =====================
    "k06_fujita_koichi": _mk_persona(
        "k06_fujita_koichi", "K06", "core_fan", "藤田耕一", 50, "M", "神奈川県鎌倉市", "外資系メーカー管理職・『映像の世紀』ファン",
        "夜の書斎で世界史・現代戦・帝国崩壊の8分ドキュメンタリーを横画面で視聴。",
        ["冒頭0.0秒から1文で核心を突かず、14秒も前置き紹介をする構成", "NARA実写資料の迫力不足・薄っぺらい教科書要約"],
        ["0.0秒の逆説疑問フック→極大対比→国旗付き3D世界地形図で地政学の本質を射抜く快感"],
        "『映像の世紀みたいで引き込まれた。たった15年で滅んだ秦の構造、現代にも通じるな』",
    ),
    "k06_kurokawa_sota": _mk_persona(
        "k06_kurokawa_sota", "K06", "core_fan", "黒川颯太", 26, "M", "愛知県名古屋市", "大学院生（国際政治）",
        "冷戦・中東・東アジア現代史の解説動画を日課で視聴。地図の分かりやすさで保存判断。",
        ["外国地名や司令官名のカタカナ発音崩れ", "3D世界地図に国旗や境界線がなく勢力図が頭に入らない"],
        ["北緯38度線や仁川上陸作戦などの戦略転換を3D世界地形図＋国旗で鮮やかに可視化"],
        "『仁川上陸作戦の挟み撃ちが立体地図で一発で理解できた！保存した』",
    ),
    "k06_suzuki_haruka": _mk_persona(
        "k06_suzuki_haruka", "K06", "casual_scroller", "鈴木遥", 31, "F", "東京都港区", "金融アナリスト",
        "教養として世界史8分動画を見るが、冒頭10秒で引き込まれなければすぐ別動画へ移る。",
        ["専門用語が多すぎてルビも補足もなく置いていかれる", "声が単調で3分あたりで眠くなる"],
        ["『100万の大軍を砕いたのは泥にまみれた900人の農民だった』級の鮮やかな対比ストーリー"],
        "『世界史苦手だったけど8分あっという間だった！ローマ帝国崩壊もやってほしい』",
    ),
    "k06_morimoto_ryu": _mk_persona(
        "k06_morimoto_ryu", "K06", "critical_factchecker", "森本龍", 42, "M", "大阪府堺市", "軍事史・世界史ライター",
        "世界史・戦争史の年号・兵力数・国旗（当時の政権旗vs現代旗）・因果の飛躍に鋭いツッコミ。",
        ["歴史の誇張・根拠のない兵力数字・現代視点の後知恵バイアス", "音声ノイズやBGMバランス破綻"],
        ["地政学的背景・兵站・指導者の誤算を冷徹かつ公正に描き切るNHK報道級の完成度"],
        "『陳勝・呉広の乱の900人から始皇帝の法家統治の限界まで筋が通っている。良作』",
    ),

    # ===================== K15: 鉄道・インフラ3Dマップ (chiri / infra) =====================
    "k15_okamoto_haruki": _mk_persona(
        "k15_okamoto_haruki", "K15", "core_fan", "岡本晴樹", 34, "M", "東京都練馬区", "ITインフラエンジニア・@kininaru_24ファン",
        "通勤の電車内で謎マップ系の鉄道・高速道路・都市インフラ3D解説を毎日保存して視聴。",
        ["線路の位置がデタラメな雑な直線", "技術的な理由をぼかして『諸説あり』で逃げる薄い内容"],
        ["3D地形と2D仕組み図解で『だから取手で本数が減るのか！』と一発で腑に落ちる瞬間"],
        "『地磁気観測所のせいで交流になる話、3D地図と図解でやっと理解できた！保存した』",
    ),
    "k15_taniguchi_mai": _mk_persona(
        "k15_taniguchi_mai", "K15", "core_fan", "谷口麻衣", 29, "F", "千葉県浦安市", "旅行会社企画・新幹線ユーザー",
        "身近な駅名や新幹線の豆知識が好き。専門用語が多すぎなければ最後まで見てシェアする。",
        ["鉄道オタク用語だらけで意味がわからない", "暗い画面で文字が読みにくい"],
        ["舞浜駅や盛岡駅切り離しなど、明日誰かに話したくなるわかりやすい2Dイラスト図解"],
        "『これ友達と新幹線乗るとき絶対気をつけなきゃ！わかりやすい』",
    ),
    "k15_sakamoto_yuto": _mk_persona(
        "k15_sakamoto_yuto", "K15", "casual_scroller", "坂本優斗", 22, "M", "埼玉県大宮市", "大学生",
        "TikTokを高速スワイプ。冒頭2秒で3D地図や動く列車が見えなければ即飛ばす。",
        ["冒頭が静止画みたいで退屈", "前置きが長くて本題に入らない"],
        ["冒頭0.0秒から3D地形上を光る路線や列車が走り出す爽快感とテンポの良さ"],
        "『3Dマップのクオリティ高すぎ、テレビの特番レベルじゃん』",
    ),
    "k15_kuroda_shigeru": _mk_persona(
        "k15_kuroda_shigeru", "K15", "critical_factchecker", "黒田茂", 53, "M", "神奈川県川崎市", "元鉄道保線技術者・乗り鉄",
        "駅名・線区・直流1500V/交流20000V・開業年などの誤りを即座に見抜いて厳しく指摘する。",
        ["駅名や車両形式の読み間違い・地理的ズレ", "出典クレジット不備や雑な図解"],
        ["国土地理院＋OSMの正確な線路描写と技術的に1ミリも嘘のない解説"],
        "『藤代〜取手間のデッドセクションと柿岡地磁気観測所の因果まで正確。見事』",
    ),

    # ===================== K16: 戦場・歴史マップ 9:16 (chiri / rekishi_map) =====================
    "k16_fujisawa_ryo": _mk_persona(
        "k16_fujisawa_ryo", "K16", "core_fan", "藤沢涼", 38, "M", "岐阜県大垣市", "メーカー営業・戦国＆大河ファン",
        "昼休みや就寝前に戦場マップ・合戦解説ショートを連続視聴。地形と進軍ルートが大好き。",
        ["ただの古写真スライドショー紙芝居", "合戦の配置や方角が地図上で合っていない"],
        ["3D立体地形図の上を東軍・西軍の進軍矢印が動き、年号と地形の罠が一目でわかる快感"],
        "『関ヶ原の地形で見ると西軍の鶴翼の陣がどれだけ有利だったか一発でわかるな！』",
    ),
    "k16_matsuda_kengo": _mk_persona(
        "k16_matsuda_kengo", "K16", "core_fan", "松田健吾", 49, "M", "京都府宇治市", "公務員・日本史好き",
        "歴史系のショート動画は声の重厚さと字幕の品格を重視。良い解説は保存して見返す。",
        ["軽いアニメ声やチャラいネットスラング", "漢字の読み間違い（例：関ヶ原・小早川等の誤読）"],
        ["重厚な男声ナレーション＋明朝ルビ字幕＋年号クロックのNHK特番のような品格"],
        "『60秒でここまで地形と戦局の本質が頭に入る歴史マップは最高ですね』",
    ),
    "k16_harada_rina": _mk_persona(
        "k16_harada_rina", "K16", "casual_scroller", "原田里奈", 25, "F", "東京都世田谷区", "Webデザイナー",
        "歴史は詳しくないが、ビジュアルが映画のようにカッコいい地図動画は思わず止まって見てしまう。",
        ["文字がゴチャついて難しそう", "ルビがなくて歴史用語が読めない"],
        ["墨黒×金のスタイリッシュな3D地形とルビ付き字幕で歴史オンチでもスッと理解できる設計"],
        "『歴史苦手だけど地図が動くからゲームみたいでめっちゃ分かりやすかった！』",
    ),
    "k16_yoshida_masao": _mk_persona(
        "k16_yoshida_masao", "K16", "critical_factchecker", "吉田正男", 58, "M", "愛知県岡崎市", "高校日本史教諭",
        "年号・勢力範囲・旧国名・一次史料と俗説の混同に厳しい目を持つ歴史のプロ。",
        ["一次史料を無視した創作セリフや俗説の断定", "旧国境界や地名のミス・誤読"],
        ["地形データと一次史実を誠実に結びつけ、わずか60秒で歴史の因果を射抜く構成"],
        "『桶狭間の地形考証もしっかり最新研究を踏まえている。授業の導入にも使いたい』",
    ),

    # ===================== K17: 日本の地形・防災・気象マップ 5A (chiri / bousai) =====================
    "k17_nakagawa_hiroshi": _mk_persona(
        "k17_nakagawa_hiroshi", "K17", "core_fan", "中川博", 43, "M", "静岡県静岡市", "建設コンサル・防災士資格持ち",
        "日本の地形・活断層・気象メカニズム・防災知識の動画を日常的にチェックし家族に共有する。",
        ["根拠のない『明日大地震！』系の恐怖煽りデマ", "標高や断層位置が適当な手抜き図"],
        ["国土地理院DEM・J-SHIS準拠の正確な活断層/気流/津波シミュレーションと冷静な科学解説"],
        "『煽らずに地形の仕組みで説明してくれるのが本当にありがたい。家族に共有した』",
    ),
    "k17_kato_yumi": _mk_persona(
        "k17_kato_yumi", "K17", "core_fan", "加藤由美", 37, "F", "新潟県新潟市", "看護師・2児の母",
        "冬の豪雪や地震など暮らしに直結する気象・地形の雑学に強く反応し保存・コメントする。",
        ["怖がらせるだけのホラー演出・不快な重低音ノイズ", "専門用語ばかりで難しい気象解説"],
        ["新潟の豪雪vs東京の快晴など身近な天気の疑問が3D地図＋2D断面図でスッキリ解ける快感"],
        "『新潟在住です！本当に越後山脈を越えた瞬間に空の色が変わるんですよね…納得』",
    ),
    "k17_morita_sho": _mk_persona(
        "k17_morita_sho", "K17", "casual_scroller", "森田翔", 23, "M", "大阪府吹田市", "大学院生",
        "普段はエンタメ中心だが、ビジュアルがすごい気流アニメーションや津波DEMシミュレーションには即止まる。",
        ["地味な静止地図で動きがない", "学校の退屈な地学の授業みたいな話し方"],
        ["レーダー風の光る気流・断層・標高3Dマップが0.0秒から動く圧倒的ビジュアル"],
        "『日本列島を真っ二つに割るフォッサマグナ、3Dで見ると迫力エグいな』",
    ),
    "k17_saito_takahiro": _mk_persona(
        "k17_saito_takahiro", "K17", "critical_factchecker", "斉藤隆弘", 51, "M", "宮城県仙台市", "気象予報士・防災研究ウォッチャー",
        "気象・地質・防災動画の数値誤差や科学的誤用（例：断層とプレート境界の混同）を厳しく検証する。",
        ["科学的に誤った用語混同・デマ煽り", "出典記載漏れや数値の桁間違い"],
        ["気象庁・国土地理院データと完全整合した図解と、冷静で誠実な防災リテラシー"],
        "『フェーン現象と日本海寒帯気団収束帯の説明が的確。科学動画として信頼できる』",
    ),
}


# ---------------------------------------------------------------------------
# 3. 9-Channel Studio Routing Matrix (Each channel -> 4 dedicated Personas + 1 dedicated Director!)
# ---------------------------------------------------------------------------

CHANNEL_ROUTING: dict[str, dict[str, Any]] = {
    "K01": {
        "name": "K01 — Hoàng thất & Chính trị gia Nhật (magazine)",
        "format": "short_9x16",
        "genre_jp": "日本現代史・政治・皇室ドキュメンタリー",
        "director_id": "director_k01_kuroda",
        "personas": ["k01_sato_kenichi", "k01_watanabe_kazuko", "k01_mori_ryota", "k01_ishida_masaru"],
        "viral_anchor_jp": (
            "参照基準（9.0点アンカー）: @iginkoe / @wakewakame_na_nichijou（84万〜592万再生・保存2.5万）。"
            "0.0秒から実在人物の鮮明な顔アップ＋赤の年代バッジ＋権力衝突フックで一気に引き込み、"
            "クリアな男声と淀みないテンポ（60〜69秒）で歴史の名言・裏話を突き刺す。"
        ),
    },
    "K05": {
        "name": "K05 — Kinh tế thực chiến & Thuế Yên (fushi)",
        "format": "short_9x16",
        "genre_jp": "日本の税金・お金・会社員風刺",
        "director_id": "director_k05_morishita",
        "personas": ["k05_takahashi_yuji", "k05_nakano_ayumi", "k05_endo_kaito", "k05_kato_shingo"],
        "viral_anchor_jp": (
            "参照基準（9.0点アンカー）: @makotosan1.3 / @burugori_official（55万〜398万再生・保存率40〜62%）。"
            "スマホ縮小でも一瞬で読める特大見出し＋赤帯＋強烈な風刺画、具体的な円・％の比較表で"
            "『知らなかったら損する』と即保存させる高コントラスト編集。"
        ),
    },
    "K10": {
        "name": "K10 — Bí ẩn lịch sử & Cấm địa Nhật (misuteri)",
        "format": "short_9x16",
        "genre_jp": "日本の都市伝説・歴史ミステリー・禁足地",
        "director_id": "director_k10_kamiya",
        "personas": ["k10_tanaka_daisuke", "k10_suzuki_hina", "k10_nakamura_shota", "k10_okada_tomoya"],
        "viral_anchor_jp": (
            "参照基準（9.0点アンカー）: @yofukashi_misuteri / @zoku.zoku8（40万〜430万再生）。"
            "ノイズゼロの澄んだ重低音ミックス、鮮烈な赤の特大中央見出し＋ルビ（3秒で解除）、"
            "実景とダークシネマ映像の緩急で3秒離脱を防ぎながら謎を畳み掛ける。"
        ),
    },
    "K11": {
        "name": "K11 — Địa lý Thế giới (chiri / world)",
        "format": "short_9x16",
        "genre_jp": "世界地理・世界地図の錯覚雑学",
        "director_id": "director_k11_hayakawa",
        "personas": ["k11_aoki_ren", "k11_yamamoto_koji", "k11_hayashi_mia", "k11_fukuda_kenji"],
        "viral_anchor_jp": (
            "参照基準（9.0点アンカー）: @nekosukizugi / @naruhodo_chiri（52万〜1,100万再生）。"
            "0.0秒から地図ポリゴンが滑らかに動き、10〜14カットの高速テンポで視覚的錯覚を連打。"
            "キャプションは世界地理に完全一致し、ツッコミコメントが殺到する。"
        ),
    },
    "K12": {
        "name": "K12 — Tâm lý & Chữa lành Anime (kotoba)",
        "format": "short_9x16",
        "genre_jp": "心の言葉・人間関係エッセイ",
        "director_id": "director_k12_shiraishi",
        "personas": ["k12_takahashi_misaki", "k12_kobayashi_naomi", "k12_saito_yuna", "k12_miura_kaho"],
        "viral_anchor_jp": (
            "参照基準（9.0点アンカー）: @shinrinomado ほか心系アニメ（39万〜100万再生・保存率43.5%）。"
            "冒頭2秒以内に感情が動く絵と一言を突き刺し、落ち着いた大人の声＋下部安全帯の62px明朝字幕、"
            "60〜66秒の無駄のない余韻で思わず保存させる。"
        ),
    },
    "K13": {
        "name": "K13 — Gia đình & Vợ chồng 35mm (otona)",
        "format": "short_9x16",
        "genre_jp": "夫婦・家族・大人の人間関係ドラマ",
        "director_id": "director_k13_fujimoto",
        "personas": ["k13_matsumoto_keiko", "k13_watanabe_haruo", "k13_kubo_shiori", "k13_ohashi_naoko"],
        "viral_anchor_jp": (
            "参照基準（9.0点アンカー）: @true_minty / 大人の夫婦ドラマ（57万〜240万再生・保存率43.7%）。"
            "35mmフィルム調の明るく温かな光、文字被りゼロのすっきりした冒頭、"
            "日常のリアルな会話と本音で中高年・既婚層の共感を直撃する。"
        ),
    },
    "K14": {
        "name": "K14 — Địa lý 47 Tỉnh Nhật (chiri / japan)",
        "format": "short_9x16",
        "genre_jp": "日本地理・都道府県雑学",
        "director_id": "director_k14_yoshimura",
        "personas": ["k14_sasaki_daiki", "k14_inoue_takumi", "k14_yamada_kenta", "k14_kobayashi_tetsu"],
        "viral_anchor_jp": (
            "参照基準（9.0点アンカー）: @nekosukizugi / @moshimo_chizu（37万〜94万再生・コメント率30%超）。"
            "0.0秒から都道府県の立体ポリゴンが即動き、全ての図解・断面図に数値ラベルが明確、"
            "全国47都道府県の視聴者が地元自慢・ツッコミを書きたくなる仕掛け。"
        ),
    },
    "K08": {
        "name": "K08 (Long-01) — 8分でわかる日本史 (rekishi / nihonshi 16:9)",
        "format": "long_16x9",
        "genre_jp": "8分でわかる日本史ドキュメンタリー（横画面16:9）",
        "director_id": "director_k08_nishimura",
        "personas": ["k08_takeda_hiroshi", "k08_nakajima_yumi", "k08_ogawa_sho", "k08_shimizu_akira"],
        "viral_anchor_jp": (
            "参照基準（9.0点アンカー）: NHK歴史秘話ヒストリア級・『8分でわかる日本史』横型長尺。"
            "0.0秒の逆説フックで掴み、古写真・錦絵の滑らかな単一カメラワークと3D地形図、"
            "5章構成で8分間ダレずに完走させる濃密な史実語り。"
        ),
    },
    "K06": {
        "name": "K06 (Long-02) — 8分でわかる世界史 (rekishi / sekaishi 16:9)",
        "format": "long_16x9",
        "genre_jp": "8分でわかる世界史・現代戦ドキュメンタリー（横画面16:9）",
        "director_id": "director_k06_takayanagi",
        "personas": ["k06_fujita_koichi", "k06_kurokawa_sota", "k06_suzuki_haruka", "k06_morimoto_ryu"],
        "viral_anchor_jp": (
            "参照基準（9.0点アンカー）: NHK映像の世紀級・『8分でわかる世界史』横型長尺。"
            "0.0秒の1文逆説疑問フック（前置き禁止）から即座に極大対比を畳み掛け、"
            "NARA実写資料と国旗付き3D世界地形図で知的好奇心を8分間維持する。"
        ),
    },
    "K15": {
        "name": "K15 (Map-3) — 鉄道・インフラ3Dマップ (chiri / infra3d)",
        "format": "short_9x16",
        "genre_jp": "日本の鉄道・新幹線・都市インフラ3Dマップ解説",
        "director_id": "director_k15_takahashi",
        "personas": ["k15_okamoto_haruki", "k15_taniguchi_mai", "k15_sakamoto_yuto", "k15_kuroda_shigeru"],
        "viral_anchor_jp": (
            "参照基準（9.0点アンカー）: @kininaru_24（謎マップ・80万再生）/ @nekomomo01（23万再生）。"
            "国土地理院3D傾斜地形ブロック＋OSM発光線路・走る列車＋中盤の2D仕組み図解＋古写真比較で、"
            "0%静止画スライド・高保存率を実現する知的インフラ解説。"
        ),
    },
    "K16": {
        "name": "K16 (Map-4) — 戦場・歴史マップ 9:16 (chiri / senjou)",
        "format": "short_9x16",
        "genre_jp": "戦場マップ・60秒で動く日本史・世界史3Dジオラマ",
        "director_id": "director_k16_kurokawa",
        "personas": ["k16_fujisawa_ryo", "k16_matsuda_kengo", "k16_harada_rina", "k16_yoshida_masao"],
        "viral_anchor_jp": (
            "参照基準（9.0点アンカー）: 『戦場マップ』・@nekosukizugi旧国分割（30万再生）。"
            "古写真紙芝居ゼロ！100%動く3D戦場地形図＋年号クロック＋旧国勢力色分け＋進軍矢印＋"
            "明朝ルビ字幕で、60〜72秒で合戦と歴史の分岐点を映画級に体感させる。"
        ),
    },
    "K17": {
        "name": "K17 (Map-5A) — 日本の地形・防災・気象マップ (chiri / bousai)",
        "format": "short_9x16",
        "genre_jp": "日本の地形・活断層・気象・防災科学3Dマップ解説",
        "director_id": "director_k17_mizuno",
        "personas": ["k17_nakagawa_hiroshi", "k17_kato_yumi", "k17_morita_sho", "k17_saito_takahiro"],
        "viral_anchor_jp": (
            "参照基準（9.0点アンカー）: 国土地理院DEM・気象庁・J-SHIS準拠の科学ビジュアライゼーション。"
            "恐怖煽り・偽予言完全ゼロ！3D標高レーダー地図＋活断層・気流/海流アニメーション・2D断面図解で、"
            "暮らしに直結する日本の自然メカニズムを明晰に解き明かし保存・共有を呼ぶ。"
        ),
    },
}

GENRE_TO_CHANNEL_HINT: dict[str, str] = {
    cfg["genre_jp"]: ch for ch, cfg in CHANNEL_ROUTING.items()
}


# ---------------------------------------------------------------------------
# 4. Strict JSON Schemas for Multi-Agent Workflow (`run_workflow`)
# ---------------------------------------------------------------------------

PERSONA_VERDICT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": [
        "candidate_id", "persona_id", "overall_score", "would_watch_past_3s",
        "swipe_second", "swipe_trigger", "predicted_finish_prob",
        "audio_score", "visual_score", "script_score", "ai_smell_score",
        "would_like", "would_save", "would_share", "would_comment",
        "predicted_jp_comment", "fatal_flaws", "audio_flaws", "visual_flaws",
        "script_caption_flaws", "strengths", "verdict",
    ],
    "properties": {
        "candidate_id": {"type": "string"},
        "persona_id": {"type": "string"},
        "overall_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "would_watch_past_3s": {"type": "boolean"},
        "swipe_second": {"type": "number", "minimum": 0.0, "maximum": 600.0},
        "swipe_trigger": {"type": "string"},
        "predicted_finish_prob": {"type": "number", "minimum": 0.0, "maximum": 1.0},
        "audio_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "visual_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "script_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "ai_smell_score": {"type": "number", "minimum": 0.0, "maximum": 10.0},
        "would_like": {"type": "boolean"},
        "would_save": {"type": "boolean"},
        "would_share": {"type": "boolean"},
        "would_comment": {"type": "boolean"},
        "predicted_jp_comment": {"type": "string"},
        "fatal_flaws": {"type": "array", "items": {"type": "string"}, "minItems": 0},
        "polish_suggestions": {"type": "array", "items": {"type": "string"}},
        "audio_flaws": {"type": "array", "items": {"type": "string"}},
        "visual_flaws": {"type": "array", "items": {"type": "string"}},
        "script_caption_flaws": {"type": "array", "items": {"type": "string"}},
        "strengths": {"type": "array", "items": {"type": "string"}},
        "verdict": {"type": "string", "enum": ["PASS", "REVISE", "KILL"]},
    },
}

DIRECTOR_VERDICT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": [
        "candidate_id", "persona_id", "overall_score", "predicted_3s_hold_pct",
        "predicted_avg_watch_s", "predicted_full_watch_pct", "audio_score",
        "audio_noise_flag_risk", "visual_score", "mobile_35pct_legibility_score",
        "frame0_hook_score", "script_pacing_score", "caption_quality_score",
        "critical_flags", "audio_flaws", "visual_flaws", "script_caption_flaws",
        "top_3_fixes", "verdict",
    ],
    "properties": {
        "candidate_id": {"type": "string"},
        "persona_id": {"type": "string"},
        "overall_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "predicted_3s_hold_pct": {"type": "number", "minimum": 0.0, "maximum": 100.0},
        "predicted_15s_hold_pct": {"type": "number", "minimum": 0.0, "maximum": 100.0},
        "predicted_avg_watch_s": {"type": "number", "minimum": 0.0, "maximum": 600.0},
        "predicted_full_watch_pct": {"type": "number", "minimum": 0.0, "maximum": 100.0},
        "audio_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "audio_noise_flag_risk": {"type": "string", "enum": ["LOW", "MEDIUM", "HIGH"]},
        "visual_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "mobile_35pct_legibility_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "frame0_hook_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "script_pacing_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "caption_quality_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "critical_flags": {"type": "array", "items": {"type": "string"}},
        "audio_flaws": {"type": "array", "items": {"type": "string"}},
        "visual_flaws": {"type": "array", "items": {"type": "string"}},
        "script_caption_flaws": {"type": "array", "items": {"type": "string"}},
        "top_3_fixes": {"type": "array", "items": {"type": "string"}, "minItems": 3},
        "verdict": {"type": "string", "enum": ["PASS", "REVISE", "KILL"]},
    },
}

LONG_DIRECTOR_VERDICT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": list(DIRECTOR_VERDICT_SCHEMA["required"]) + ["predicted_15s_hold_pct"],
    "properties": dict(DIRECTOR_VERDICT_SCHEMA["properties"]),
}


# ---------------------------------------------------------------------------
# 5. Objective Scroll-Stop & Signal Meter (FFmpeg + Pillow + NumPy)
# ---------------------------------------------------------------------------

def _probe_duration(video_path: Path, ffmpeg_bin: str) -> float:
    proc = subprocess.run(
        [ffmpeg_bin, "-nostdin", "-hide_banner", "-i", str(video_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr or "")
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def _measure_pcm_snr_and_hiss(video_path: Path, ffmpeg_bin: str) -> dict[str, float]:
    """Decode mono 48kHz PCM audio via FFmpeg: 3:1 downsample to 16kHz for SNR05/hiss, native 48kHz for click transients."""
    proc = subprocess.run(
        [
            ffmpeg_bin, "-nostdin", "-hide_banner", "-loglevel", "error",
            "-i", str(video_path),
            "-vn", "-ac", "1", "-ar", "48000", "-f", "s16le", "-",
        ],
        capture_output=True, timeout=45,
    )
    if proc.returncode != 0 or len(proc.stdout) < 96000:
        return {}
    samples_48k = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    n_16k = len(samples_48k) // 3
    samples = samples_48k[: n_16k * 3].reshape(n_16k, 3).mean(axis=1)
    hop = 1600
    n_frames = len(samples) // hop
    if n_frames < 10:
        return {}
    framed = samples[: n_frames * hop].reshape(n_frames, hop)
    rms = np.sqrt(np.mean(framed * framed, axis=1) + 1e-12)
    rms_db = 20.0 * np.log10(rms + 1e-12)

    nz = np.flatnonzero(rms_db > -75.0)
    if len(nz) < 8:
        non_silent = rms_db
        interior = rms_db
    else:
        non_silent = rms_db[nz]
        interior = rms_db[nz[0] : nz[-1] + 1]
    speech_db = float(np.percentile(non_silent, 85))
    bed_floor_db = float(np.percentile(interior, 5))
    snr_db = speech_db - bed_floor_db

    # Unified Gate 4/Gate 5 dead-air & 48kHz ultrasonic digital click metrics (100% parity with tools/tiktok_preflight.py)
    max_dead_f, cur_dead = 0, 0
    for val in interior:
        if val <= -62.0:
            cur_dead += 1
            if cur_dead > max_dead_f:
                max_dead_f = cur_dead
        else:
            cur_dead = 0
    max_dead_air_s = round(max_dead_f * 0.1, 2)
    click_count = 0
    if len(samples_48k) >= 960:
        d2 = np.abs(samples_48k[2:] - 2.0 * samples_48k[1:-1] + samples_48k[:-2])
        c_hop = 2400
        n_c = len(d2) // c_hop
        if n_c > 0:
            d2_w = d2[: n_c * c_hop].reshape(n_c, c_hop)
            s_w = samples_48k[1 : 1 + n_c * c_hop].reshape(n_c, c_hop)
            w_rms = np.sqrt(np.mean(s_w * s_w, axis=1) + 1e-8)
            w_med = np.median(d2_w, axis=1) + 1e-5
            w_peak = np.max(d2_w, axis=1)
            thr = np.maximum(0.55, np.maximum(w_rms * 14.0, w_med * 24.0))
            click_count = int(np.sum(w_peak > thr))

    bed_mask = rms_db <= (bed_floor_db + 3.0)
    bed_frames = framed[bed_mask]
    if len(bed_frames) == 0:
        bed_frames = framed[: min(20, len(framed))]
    spec = np.abs(np.fft.rfft(bed_frames, axis=1)) ** 2
    freqs = np.fft.rfftfreq(hop, d=1.0 / 16000.0)
    total_e = float(np.sum(spec) + 1e-12)
    hf_e = float(np.sum(spec[:, freqs >= 3500.0]))
    low_drone_e = float(np.sum(spec[:, (freqs >= 40.0) & (freqs <= 250.0)]))
    return {
        "speech_rms_db": round(speech_db, 2),
        "bed_floor_rms_db": round(bed_floor_db, 2),
        "speech_to_bed_snr_db": round(snr_db, 2),
        "bed_hf_hiss_ratio": round(hf_e / total_e, 4),
        "bed_low_drone_ratio": round(low_drone_e / total_e, 4),
        "click_count": click_count,
        "max_dead_air_s": max_dead_air_s,
    }


def _extract_frame_rgb(video_path: Path, ffmpeg_bin: str, ts: float, w: int = 270, h: int = 480) -> np.ndarray | None:
    scale_expr = f"scale='if(gt(iw,ih),{max(w, h)},{min(w, h)})':'if(gt(iw,ih),{min(w, h)},{max(w, h)})'"
    proc = subprocess.run(
        [
            ffmpeg_bin, "-nostdin", "-hide_banner", "-loglevel", "error",
            "-ss", f"{ts:.2f}", "-i", str(video_path),
            "-frames:v", "1", "-vf", scale_expr, "-f", "image2pipe", "-vcodec", "png", "-",
        ],
        capture_output=True, timeout=20,
    )
    if proc.returncode != 0 or not proc.stdout:
        return None
    try:
        with Image.open(io.BytesIO(proc.stdout)) as raw_im:
            return np.asarray(raw_im.convert("RGB"), dtype=np.float32)
    except Exception:
        return None


def _measure_cover_mobile35(cover_path: Path) -> dict[str, float]:
    if not cover_path.is_file():
        return {}
    try:
        with Image.open(cover_path) as raw_im:
            im = raw_im.convert("RGB")
    except Exception:
        return {}
    arr = np.asarray(im, dtype=np.float32)
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    small_w = max(180, int(im.width * 0.35))
    small_h = max(180, int(im.height * 0.35))
    small = im.resize((small_w, small_h), Image.Resampling.LANCZOS).convert("L")
    edges = np.asarray(small.filter(ImageFilter.FIND_EDGES), dtype=np.float32)
    return {
        "mean_luma": round(float(luma.mean()), 1),
        "p90_luma": round(float(np.percentile(luma, 90)), 1),
        "dark_pixel_ratio": round(float((luma < 45.0).mean()), 3),
        "white_void_ratio": round(float((luma > 240.0).mean()), 3),
        "mobile35_edge_energy": round(float(edges.mean()), 2),
        "mobile35_contrast_std": round(float(np.asarray(small, dtype=np.float32).std()), 1),
    }


def _lint_caption(caption_text: str, genre_jp: str = "") -> list[str]:
    issues: list[str] = []
    txt = caption_text or ""
    tags = re.findall(r"[#＃][^\s#＃]+", txt)
    if len(tags) > 6:
        issues.append(f"Hashtag quá nhiều ({len(tags)} tags; tối đa 6)")
    if len(tags) < 3:
        issues.append(f"Thiếu hashtag bản xứ ({len(tags)} tags)")
    spam_tags = [t for t in tags if t.replace("＃", "#").lower() in ("#fyp", "#foryou", "#foryoupage", "#おすすめ", "#バズりたい", "#拡散希望", "#運営さん大好き")]
    if spam_tags:
        issues.append(f"Hashtag spam bị TikTok Nhật giảm phân phối: {', '.join(spam_tags)}")
    if any(tok in txt.lower() for tok in ("credits.txt", "wikimedia", "public domain", "voicevox:")):
        issues.append("LỖI NGHIÊM TRỌNG: Lộ chuỗi kỹ thuật/credits trong caption")
    if "世界地理" in genre_jp and ("あなたの県" in txt or "都道府県" in txt):
        issues.append("LỖI NGHIÊM TRỌNG: Copy-paste 'あなたの県では/都道府県' sang kênh Địa lý Thế giới")
    if "？" not in txt and "?" not in txt and "🌙" not in txt:
        issues.append("Thiếu câu hỏi hoặc lời mời tương tác cuối caption")
    return issues


def analyze_video_objective(
    video_path: Path,
    cover_path: Path | None = None,
    caption_text: str = "",
    script_text: str = "",
    genre_jp: str = "",
    format_kind: str = "",
) -> dict[str, Any]:
    ff = preflight._find_ffmpeg()
    result: dict[str, Any] = {
        "video_exists": video_path.is_file(),
        "duration_s": 0.0,
        "ebur128": {},
        "pcm_audio": {},
        "motion": {},
        "cover_mobile35": {},
        "pacing": {},
        "caption_issues": [],
        "auto_flags": [],
    }
    flags: list[str] = []

    if cover_path and cover_path.is_file():
        result["cover_mobile35"] = _measure_cover_mobile35(cover_path)
        if not result["cover_mobile35"]:
            flags.append("COVER_UNREADABLE")
        elif result["cover_mobile35"].get("white_void_ratio", 0.0) > 0.62:
            flags.append(f"COVER_WHITE_VOID ({result['cover_mobile35']['white_void_ratio']*100:.0f}% white)")

    clean_chars = len(re.sub(r"\s+", "", script_text or ""))
    result["pacing"] = {"script_chars": clean_chars, "chars_per_sec": 0.0}
    cap_issues = _lint_caption(caption_text, genre_jp)
    result["caption_issues"] = cap_issues
    for ci in cap_issues:
        if "LỖI NGHIÊM TRỌNG" in ci:
            flags.append(ci)

    if not video_path.is_file():
        flags.append("VIDEO_MISSING")
        if format_kind == "long_16x9" and (cover_path is None or cover_path.name != "cover_9x16.png" or not cover_path.is_file()):
            flags.append("LONG_MISSING_COVER_9X16")
        result["auto_flags"] = flags
        return result
    if not ff:
        flags.append("FFMPEG_MISSING")
        if format_kind == "long_16x9" and (cover_path is None or cover_path.name != "cover_9x16.png" or not cover_path.is_file()):
            flags.append("LONG_MISSING_COVER_9X16")
        result["auto_flags"] = flags
        return result

    dur = _probe_duration(video_path, ff)
    result["duration_s"] = round(dur, 2)
    result["pacing"]["chars_per_sec"] = round(clean_chars / dur, 2) if dur > 1.0 and clean_chars > 0 else 0.0
    ebur = preflight.measure_audio_ebur128(video_path, ffmpeg_bin=ff) or {}
    result["ebur128"] = ebur
    pcm = _measure_pcm_snr_and_hiss(video_path, ff)
    result["pcm_audio"] = pcm

    f0 = _extract_frame_rgb(video_path, ff, 0.04)
    f06 = _extract_frame_rgb(video_path, ff, 0.60)
    f14 = _extract_frame_rgb(video_path, ff, 1.40)
    f_mid = _extract_frame_rgb(video_path, ff, min(max(dur * 0.35, 5.0), max(dur - 2.0, 1.0)))
    motion: dict[str, float] = {}
    if f0 is not None and f06 is not None:
        motion["delta_0_06s"] = round(float(np.abs(f06 - f0).mean()), 2)
    if f0 is not None and f14 is not None:
        motion["delta_0_14s"] = round(float(np.abs(f14 - f0).mean()), 2)
    if f0 is not None:
        l0 = 0.299 * f0[:, :, 0] + 0.587 * f0[:, :, 1] + 0.114 * f0[:, :, 2]
        motion["frame0_mean_luma"] = round(float(l0.mean()), 1)
    if f_mid is not None:
        lm = 0.299 * f_mid[:, :, 0] + 0.587 * f_mid[:, :, 1] + 0.114 * f_mid[:, :, 2]
        motion["mid_mean_luma"] = round(float(lm.mean()), 1)
    result["motion"] = motion

    eff_fmt = format_kind or ("long_16x9" if dur >= 180.0 else "short_9x16")
    if ebur:
        lufs = ebur.get("integrated_lufs", -14.5)
        tp = ebur.get("true_peak_dbtp", -1.5)
        if lufs < -17.5 or lufs > -12.0:
            flags.append(f"AUDIO_LUFS_OUT_OF_RANGE ({lufs:.1f} LUFS)")
        if tp > -0.5:
            flags.append(f"AUDIO_TRUE_PEAK_CLIP ({tp:.1f} dBTP)")
    if pcm and pcm.get("speech_to_bed_snr_db", 99.0) < 13.0:
        flags.append(
            f"AUDIO_LOW_SNR_NOISE_RISK (SNR05={pcm['speech_to_bed_snr_db']:.1f} dB < 13.0 dB, bed={pcm['bed_floor_rms_db']:.1f} dBFS)"
        )
    if pcm and pcm.get("click_count", 0) >= 12:
        flags.append(f"AUDIO_CLICK_STORM ({pcm['click_count']} digital PCM clicks >= 12)")
    if pcm and eff_fmt != "long_16x9" and pcm.get("max_dead_air_s", 0.0) > 3.2:
        flags.append(f"AUDIO_DEAD_AIR ({pcm['max_dead_air_s']:.1f}s interior silence > 3.2s)")
    if eff_fmt != "long_16x9" and motion.get("delta_0_06s", 99.0) < 0.85:
        flags.append(f"FRAME0_STATIC_FREEZE (delta_0_06s={motion['delta_0_06s']})")
    if eff_fmt == "short_9x16" and dur > 74.5:
        flags.append(f"SHORT_BLOATED_DURATION ({dur:.1f}s > 74.5s)")
    if eff_fmt == "long_16x9" and (cover_path is None or cover_path.name != "cover_9x16.png" or not cover_path.is_file()):
        flags.append("LONG_MISSING_COVER_9X16")
    result["auto_flags"] = flags
    return result


# ---------------------------------------------------------------------------
# 6. Blind Prompt Builders (Channel-Dedicated Personas & Channel-Dedicated Directors)
# ---------------------------------------------------------------------------

def _ensure_qc_proxy(video_path: Path, ffmpeg_bin: str | None = None, max_mb: float = 15.0) -> Path:
    """Create a lightweight 540p/720p QC proxy (`qc_video.mp4`, ~2-13 MB) whenever master `video.mp4` > max_mb.

    Preserves 100% of original audio/visual auditability while preventing `read_file` media size limits
    (>45 MB returning `omitted: unavailable`) and slashing local RAM/CPU decoding load by ~6-10x.
    Objective telemetry (LUFS, True Peak, SNR05, Frame-0 motion) always measures the untouched master `video.mp4`.
    """
    proxy = video_path.with_name("qc_video.mp4")
    if not video_path.is_file():
        return video_path
    size_mb = video_path.stat().st_size / (1024.0 * 1024.0)
    if size_mb <= max_mb:
        # Remove any stale proxy left over from a larger earlier render round
        proxy.unlink(missing_ok=True)
        return video_path
    if proxy.is_file() and proxy.stat().st_size > 100_000 and proxy.stat().st_mtime >= video_path.stat().st_mtime:
        if proxy.stat().st_size / (1024.0 * 1024.0) <= 40.0:
            return proxy
    ff = ffmpeg_bin or preflight._find_ffmpeg()
    if not ff:
        if proxy.is_file() and proxy.stat().st_mtime < video_path.stat().st_mtime:
            proxy.unlink(missing_ok=True)
        return video_path
    # Tokyo Studio v8.0: 1-pass constrained VBR targeting <=13.8 MB (eliminates CRF28->CRF32 double-encode on 7-8 min Longs!)
    dur_s = _probe_duration(video_path, ff) or 70.0
    is_long_vid = dur_s >= 150.0
    scale_expr = "scale='if(gt(iw,ih),720,540)':-2"
    a_kbps = 64 if is_long_vid else 96
    v_max_kbps = min(1400, max(190, int(((max_mb - 1.2) * 8192.0 / max(dur_s, 1.0)) - a_kbps)))
    tmp_proxy = video_path.with_name(f".qc_video.{os.getpid()}.tmp.mp4")
    for preset_name, crf in (("superfast", 28), ("veryfast", 33)):
        tmp_proxy.unlink(missing_ok=True)
        try:
            proc = subprocess.run(
                [
                    ff, "-y", "-nostdin", "-hide_banner", "-loglevel", "error",
                    "-i", str(video_path),
                    "-vf", scale_expr,
                    "-c:v", "libx264", "-preset", preset_name, "-crf", str(crf),
                    "-maxrate", f"{v_max_kbps}k", "-bufsize", f"{v_max_kbps * 2}k",
                    "-threads", "2",
                    "-c:a", "aac", "-b:a", f"{a_kbps}k", "-ac", "1",
                    "-movflags", "+faststart", str(tmp_proxy),
                ],
                capture_output=True,
                timeout=180,
            )
        except (subprocess.TimeoutExpired, OSError):
            tmp_proxy.unlink(missing_ok=True)
            continue
        if proc.returncode == 0 and tmp_proxy.is_file() and tmp_proxy.stat().st_size > 100_000:
            tmp_mb = tmp_proxy.stat().st_size / (1024.0 * 1024.0)
            if tmp_mb <= max_mb or (crf >= 32 and tmp_mb <= 44.0):
                os.replace(tmp_proxy, proxy)
                return proxy
        tmp_proxy.unlink(missing_ok=True)
    # Never leave a stale proxy behind when fresh transcode failed/timed out
    if proxy.is_file() and proxy.stat().st_mtime < video_path.stat().st_mtime:
        proxy.unlink(missing_ok=True)
    return video_path


def _resolve_audit_video_path(packet_dir: Path) -> Path:
    video_p = (packet_dir / "video.mp4").resolve()
    qc_p = (packet_dir / "qc_video.mp4").resolve()
    if qc_p.is_file() and 100_000 < qc_p.stat().st_size <= 44 * 1024 * 1024:
        if (not video_p.is_file()) or qc_p.stat().st_mtime >= video_p.stat().st_mtime:
            return qc_p
    return video_p


def load_calibration_memory(path: Path = CALIBRATION_MEMORY_PATH) -> dict[str, Any]:
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"persona_calibration": {}, "empirical_laws": [], "pass_thresholds": {}}


def _lookup_persona_cal(cal: dict[str, Any], pid: str) -> dict[str, Any]:
    """Lookup calibration entry by exact v6.5/v7.0 ID, with automatic suffix fallback for legacy v6.0 keys."""
    if not pid or not isinstance(cal, dict):
        return {}
    if pid in cal:
        return cal[pid]
    # e.g. 'k01_sato_kenichi' -> 'sato_kenichi'
    if "_" in pid:
        tail = pid.split("_", 1)[1]
        if tail in cal:
            return cal[tail]
    if pid.startswith("director_") and "director_kuroda" in cal:
        return cal["director_kuroda"]
    return {}


def _infer_format_kind(
    candidate_id: str,
    objective: dict[str, Any] | None = None,
    format_map: dict[str, str] | None = None,
    channel_map: dict[str, str] | None = None,
) -> str:
    """Resolve 'long_16x9' vs 'short_9x16' deterministically so Long channels K06/K08 are never graded as Shorts."""
    if format_map and candidate_id in format_map:
        return str(format_map[candidate_id])
    ch = str((channel_map or {}).get(candidate_id) or candidate_id).upper()
    if ch in CHANNEL_ROUTING:
        return str(CHANNEL_ROUTING[ch]["format"])
    for long_code in ("K06", "K08", "KENH06", "KENH08", "LONG-01", "LONG-02"):
        if long_code in candidate_id.upper():
            return "long_16x9"
    dur = float((objective or {}).get("duration_s") or 0.0)
    if dur >= 180.0:
        return "long_16x9"
    return "short_9x16"


def _overlaps_living_anchor(anchor_str: str, current_text: str) -> bool:
    """Detect when a stored 9.0-point living anchor overlaps the exact script/topic currently under blind review."""
    if not anchor_str or not current_text:
        return False
    norm_a = re.sub(r"[\s、。！？「」『』（）()・…―—:：]", "", anchor_str)
    norm_c = re.sub(r"[\s、。！？「」『』（）()・…―—:：]", "", current_text)
    if len(norm_a) < 12 or len(norm_c) < 12:
        return False
    probe = norm_a[:90]
    for i in range(0, max(1, len(probe) - 11), 3):
        chunk = probe[i : i + 12]
        if len(chunk) == 12 and chunk in norm_c:
            return True
    return False


def _format_channel_memory_brief(
    channel_id: str,
    memory: dict[str, Any] | None = None,
    current_text: str = "",
) -> str:
    """Render per-channel living few-shot anchors (9.0 vs 5.0) and empirical pitfall memory from CALIBRATION-MEMORY.json.

    Automatically suppresses `anchor_9_0` when `current_text` matches that exact living anchor so blind Gate 2/3/5
    judges never suffer self-anchor data-leakage bias when evaluating the anchor's own story.
    """
    ch = _normalize_channel_code(channel_id)
    if not ch:
        return ""
    mem = memory or load_calibration_memory()
    parts: list[str] = []
    anchors = (mem.get("channel_viral_anchors_fewshot") or {}).get(ch) or {}
    if anchors:
        a9 = str(anchors.get("anchor_9_0") or "").strip()
        if a9 and _overlaps_living_anchor(a9, current_text):
            a9 = ""
        a5 = str(anchors.get("anchor_5_0") or "").strip()
        if a9 or a5:
            parts.append(
                "【このチャンネルの生きた採点ベンチマーク（実測比較基準）】\n"
                + (f"- 9.0点水準（良作アンカー）: {a9}\n" if a9 else "")
                + (f"- 5.0点水準（失速・地雷アンカー）: {a5}\n" if a5 else "")
            )
    pitfalls = (mem.get("channel_pitfall_memory") or {}).get(ch) or []
    if pitfalls:
        bullets = "\n".join(f"- {item}" for item in pitfalls)
        parts.append(f"【このチャンネル専用の地雷記憶（過去の失敗から学習済み — 必ず検品）】\n{bullets}\n")
    return "\n" + "\n".join(parts) if parts else ""


def build_blind_persona_prompt(
    candidate_id: str,
    packet_dir: Path,
    persona_id: str,
    genre_jp: str,
    viral_anchor_jp: str,
    script_text: str,
    caption_text: str,
    multimodal: bool = True,
    format_kind: str = "short_9x16",
    calibration_notes: str = "",
    duration_s: float = 0.0,
) -> str:
    p = PERSONAS[persona_id]
    video_path = _resolve_audit_video_path(packet_dir)
    cover_9x16 = (packet_dir / "cover_9x16.png").resolve()
    cover_path = cover_9x16 if (format_kind == "long_16x9" and cover_9x16.is_file()) else (packet_dir / "cover.jpg").resolve()

    media_steps = ""
    if multimodal and video_path.is_file():
        cov_step = f"1. `read_file` でサムネ画像 `{cover_path}`（ImageOptions: MediaResolution='medium'）を確認せよ。\n" if cover_path.is_file() else ""
        stills_sheet = (packet_dir / "stills_sheet.jpg").resolve()
        if not stills_sheet.is_file():
            stills_sheet = (packet_dir / "stills" / "sheet.jpg").resolve()
        sheet_step = (
            f"   ※ 高精細スチル一覧 `{stills_sheet}`（ImageOptions: MediaResolution='high'）も同時に開き、"
            "小文字・字幕の漢字表記・クレジット余白・画像品質をプロキシ解像度の誤認なく正確に確認せよ。\n"
            if stills_sheet.is_file()
            else ""
        )
        if format_kind == "long_16x9":
            if duration_s > 0 and duration_s <= 210.0:
                mid_end_ms = max(30000, int(round(duration_s * 1000)))
                mid_fps = min(0.5, max(0.25, round(90.0 / max(1.0, (mid_end_ms - 25000) / 1000.0), 3)))
                media_steps = (
                    "【必須の視聴手順 — テキストだけで採点してはいけません（全編高精細カバー v8.0・空白0秒）】\n"
                    + cov_step
                    + sheet_step
                    + f"2. `read_file` で冒頭フック `{video_path}`（0〜25000ms）を映像＋音声つきで視聴せよ：\n"
                    "   `VideoOptions={'ContentLayers': ['frames', 'audio'], 'StartTime': 0, 'EndTime': 25000, 'FPS': 1, 'MediaResolution': 'medium'}`\n"
                    + f"3. `read_file` で本編後半 `{video_path}`（25000〜{mid_end_ms}ms, FPS={mid_fps}, ContentLayers=['frames', 'audio'], MediaResolution='medium'）を最後まで隙間なく確認せよ。\n"
                    + "※ 重要: 上記の `read_file` は1ターン目で並列実行し、シェルコマンドやPython解析は一切実行せず、確認完了後ただちに `finish` ツールでJSONを返せ。\n"
                )
            else:
                end_ms = max(220000, int(math.ceil(duration_s)) * 1000) if duration_s > 0 else 540000
                late_fps = min(0.5, max(0.3, round(100.0 / max(1.0, (end_ms - 210000) / 1000.0), 3)))
                tail_start_ms = max(210000, end_ms - 20000)
                media_steps = (
                    "【必須の視聴手順 — テキストだけで採点してはいけません（全編高精細カバー v8.0・空白0秒）】\n"
                    + cov_step
                    + sheet_step
                    + f"2. `read_file` で冒頭フック `{video_path}`（0〜25000ms）を映像＋音声つきで視聴せよ：\n"
                    "   `VideoOptions={'ContentLayers': ['frames', 'audio'], 'StartTime': 0, 'EndTime': 25000, 'FPS': 1, 'MediaResolution': 'medium'}`\n"
                    + f"3. `read_file` で前半〜中盤 `{video_path}`（25000〜210000ms, FPS=0.5, ContentLayers=['frames', 'audio'], MediaResolution='medium'）を確認せよ（0:25〜3:30を隙間なく網羅）。\n"
                    + f"4. `read_file` で後半 `{video_path}`（210000〜{end_ms}ms, FPS={late_fps}, ContentLayers=['frames', 'audio'], MediaResolution='medium'）を確認せよ。\n"
                    + f"5. `read_file` で結末20秒 `{video_path}`（{tail_start_ms}〜{end_ms}ms, FPS=1, ContentLayers=['frames', 'audio'], MediaResolution='medium'）を必ず確認し、最終文の完走と余韻まで正確に判定せよ（FPS<1による末尾切捨て誤認を防止）。\n"
                    + "※ 重要: 上記の `read_file` は1ターン目で並列実行し、シェルコマンドやPython解析は一切実行せず、確認完了後ただちに `finish` ツールでJSONを返せ。\n"
                )
        else:
            short_end_ms = max(15000, int(math.ceil(duration_s)) * 1000) if duration_s > 0 else 78000
            body_fps = 1 if (short_end_ms - 10000) <= 120000 else min(0.5, max(0.25, round(540.0 / max(1.0, (short_end_ms - 10000) / 1000.0), 3)))
            media_steps = (
                "【必須の視聴手順 — テキストだけで採点してはいけません】\n"
                + cov_step
                + sheet_step
                + f"2. `read_file` で実際の動画 `{video_path}` の**最初の10秒（0〜10000ms）を映像＋音声つき**で必ず見聞きせよ：\n"
                "   `VideoOptions={'ContentLayers': ['frames', 'audio'], 'StartTime': 0, 'EndTime': 10000, 'FPS': 2, 'MediaResolution': 'medium'}`\n"
                + f"3. 続いて `{video_path}` の**本編（10000ms〜{short_end_ms}ms）**も映像＋音声つきで確認せよ：\n"
                + f"   `VideoOptions={{'ContentLayers': ['frames', 'audio'], 'StartTime': 10000, 'EndTime': {short_end_ms}, 'FPS': {body_fps}, 'MediaResolution': 'medium'}}`\n"
                + "※ 重要: 上記の `read_file` は1ターン目で並列実行し、シェルコマンドやPython解析は一切実行せず、確認完了後ただちに `finish` ツールでJSONを返せ。\n"
            )

    cal_block = f"\n【過去の校正メモ】\n{calibration_notes}\n" if calibration_notes else ""
    ch_mem_block = _format_channel_memory_brief(p.get("channel", ""), current_text=script_text)
    arch_ja = {
        "core_fan": "このジャンルの熱心なコア視聴者",
        "casual_scroller": "爆速スワイプする一般カジュアル視聴者",
        "critical_factchecker": "誤読・誤字・考証ミス・AI臭を容赦なく見抜く辛口ツッコミ視聴者",
    }.get(p.get("archetype", ""), "一般TikTok視聴者")

    return f"""あなたは日本の{arch_ja}「{p['name_ja']}（{p['age']}歳・{p['gender']}・{p['location']}・{p['job']}）」です。
制作者でもAI審査員でもありません。自分のスマホでTikTokのおすすめ（For You）を何気なくスワイプしている本物の日本人視聴者として振る舞ってください。

【あなたのプロフィールと視聴環境】
- 視聴習慣: {p['viewing_habit']}
- 即スワイプする地雷: {' ／ '.join(p['swipe_triggers'])}
- 手が止まり保存・いいね・コメントしたくなるツボ: {' ／ '.join(p['engagement_triggers'])}
- コメントの口調: {p['comment_style']}

【厳守すべき5つの反イエスマン原則（甘口採点禁止）】
1. **デフォルトは「スワイプ（離脱）」**: 最初の1〜3秒で強い理由がなければ遠慮なく2秒で飛ばせ。
2. **採点アンカーは「実在の日本のバズ動画＝9.0点」**:
   {viral_anchor_jp}
   - 1〜3.9点: 即離脱する致命的欠陥（誤読、誤字、静止フリーズ、文字被り、読めない白字、ノイズ、暗すぎ、AI臭）。
   - 4.0〜5.9点: 凡庸な量産動画。200再生の壁で止まる水準。
   - 6.0〜7.4点: 悪くはないが中盤で飽きる・保存やコメントの決め手に欠ける。
   - 7.5〜8.4点: 普通に面白く最後まで見る。バズ候補。
   - 8.5〜9.5点: 思わずいいね・保存・コメント・LINE共有したくなる完成度。
3. **本当の致命的欠陥だけを `fatal_flaws` に挙げよ（完ぺきな8.8点以上の動画で欠陥を捏造するな：`fatal_flaws=[]` も可）。代わりに改善の余地・磨き込み提案は必ず1つ以上 `polish_suggestions` に具体記載せよ**。
4. **日本語の違和感（翻訳調・ChatGPT臭・漢字読みミス・誤植）**を0〜10で厳格に採点せよ（0=完全ネイティブ、10=不自然なAI）。
5. **もし本当にコメント欄を開くなら書くであろうリアルな日本語コメント**を1文で書け（書く気が起きなければ `""`）。
{cal_block}{ch_mem_block}
{media_steps}
【審査対象データ（完全ブラインド）】
- 候補ID: `{candidate_id}`
- ジャンル: {genre_jp}
- 投稿キャプション:
```
{caption_text.strip()}
```
- ナレーション全文:
```
{script_text.strip()}
```

確認完了後、指定JSONスキーマで `finish` ツールを呼び出してください。
`candidate_id` には `"{candidate_id}"`、`persona_id` には `"{persona_id}"` を入れてください。
"""


def build_blind_director_prompt(
    candidate_id: str,
    packet_dir: Path,
    genre_jp: str,
    viral_anchor_jp: str,
    script_text: str,
    caption_text: str,
    format_kind: str = "short_9x16",
    channel_id: str = "K01",
    objective: dict[str, Any] | None = None,
    multimodal: bool = True,
) -> str:
    """Build a 100% blind multimodal technical+editorial audit prompt for the channel's DEDICATED specialist Director."""
    d = CHANNEL_DIRECTORS.get(channel_id, DIRECTOR_KURODA)
    video_path = _resolve_audit_video_path(packet_dir)
    cover_9x16 = (packet_dir / "cover_9x16.png").resolve()
    cover_path = cover_9x16 if (format_kind == "long_16x9" and cover_9x16.is_file()) else (packet_dir / "cover.jpg").resolve()
    checks = "\n".join(f"- {c}" for c in d["audit_checklist"])

    dur_s = float((objective or {}).get("duration_s") or 0.0)
    watch_section = ""
    if multimodal and video_path.is_file():
        cov_step = f"1. `read_file` で `{cover_path}`（ImageOptions: MediaResolution='medium'）を確認し、スマホ35%縮小での見出し可読性を判定せよ。\n" if cover_path.is_file() else ""
        stills_sheet = (packet_dir / "stills_sheet.jpg").resolve()
        if not stills_sheet.is_file():
            stills_sheet = (packet_dir / "stills" / "sheet.jpg").resolve()
        sheet_step = (
            f"   ※ 高精細スチル一覧 `{stills_sheet}`（ImageOptions: MediaResolution='high'）も必ず並列で開き、"
            "章カード・地図ヘッダー漢字・字幕の切れ/被り・画像品質を高解像度で裏付け確認せよ（プロキシ誤認を根絶）。\n"
            if stills_sheet.is_file()
            else ""
        )
        if format_kind == "long_16x9":
            if dur_s > 0 and dur_s <= 210.0:
                mid_end_ms = max(30000, int(round(dur_s * 1000)))
                mid_fps = min(0.5, max(0.25, round(90.0 / max(1.0, (mid_end_ms - 25000) / 1000.0), 3)))
                watch_spec = (
                    cov_step
                    + sheet_step
                    + f"2. `read_file` で `{video_path}` の冒頭0〜25000ms（FPS=1, ContentLayers=['frames','audio'], MediaResolution='medium'）を視聴。\n"
                    + f"3. `read_file` で `{video_path}` の本編25000〜{mid_end_ms}ms（FPS={mid_fps}, ContentLayers=['frames','audio'], MediaResolution='medium'）を最後まで検品せよ。\n"
                    + "※ 重要: 上記の `read_file` は1ターン目で並列実行し、追加のシェルコマンドやPython解析は実行せず、確認完了後直ちに `finish` ツールを呼び出せ。"
                )
            else:
                end_ms = max(220000, int(math.ceil(dur_s)) * 1000) if dur_s > 0 else 540000
                late_fps = min(0.5, max(0.3, round(100.0 / max(1.0, (end_ms - 210000) / 1000.0), 3)))
                tail_start_ms = max(210000, end_ms - 20000)
                watch_spec = (
                    cov_step
                    + sheet_step
                    + f"2. `read_file` で `{video_path}` の冒頭0〜25000ms（FPS=1, ContentLayers=['frames','audio'], MediaResolution='medium'）を視聴。\n"
                    + f"3. `read_file` で `{video_path}` の前半〜中盤25000〜210000ms（FPS=0.5, ContentLayers=['frames','audio'], MediaResolution='medium'）を視聴（0:25〜3:30を隙間なく検品）。\n"
                    + f"4. `read_file` で `{video_path}` の後半210000〜{end_ms}ms（FPS={late_fps}, ContentLayers=['frames','audio'], MediaResolution='medium'）を視聴。\n"
                    + f"5. `read_file` で `{video_path}` の結末20秒{tail_start_ms}〜{end_ms}ms（FPS=1, ContentLayers=['frames','audio'], MediaResolution='medium'）を視聴し、最終文の完走と余韻まで正確に検品せよ（FPS<1による末尾切捨て誤認を防止）。\n"
                    + "※ 重要: 上記の `read_file` は1ターン目で並列実行し、追加のシェルコマンドやPython解析は実行せず、確認完了後直ちに `finish` ツールを呼び出せ。"
                )
        else:
            short_end_ms = max(15000, int(math.ceil(dur_s)) * 1000) if dur_s > 0 else 80000
            body_fps = 1 if (short_end_ms - 10000) <= 120000 else min(0.5, max(0.25, round(540.0 / max(1.0, (short_end_ms - 10000) / 1000.0), 3)))
            watch_spec = (
                cov_step
                + sheet_step
                + f"2. `read_file` で `{video_path}` の**0〜10000ms**を `VideoOptions={{'ContentLayers': ['frames', 'audio'], 'StartTime': 0, 'EndTime': 10000, 'FPS': 2, 'MediaResolution': 'medium'}}` で視聴せよ。\n"
                + f"3. `read_file` で `{video_path}` の**10000〜{short_end_ms}ms**を `VideoOptions={{'ContentLayers': ['frames', 'audio'], 'StartTime': 10000, 'EndTime': {short_end_ms}, 'FPS': {body_fps}, 'MediaResolution': 'medium'}}` で視聴せよ。\n"
                + "※ 重要: 上記の `read_file` は1ターン目で並列実行し、追加のシェルコマンドやPython解析は実行せず、確認完了後直ちに `finish` ツールを呼び出せ。"
            )
        watch_section = f"\n【必須のマルチモーダル実視聴手順】\n{watch_spec}\n"
    else:
        watch_section = "\n【審査モード】スクリプト・キャプション事前審査（動画ファイル未指定のため外部ファイル読込不要、テキストのみで直ちに査定し `finish` を呼べ）。\n"

    long_hold_rule = (
        "\n- 長尺16:9（Long）評価では、`predicted_3s_hold_pct`（0〜3秒維持率%）と **`predicted_15s_hold_pct`（0〜15秒維持率%）** の両方を厳密に区別して出力せよ。"
        if format_kind == "long_16x9"
        else ""
    )

    # Pass pre-computed objective FFmpeg/PCM telemetry directly so Director NEVER wastes turns running shell scripts!
    obj_block = ""
    if objective and objective.get("video_exists"):
        eb = objective.get("ebur128", {})
        pcm = objective.get("pcm_audio", {})
        mot = objective.get("motion", {})
        cov = objective.get("cover_mobile35", {})
        obj_block = (
            "\n【事前計測テレメトリ（FFmpeg実測値 — シェル再計測不要）】\n"
            f"- 総尺: {objective.get('duration_s')}秒 | 統合ラウドネス: {eb.get('integrated_lufs')} LUFS | "
            f"True Peak: {eb.get('true_peak_dbtp')} dBTP | LRA: {eb.get('lra_lu')} LU\n"
            f"- PCM音声SNR05 (p85-p05): {pcm.get('speech_to_bed_snr_db')} dB (発話 {pcm.get('speech_rms_db')} dB / 床 {pcm.get('bed_floor_rms_db')} dB / 低域ドローン比 {pcm.get('bed_low_drone_ratio')})\n"
            f"- 冒頭フレーム運動 Δ0.6s={mot.get('delta_0_06s')} Δ1.4s={mot.get('delta_0_14s')} | Frame0平均輝度={mot.get('frame0_mean_luma')} | 中盤平均輝度={mot.get('mid_mean_luma')}\n"
            f"- カバー35%縮小: 白余白比={cov.get('white_void_ratio')} | 暗画素比={cov.get('dark_pixel_ratio')} | 自動警告={objective.get('auto_flags')}\n"
        )

    return f"""あなたは「{d['name_ja']}（{d['age']}歳・{d['role_ja']}）」です。
このジャンル専門の冷徹な編集長・品質管理ディレクターとして、TikTok／YouTube日本市場で本気でバズる水準かを実映像＋実音声＋字幕＋キャプションから査定してください。

【このジャンル専任ディレクターの5大厳格チェック項目】
{checks}

【ジャンル別9.0点アンカー】
{viral_anchor_jp}
{_format_channel_memory_brief(channel_id, current_text=script_text)}
【2バスケット修正原則（Anti-Patch-Overload／Wikipedia朗読防止拒否権）】
- 修正提案（top_3_fixes）は必ず **①読み上げ本文の必須修正（自然な会話リズムを壊さない範囲・3〜4ビート維持）** と **②キャプション・テロップへ逃がす詳細注記（細かい法務例外・寸法レンジ等）** を混同せず区別せよ。
{obj_block}{watch_section}
【採点と数値予測の厳格ルール】
- 少しでも致命的欠陥（TikTokノイズ警告リスクHIGH、TTS誤読、漢字誤植、冒頭文字三重衝突、字幕欠落、1秒以上の静止フリーズ、無関係な地図ハイライト、キャプションコピペ/credits.txt漏れ）があれば `verdict` は必ず `"KILL"` または `"REVISE"` とせよ。{long_hold_rule}

【審査対象データ（完全ブラインド）】
- 候補ID: `{candidate_id}`
- ジャンル: {genre_jp}
- 投稿キャプション:
```
{caption_text.strip()}
```
- ナレーション全文:
```
{script_text.strip()}
```

査定を終えたら、指定JSONスキーマで `finish` ツールを呼び出してください。
`candidate_id` は `"{candidate_id}"`、`persona_id` は `"{d['id']}"` としてください。
"""


# ---------------------------------------------------------------------------
# 7. Verdict Aggregation, Retention Curve Simulation & Backtest Calibration
# ---------------------------------------------------------------------------

def _rank_desc(values: dict[str, float]) -> dict[str, float]:
    sorted_items = sorted(values.items(), key=lambda kv: kv[1], reverse=True)
    ranks: dict[str, float] = {}
    i = 0
    while i < len(sorted_items):
        j = i
        while j + 1 < len(sorted_items) and abs(sorted_items[j + 1][1] - sorted_items[i][1]) < 1e-9:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[sorted_items[k][0]] = avg_rank
        i = j + 1
    return ranks


def compute_spearman_rho(pred_scores: dict[str, float], true_scores: dict[str, float]) -> float:
    keys = [k for k in pred_scores if k in true_scores]
    n = len(keys)
    if n < 2:
        return 0.0
    pr = _rank_desc({k: pred_scores[k] for k in keys})
    tr = _rank_desc({k: true_scores[k] for k in keys})
    px = [pr[k] for k in keys]
    tx = [tr[k] for k in keys]
    pm = sum(px) / n
    tm = sum(tx) / n
    num = sum((a - pm) * (b - tm) for a, b in zip(px, tx))
    den = math.sqrt(sum((a - pm) ** 2 for a in px) * sum((b - tm) ** 2 for b in tx))
    if den < 1e-12:
        return 0.0
    return round(num / den, 4)


def aggregate_candidate_verdicts(
    candidate_id: str,
    persona_verdicts: list[dict[str, Any]],
    director_verdict: dict[str, Any] | None = None,
    objective: dict[str, Any] | None = None,
    format_kind: str = "short_9x16",
    memory: dict[str, Any] | None = None,
    expected_personas: int = 4,
    calibration_notes_applied: bool = False,
) -> dict[str, Any]:
    mem = memory or load_calibration_memory()
    cal = mem.get("persona_calibration", {})
    thresh = mem.get("pass_thresholds", {}).get(format_kind, {})

    valid_personas = [v for v in (persona_verdicts or []) if isinstance(v, dict)]
    p_scores: list[float] = []
    weighted_sum = 0.0
    weight_total = 0.0
    swipe_secs: list[float] = []
    past_3s = 0
    like_cnt = 0
    save_cnt = 0
    share_cnt = 0
    cmt_cnt = 0
    ai_smells: list[float] = []
    jp_comments: list[str] = []
    all_flaws: list[str] = []

    for v in valid_personas:
        pid = v.get("persona_id", "")
        p_cal_entry = _lookup_persona_cal(cal, pid)
        w = float(p_cal_entry.get("weight", 1.0))
        bias = float(p_cal_entry.get("score_bias_offset", 0.0))
        # Avoid double-penalizing personas that already received the calibration prompt note (offset <= -0.4)
        eff_bias = 0.0 if (calibration_notes_applied and bias <= -0.4) else bias
        adj_score = max(1.0, min(10.0, float(v.get("overall_score", 5.0)) + eff_bias))
        p_scores.append(adj_score)
        weighted_sum += adj_score * w
        weight_total += w
        swipe_secs.append(float(v.get("swipe_second", 3.0)))
        if v.get("would_watch_past_3s"):
            past_3s += 1
        if v.get("would_like"):
            like_cnt += 1
        if v.get("would_save"):
            save_cnt += 1
        if v.get("would_share"):
            share_cnt += 1
        if v.get("would_comment"):
            cmt_cnt += 1
        ai_smells.append(float(v.get("ai_smell_score", 5.0)))
        cmt = str(v.get("predicted_jp_comment", "") or "").strip()
        if cmt:
            jp_comments.append(f"[{pid}] {cmt}")
        for f_key in ("fatal_flaws", "audio_flaws", "visual_flaws", "script_caption_flaws"):
            for item in v.get(f_key) or []:
                s = str(item).strip()
                if s:
                    all_flaws.append(s)

    n_p = max(len(valid_personas), 1)
    median_p_score = round(statistics.median(p_scores), 2) if p_scores else 0.0
    has_director = isinstance(director_verdict, dict)
    d_pid = (director_verdict or {}).get("persona_id", "director_k01_kuroda") if has_director else ""
    d_cal = _lookup_persona_cal(cal, d_pid) if has_director else {}
    d_w = float(d_cal.get("weight", 1.35))
    d_bias = float(d_cal.get("score_bias_offset", 0.0))
    if has_director:
        raw_d_score = float(director_verdict.get("overall_score", 0.0))
        director_score = round(max(1.0, min(10.0, raw_d_score + d_bias)), 2) if raw_d_score > 0 else 0.0
        weighted_sum += director_score * d_w
        weight_total += d_w
    else:
        director_score = 0.0
    composite_score = round(weighted_sum / max(weight_total, 1e-6), 2) if weight_total > 0 else 0.0

    p_3s_rate = past_3s / n_p
    p_15s_rate = sum(1 for s in swipe_secs if s >= 15.0) / n_p
    p_3s_pct = p_3s_rate * 100.0
    p_15s_pct = p_15s_rate * 100.0
    p_avg_watch = statistics.mean(swipe_secs) if swipe_secs else 0.0
    if has_director:
        pred_3s_pct = round(0.50 * p_3s_pct + 0.50 * float(director_verdict.get("predicted_3s_hold_pct", p_3s_pct)), 1)
        if director_verdict.get("predicted_15s_hold_pct") is not None:
            pred_15s_pct = round(0.50 * p_15s_pct + 0.50 * float(director_verdict["predicted_15s_hold_pct"]), 1)
        else:
            # Never mix Director's 3s hold estimate into Long 16:9 15s hold gate
            pred_15s_pct = round(p_15s_pct, 1)
        pred_avg_watch = round(0.45 * p_avg_watch + 0.55 * float(director_verdict.get("predicted_avg_watch_s", p_avg_watch)), 2)
        pred_full_pct = round(float(director_verdict.get("predicted_full_watch_pct", 0.0)), 1)
    else:
        pred_3s_pct = round(p_3s_pct, 1)
        pred_15s_pct = round(p_15s_pct, 1)
        pred_avg_watch = round(p_avg_watch, 2)
        pred_full_pct = (
            round(100.0 * statistics.mean([float(v.get("predicted_finish_prob", 0.0)) for v in valid_personas]), 1)
            if valid_personas
            else 0.0
        )

    survival_curve = {
        "0s": 100.0,
        "2s": round(100.0 * sum(1 for s in swipe_secs if s >= 2.0) / n_p, 1),
        "3s": round(100.0 * sum(1 for s in swipe_secs if s >= 3.0) / n_p, 1),
        "10s": round(100.0 * sum(1 for s in swipe_secs if s >= 10.0) / n_p, 1),
        "15s": round(100.0 * p_15s_rate, 1),
        "30s": round(100.0 * sum(1 for s in swipe_secs if s >= 30.0) / n_p, 1),
    }
    if format_kind == "long_16x9":
        survival_curve["60s"] = round(100.0 * sum(1 for s in swipe_secs if s >= 60.0) / n_p, 1)
        survival_curve["180s"] = round(100.0 * sum(1 for s in swipe_secs if s >= 180.0) / n_p, 1)

    critical_flags: list[str] = []
    if has_director:
        critical_flags.extend([str(x) for x in (director_verdict.get("critical_flags") or []) if str(x).strip()])
        if director_verdict.get("audio_noise_flag_risk") == "HIGH":
            critical_flags.append("DIRECTOR_HIGH_AUDIO_NOISE_RISK")
    else:
        critical_flags.append("DIRECTOR_AUDIT_MISSING")
    if objective:
        critical_flags.extend([f"OBJ:{x}" for x in (objective.get("auto_flags") or [])])

    rank_score = composite_score
    if has_director and director_verdict.get("audio_noise_flag_risk") == "HIGH":
        rank_score = round(rank_score - 0.8, 2)

    engage_rate = round(sum(1 for v in valid_personas if v.get("would_save") or v.get("would_comment")) / n_p, 2)
    avg_ai_smell = round(statistics.mean(ai_smells), 2) if ai_smells else 0.0

    is_long = format_kind == "long_16x9"
    min_med = float(thresh.get("median_overall_score_min", 8.0 if is_long else 7.8))
    min_dir = float(thresh.get("director_score_min", 7.8 if is_long else 7.5))
    min_hold_key = "watch_past_15s_rate_min" if is_long else "watch_past_3s_rate_min"
    min_hold = float(thresh.get(min_hold_key, 0.75)) * 100.0
    eff_hold_pct = pred_15s_pct if is_long else pred_3s_pct
    min_watch = float(thresh.get("predicted_avg_watch_s_min", 120.0 if is_long else 18.0))
    min_engage = float(thresh.get("organic_comment_or_save_rate_min", 0.45 if is_long else 0.40))
    max_ai = float(thresh.get("max_ai_smell_score", 3.0 if is_long else 3.5))
    failed_thresholds: list[str] = []
    if len(valid_personas) < expected_personas:
        failed_thresholds.append(f"INCOMPLETE_PERSONA_PANEL ({len(valid_personas)}/{expected_personas})")
    if median_p_score < min_med:
        failed_thresholds.append(f"median_score {median_p_score} < {min_med}")
    if director_score < min_dir:
        failed_thresholds.append(f"director_score {director_score:.2f} < {min_dir}")
    if eff_hold_pct < min_hold:
        failed_thresholds.append(f"hold_{'15s' if is_long else '3s'}_rate {eff_hold_pct}% < {min_hold:.0f}%")
    if pred_avg_watch < min_watch:
        failed_thresholds.append(f"avg_watch {pred_avg_watch}s < {min_watch:.0f}s")
    if engage_rate < min_engage:
        failed_thresholds.append(f"save_or_comment {engage_rate:.2f} < {min_engage:.2f}")
    if avg_ai_smell > max_ai:
        failed_thresholds.append(f"ai_smell {avg_ai_smell} > {max_ai}")
    if critical_flags:
        failed_thresholds.append(f"critical_flags={len(critical_flags)}")

    dir_verdict_raw = str((director_verdict or {}).get("verdict") or "").upper() if has_director else ""
    if dir_verdict_raw == "KILL" or composite_score < 5.5 or not valid_personas:
        gate_verdict = "KILL"
    elif dir_verdict_raw == "REVISE" or failed_thresholds:
        gate_verdict = "REVISE"
    else:
        gate_verdict = "PASS"

    return {
        "candidate_id": candidate_id,
        "format_kind": format_kind,
        "composite_score": composite_score,
        "rank_score": rank_score,
        "median_persona_score": median_p_score,
        "director_score": round(director_score, 2),
        "predicted_3s_hold_pct": pred_3s_pct,
        "predicted_15s_hold_pct": pred_15s_pct,
        "predicted_avg_watch_s": pred_avg_watch,
        "predicted_full_watch_pct": pred_full_pct,
        "simulated_survival_curve": survival_curve,
        "like_rate": round(like_cnt / n_p, 2),
        "save_rate": round(save_cnt / n_p, 2),
        "share_rate": round(share_cnt / n_p, 2),
        "comment_rate": round(cmt_cnt / n_p, 2),
        "save_or_comment_rate": engage_rate,
        "avg_ai_smell": avg_ai_smell,
        "audio_noise_flag_risk": (director_verdict or {}).get("audio_noise_flag_risk", "UNKNOWN") if has_director else "UNKNOWN",
        "critical_flags": critical_flags,
        "failed_thresholds": failed_thresholds,
        "predicted_jp_comments": jp_comments,
        "top_3_fixes": (director_verdict or {}).get("top_3_fixes", []) if has_director else [],
        "sample_flaws": all_flaws[:8],
        "gate_verdict": gate_verdict,
        "n_personas": len(valid_personas),
    }


KNOWN_BACKTEST_FLAW_CHECKS: dict[str, list[tuple[str, list[str]]]] = {
    "K10": [("noise_or_bgm_flag", ["ノイズ", "うなり", "bgm", "雑音", "低音", "聞き取り", "high", "こも", "耳"])],
    "K13": [
        ("scene1_text_overlap", ["重な", "被り", "被っ", "三重", "3つ", "ゴチャ", "ごちゃ", "干渉", "読め", "テキスト"]),
        ("dark_gloomy_visual", ["暗", "陰気", "陰鬱", "沈", "見えにく", "濁"]),
    ],
    "K05": [("tiny_or_white_void_cover", ["白", "小さ", "余白", "同化", "読め", "視認", "薄", "コントラスト"])],
    "K12": [
        ("slow_static_or_bloated", ["長", "静止", "止ま", "ダラ", "遅", "本", "テンポ", "79", "冗長"]),
        ("washed_or_small_subtitles", ["字幕", "薄", "小さ", "読みにく", "白", "視認", "コントラスト"]),
    ],
    "K14": [("frame0_freeze_or_bare_diagram", ["静止", "動かな", "フリーズ", "止ま", "断面", "図解", "ラベル", "数値", "三角", "1秒"])],
    "K11": [("wrong_caption_ken_leak", ["あなたの県", "都道府県", "コピペ", "キャプション", "世界"])],
}


def evaluate_backtest(
    aggregated: dict[str, dict[str, Any]],
    raw_verdicts: dict[str, Any],
    ground_truth: dict[str, Any],
) -> dict[str, Any]:
    items = ground_truth.get("items", [])
    rows: list[dict[str, Any]] = []
    pred_score_map: dict[str, float] = {}
    pred_watch_map: dict[str, float] = {}
    pred_norm_watch_map: dict[str, float] = {}
    true_watch_map: dict[str, float] = {}
    true_norm_ret_map: dict[str, float] = {}
    true_views_map: dict[str, float] = {}
    fmt_by_cid: dict[str, str] = {}

    flaw_hits = 0
    flaw_total = 0
    flaw_details: list[dict[str, Any]] = []

    batch_id_in = str(ground_truth.get("batch_id") or "")
    use_batch0_flaws = (not batch_id_in) or batch_id_in.startswith("batch_0")

    for it in items:
        cid = str(it["cid"])
        ch = str(it.get("channel") or cid).upper()
        actual = it.get("actual") or {}
        agg = aggregated.get(cid) or {}
        raw = raw_verdicts.get(cid) or {}
        fmt = str(agg.get("format_kind") or CHANNEL_ROUTING.get(ch, {}).get("format") or "short_9x16")
        fmt_by_cid[cid] = fmt

        aw = float(actual.get("avg_watch_s") or 0.0)
        fw = float(actual.get("full_watch_pct") or 0.0)
        h3 = float(actual.get("hold_3s_pct") or 0.0)
        views = float(actual.get("views") or 0.0)
        q_flags = list(actual.get("quality_flags") or [])
        pw = float(agg.get("predicted_avg_watch_s", 0.0))

        pred_score_map[cid] = float(agg.get("composite_score", 0.0))
        pred_watch_map[cid] = pw
        pred_norm_watch_map[cid] = (pw / 180.0) if fmt == "long_16x9" else (pw / 30.0)
        true_watch_map[cid] = aw
        # Format-normalized retention prevents raw 480s Long avg_watch_s from falsely outranking 60s viral Shorts
        true_norm_ret_map[cid] = (aw / 180.0) if fmt == "long_16x9" else (aw / 30.0)
        true_views_map[cid] = views

        blob = (json.dumps(raw, ensure_ascii=False) + " " + json.dumps(agg, ensure_ascii=False)).lower()
        ch_checks = it.get("known_flaws") or (KNOWN_BACKTEST_FLAW_CHECKS.get(ch, []) if use_batch0_flaws else [])
        ch_hit_names, ch_miss_names = [], []
        for flaw_name, keywords in ch_checks:
            flaw_total += 1
            if any(kw.lower() in blob for kw in keywords):
                flaw_hits += 1
                ch_hit_names.append(flaw_name)
            else:
                ch_miss_names.append(flaw_name)
        if ch_checks:
            flaw_details.append({"channel": ch, "hits": ch_hit_names, "misses": ch_miss_names})

        rows.append({
            "candidate_id": cid, "channel": ch, "format_kind": fmt,
            "issue": it.get("issue"), "slug": it.get("slug", ""),
            "blind_composite_score": agg.get("composite_score", 0.0),
            "blind_director_score": agg.get("director_score", 0.0),
            "blind_pred_3s_pct": agg.get("predicted_3s_hold_pct", 0.0),
            "blind_pred_15s_pct": agg.get("predicted_15s_hold_pct", 0.0),
            "blind_pred_watch_s": agg.get("predicted_avg_watch_s", 0.0),
            "blind_noise_risk": agg.get("audio_noise_flag_risk", "UNKNOWN"),
            "blind_like_rate": agg.get("like_rate", 0.0),
            "blind_verdict": agg.get("gate_verdict", "REVISE"),
            "actual_views": int(views) if views == int(views) else views,
            "actual_avg_watch_s": aw,
            "actual_full_watch_pct": fw,
            "actual_hold_3s_pct": h3,
            "actual_likes": int(actual.get("likes") or 0),
            "actual_comments": int(actual.get("comments") or 0),
            "actual_shares": int(actual.get("shares") or 0),
            "actual_saves": int(actual.get("saves") or 0),
            "actual_follows": int(actual.get("follows") or 0),
            "actual_quality_flags": q_flags,
            "actual_rank_retention": actual.get("rank_retention"),
        })

    has_mixed_formats = len(set(fmt_by_cid.values())) > 1
    ret_target_map = true_norm_ret_map if has_mixed_formats else true_watch_map
    pred_watch_target = pred_norm_watch_map if has_mixed_formats else pred_watch_map
    auto_ret_ranks = _rank_desc(ret_target_map)
    score_ranks = _rank_desc(pred_score_map)
    watch_ranks = _rank_desc(pred_watch_target)
    for r in rows:
        cid = r["candidate_id"]
        if r["actual_rank_retention"] is None:
            r["actual_rank_retention"] = auto_ret_ranks.get(cid, 0.0)
        r["blind_rank_score"] = score_ranks.get(cid, 0.0)
        r["blind_rank_watch"] = watch_ranks.get(cid, 0.0)

    watch_mae = round(statistics.mean([abs(r["blind_pred_watch_s"] - r["actual_avg_watch_s"]) for r in rows]), 2) if rows else 0.0
    hold3s_mae = round(statistics.mean([abs(r["blind_pred_3s_pct"] - r["actual_hold_3s_pct"]) for r in rows]), 1) if rows else 0.0
    best_pred_cid = max(pred_score_map.items(), key=lambda kv: kv[1])[0] if pred_score_map else ""
    best_true_cid = max(ret_target_map.items(), key=lambda kv: kv[1])[0] if ret_target_map else ""
    bottom2_pred = {k for k, _ in sorted(pred_score_map.items(), key=lambda kv: kv[1])[:2]}
    bottom3_true = {k for k, _ in sorted(ret_target_map.items(), key=lambda kv: kv[1])[:3]}

    by_format: dict[str, dict[str, Any]] = {}
    for fk in sorted(set(fmt_by_cid.values())):
        cids_f = [c for c, f in fmt_by_cid.items() if f == fk]
        ps_f = {c: pred_score_map[c] for c in cids_f}
        pw_f = {c: pred_watch_map[c] for c in cids_f}
        tw_f = {c: true_watch_map[c] for c in cids_f}
        tv_f = {c: true_views_map[c] for c in cids_f}
        by_format[fk] = {
            "count": len(cids_f),
            "spearman_rho_score_vs_retention": compute_spearman_rho(ps_f, tw_f),
            "spearman_rho_watch_vs_retention": compute_spearman_rho(pw_f, tw_f),
            "spearman_rho_score_vs_views": compute_spearman_rho(ps_f, tv_f),
            "top1_predicted": max(ps_f.items(), key=lambda kv: kv[1])[0] if ps_f else "",
            "top1_actual": max(tw_f.items(), key=lambda kv: kv[1])[0] if tw_f else "",
        }

    persona_errors: dict[str, list[float]] = {}
    kappa_pairs: list[tuple[int, int]] = []
    for it in items:
        cid = str(it["cid"])
        ch = str(it.get("channel") or cid).upper()
        actual = it.get("actual") or {}
        aw = float(actual.get("avg_watch_s") or 0.0)
        fw = float(actual.get("full_watch_pct") or 0.0)
        h3 = float(actual.get("hold_3s_pct") or 0.0)
        v_tot = max(1.0, float(actual.get("views") or 0.0))
        eng_rate = (float(actual.get("saves") or 0) + float(actual.get("comments") or 0)) / v_tot
        has_flag = bool(actual.get("quality_flags"))
        is_long = fmt_by_cid.get(cid) == "long_16x9" or CHANNEL_ROUTING.get(ch, {}).get("format") == "long_16x9"
        # Tokyo Studio v8.0 Multi-KPI Target Score (watch + 3s hold + full-watch + save/comment engagement)
        if is_long:
            base_sc = 2.3 + 0.032 * aw
            kpi_adj = (0.45 * ((fw - 20.0) / 30.0) if fw > 0 else 0.0) + (0.35 * ((h3 - 65.0) / 25.0) if h3 > 0 else 0.0)
        else:
            base_sc = 2.3 + 0.27 * aw
            kpi_adj = (0.40 * ((fw - 20.0) / 30.0) if fw > 0 else 0.0) + (0.30 * ((h3 - 68.0) / 22.0) if h3 > 0 else 0.0)
        eng_adj = min(0.45, eng_rate * 8.0) if float(actual.get("views") or 0) >= 50 else 0.0
        target_score = min(9.4, max(2.5, base_sc + max(-0.5, min(0.6, kpi_adj)) + eng_adj - (1.2 if has_flag else 0.0)))
        rv = raw_verdicts.get(cid) or {}
        p_pass_votes, p_tot = 0, 0
        for pv in rv.get("personas") or []:
            if isinstance(pv, dict):
                pid = pv.get("persona_id", "")
                if pid:
                    persona_errors.setdefault(pid, []).append(float(pv.get("overall_score", 5.0)) - target_score)
                p_tot += 1
                if str(pv.get("verdict") or "").upper() == "PASS":
                    p_pass_votes += 1
        dv = rv.get("director")
        if isinstance(dv, dict) and dv.get("persona_id"):
            persona_errors.setdefault(str(dv["persona_id"]), []).append(float(dv.get("overall_score", 5.0)) - target_score)
            if p_tot > 0:
                kappa_pairs.append((1 if p_pass_votes * 2 >= p_tot else 0, 1 if str(dv.get("verdict") or "").upper() == "PASS" else 0))

    # Inter-rater Cohen's kappa between Personas majority and Specialist Director
    inter_rater_kappa: float | None = None
    if len(kappa_pairs) >= 2:
        n_kp = len(kappa_pairs)
        po = sum(1 for a, b in kappa_pairs if a == b) / n_kp
        pa1 = sum(a for a, _ in kappa_pairs) / n_kp
        pb1 = sum(b for _, b in kappa_pairs) / n_kp
        pe = pa1 * pb1 + (1.0 - pa1) * (1.0 - pb1)
        inter_rater_kappa = round((po - pe) / (1.0 - pe), 3) if abs(1.0 - pe) > 1e-9 else 1.0

    # Symmetric [-1.5, +1.5] Empirical-Bayes calibration (calibrates BOTH overly lenient and overly harsh judges!)
    persona_adjustments: dict[str, dict[str, Any]] = {}
    for pid, errs in persona_errors.items():
        n_e = len(errs)
        mean_err = round(statistics.mean(errs), 2)
        eb_shrink = n_e / (n_e + 1.0)
        offset = round(-0.55 * mean_err * eb_shrink, 2) if abs(mean_err) >= 0.8 else 0.0
        offset = max(-1.5, min(1.5, offset))
        persona_adjustments[pid] = {
            "mean_error_vs_truth": mean_err,
            "recommended_bias_offset": offset,
            "n_samples": n_e,
        }

    rows.sort(key=lambda r: float(r.get("actual_rank_retention") or 999))
    today_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return {
        "batch_id": str(ground_truth.get("batch_id") or f"batch_{today_iso}"),
        "date": str(ground_truth.get("date") or today_iso),
        "label": str(ground_truth.get("label") or ""),
        "spearman_rho_score_vs_retention": compute_spearman_rho(pred_score_map, ret_target_map),
        "spearman_rho_watch_vs_retention": compute_spearman_rho(pred_watch_target, ret_target_map),
        "spearman_rho_score_vs_views": compute_spearman_rho(pred_score_map, true_views_map),
        "inter_rater_kappa": inter_rater_kappa,
        "by_format": by_format,
        "top1_hit": best_pred_cid == best_true_cid,
        "top1_predicted": best_pred_cid,
        "top1_actual": best_true_cid,
        "bottom2_in_actual_bottom3": len(bottom2_pred & bottom3_true),
        "bottom2_predicted": sorted(bottom2_pred),
        "avg_watch_mae_s": watch_mae,
        "hold_3s_mae_pct": hold3s_mae,
        "flaw_recall_hits": flaw_hits,
        "flaw_recall_total": flaw_total,
        "flaw_recall_pct": round(100.0 * flaw_hits / flaw_total, 1) if flaw_total > 0 else None,
        "flaw_details": flaw_details,
        "persona_adjustments": persona_adjustments,
        "rows": rows,
    }


def apply_calibration_to_memory(
    backtest_summary: dict[str, Any],
    memory_path: Path = CALIBRATION_MEMORY_PATH,
    batch_id: str | None = None,
    date_str: str | None = None,
) -> dict[str, Any]:
    mem = load_calibration_memory(memory_path)
    today_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    eff_date = str(date_str or backtest_summary.get("date") or today_iso)
    eff_batch = str(batch_id or backtest_summary.get("batch_id") or f"batch_{eff_date}")
    mem["updated_at"] = eff_date

    pcal = mem.setdefault("persona_calibration", {})
    for pid, adj in backtest_summary.get("persona_adjustments", {}).items():
        default_w = 1.35 if str(pid).startswith("director_") else 1.0
        entry = pcal.setdefault(pid, {"weight": default_w, "score_bias_offset": 0.0, "notes": ""})
        # Idempotent EMA: if re-running the exact same batch_id, blend from pre-batch baseline instead of drifting!
        if entry.get("last_batch_id") == eff_batch:
            base_offset = float(entry.get("prev_score_bias_offset", 0.0))
        else:
            base_offset = float(entry.get("score_bias_offset", 0.0))
            entry["prev_score_bias_offset"] = base_offset
            entry["last_batch_id"] = eff_batch
        new_offset = float(adj["recommended_bias_offset"])
        n_samp = int(adj.get("n_samples", 1))
        # Blend via conservative EMA when updating prior calibration from n=1 so single-video noise never whipsaws bias
        if abs(base_offset) > 1e-6 and n_samp < 2:
            eff_offset = round(0.6 * base_offset + 0.4 * new_offset, 2)
        else:
            eff_offset = round(new_offset, 2)
        entry["score_bias_offset"] = max(-1.5, min(1.5, eff_offset))
        entry["notes"] = f"Calibrated via {eff_batch} (mean_err={adj['mean_error_vs_truth']:+.2f}, n={n_samp})"

    history = mem.setdefault("backtest_history", [])
    entry_hist = {
        "date": eff_date,
        "batch_id": eff_batch,
        "mode": "100% Blind Multimodal",
        "spearman_rho_score_vs_retention": backtest_summary["spearman_rho_score_vs_retention"],
        "spearman_rho_watch_vs_retention": backtest_summary["spearman_rho_watch_vs_retention"],
        "top1_hit": backtest_summary["top1_hit"],
        "flaw_recall_pct": backtest_summary["flaw_recall_pct"],
        "avg_watch_mae_s": backtest_summary["avg_watch_mae_s"],
        "hold_3s_mae_pct": backtest_summary["hold_3s_mae_pct"],
    }
    replaced = False
    for idx, old in enumerate(history):
        if old.get("batch_id") == eff_batch:
            history[idx] = entry_hist
            replaced = True
            break
    if not replaced:
        history.append(entry_hist)

    if backtest_summary.get("rows"):
        batches = mem.setdefault("batches", [])
        b_rec = {
            "batch_id": eff_batch,
            "label": backtest_summary.get("label") or f"{eff_batch} ({eff_date})",
            "engine_version": "Cinema v6.1 + Tokyo Studio v7.0",
            "records": [
                {
                    "issue": r.get("issue"),
                    "channel": r.get("channel"),
                    "slug": r.get("slug", ""),
                    "views": r.get("actual_views"),
                    "avg_watch_s": r.get("actual_avg_watch_s"),
                    "full_watch_pct": r.get("actual_full_watch_pct"),
                    "hold_3s_pct": r.get("actual_hold_3s_pct"),
                    "likes": r.get("actual_likes"),
                    "comments": r.get("actual_comments", 0),
                    "shares": r.get("actual_shares", 0),
                    "saves": r.get("actual_saves", 0),
                    "follows": r.get("actual_follows", 0),
                    "quality_flags": r.get("actual_quality_flags") or [],
                }
                for r in backtest_summary["rows"]
            ],
        }
        b_replaced = False
        for idx, old_b in enumerate(batches):
            if old_b.get("batch_id") == eff_batch:
                batches[idx] = b_rec
                b_replaced = True
                break
        if not b_replaced:
            batches.append(b_rec)

    prune_calibration_memory(mem, archive_path=memory_path.with_name("CALIBRATION-ARCHIVE.json"))
    memory_path.parent.mkdir(parents=True, exist_ok=True)
    memory_path.write_text(json.dumps(mem, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return mem


def prune_calibration_memory(
    mem: dict[str, Any],
    *,
    max_hot_batches: int = 6,
    max_pitfalls_per_channel: int = 5,
    archive_path: Path | None = None,
) -> dict[str, Any]:
    """Tokyo Studio v8.0 Hot/Cold Memory Split: keeps `CALIBRATION-MEMORY.json` lean (<=15 KB, max 5 pitfalls/channel)
    while archiving older batch history into `CALIBRATION-ARCHIVE.json`."""
    pitfalls = mem.get("channel_pitfall_memory")
    if isinstance(pitfalls, dict):
        for ch, items_p in list(pitfalls.items()):
            if isinstance(items_p, list) and len(items_p) > max_pitfalls_per_channel:
                pitfalls[ch] = items_p[-max_pitfalls_per_channel:]
    batches = mem.get("batches")
    archived: list[dict[str, Any]] = []
    if isinstance(batches, list) and len(batches) > max_hot_batches:
        overflow = batches[:-max_hot_batches]
        mem["batches"] = batches[-max_hot_batches:]
        archived = overflow
        if archive_path is not None:
            existing: list[dict[str, Any]] = []
            if archive_path.is_file():
                try:
                    existing = json.loads(archive_path.read_text(encoding="utf-8")).get("archived_batches") or []
                except Exception:
                    existing = []
            seen_ids = {b.get("batch_id") for b in existing if isinstance(b, dict)}
            for b in overflow:
                if isinstance(b, dict) and b.get("batch_id") not in seen_ids:
                    existing.append(b)
            archive_path.parent.mkdir(parents=True, exist_ok=True)
            archive_path.write_text(
                json.dumps({"archived_batches": existing}, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
    return {"archived_count": len(archived)}


def _normalize_channel_code(raw: Any) -> str:
    s = str(raw or "").strip().upper()
    if s in CHANNEL_ROUTING:
        return s
    if s.isdigit():
        cand = f"K{int(s):02d}"
        if cand in CHANNEL_ROUTING:
            return cand
    m = re.search(r"(?:^|[^A-Z0-9])(?:K|KENH)0?(\d{1,2})(?:$|[^A-Z0-9])", s)
    if m:
        cand = f"K{int(m.group(1)):02d}"
        if cand in CHANNEL_ROUTING:
            return cand
    return ""


def _resolve_channel_from_meta(meta: dict[str, Any], cid: str = "", duration_s: float = 0.0) -> str:
    for probe in (meta.get("channel"), meta.get("channel_id"), cid, meta.get("slug")):
        norm = _normalize_channel_code(probe)
        if norm:
            return norm
    style = str(meta.get("style") or "").strip().lower()
    if style == "magazine":
        return "K01"
    if style == "fushi":
        return "K05"
    if style == "misuteri":
        return "K10"
    if style == "kotoba":
        return "K12"
    if style == "otona":
        return "K13"
    if style == "chiri":
        scope = str((meta.get("chiri") or {}).get("scope") or meta.get("scope") or "").strip().lower()
        return "K11" if scope == "world" else "K14"
    if style == "rekishi":
        theme = str((meta.get("rekishi") or {}).get("theme") or meta.get("theme") or "").strip().lower()
        return "K06" if theme == "sekaishi" else "K08"
    genre_jp = str(meta.get("genre_jp") or "")
    if genre_jp in GENRE_TO_CHANNEL_HINT:
        return GENRE_TO_CHANNEL_HINT[genre_jp]
    if "世界地理" in genre_jp:
        return "K11"
    if "日本地理" in genre_jp or "都道府県" in genre_jp:
        return "K14"
    if "ミステリー" in genre_jp or "禁足地" in genre_jp or "都市伝説" in genre_jp:
        return "K10"
    if "税金" in genre_jp or "お金" in genre_jp or "風刺" in genre_jp:
        return "K05"
    if "心の言葉" in genre_jp or "エッセイ" in genre_jp:
        return "K12"
    if "夫婦" in genre_jp or "家族" in genre_jp:
        return "K13"
    if "世界史" in genre_jp:
        return "K06"
    if "日本史" in genre_jp:
        return "K08"
    if duration_s >= 180.0:
        print(f"WARN _resolve_channel_from_meta: unknown long packet {cid!r} ({duration_s:.1f}s); defaulting to K08 (long_16x9)", file=sys.stderr)
        return "K08"
    if cid:
        print(f"WARN _resolve_channel_from_meta: could not infer channel for {cid!r}; defaulting to K01", file=sys.stderr)
    return "K01"


def build_script_tournament_prompts(
    channel_id: str,
    topic_brief: str,
    viral_research_notes: str = "",
    mode: str = "full",
) -> list[dict[str, str]]:
    """Build divergent Japanese scriptwriter briefs (`full`: 3 writers, `lean`: 2 sharply contrasting writers) with Gate 2 v7.5 guardrails."""
    ch = _normalize_channel_code(channel_id)
    if not ch:
        raise ValueError(f"Unknown channel_id for script tournament: {channel_id!r}")
    channel_id = ch
    cfg = CHANNEL_ROUTING[channel_id]
    d = CHANNEL_DIRECTORS[channel_id]
    is_long = cfg["format"] == "long_16x9"
    char_budget = "2,050〜2,320文字（5章構成・約6.5〜7.5分）" if is_long else "455〜500文字（60〜67秒・3〜4の自然な会話ビート）"
    pitfall_block = _format_channel_memory_brief(channel_id, current_text=topic_brief)
    playbook_block = ""
    try:
        from tools import script_lint as _sl
        playbook_block = _sl.format_playbook_for_prompt(channel_id)
    except Exception:
        playbook_block = ""
    angles = [
        ("WRITER_A_PARADOX", "逆説・衝撃数値フック型（0.0秒で常識を覆す数字・矛盾を突きつけ、テンポよく謎解きする構成）"),
        ("WRITER_B_HUMAN_DRAMA", "実話ドラマ・当事者目線フック型（具体的な場面・会話・本音から一気に感情移入させ、余韻で保存させる構成）"),
        ("WRITER_C_COMPARISON_SAVE", "徹底比較・保存版データフック型（比較表・ランキング・対比構図で『後で見返したい』保存欲を最大化する構成）"),
    ]
    eff_m = str(mode or "full").strip().lower()
    if eff_m == "lean":
        angles = angles[:2]
    elif eff_m in ("v8", "quad"):
        angles.append((
            "WRITER_D_CONTRARIAN_MYTHBUST",
            "常識破壊・通説検証フック型（世間の誤解・意外な裏ルールを冒頭で真っ向否定し、一次資料で鮮やかに証明する構成）",
        ))
    jobs: list[dict[str, str]] = []
    for wid, angle_desc in angles:
        prompt = f"""あなたは日本のトップTikTok／YouTube構成作家（担当スタイル: {angle_desc}）です。
対象ジャンル: {cfg['genre_jp']}（フォーマット: {cfg['format']}）
専任監修基準（{d['name_ja']}・{d['role_ja']}）:
{cfg['viral_anchor_jp']}
{pitfall_block}{playbook_block}
【企画テーマ】
{topic_brief}

【検証済み調査メモ（FACT_PACK — ここにある事実・年号・数値以外の捏造厳禁）】
{viral_research_notes or '（特記なし）'}

【Gate 2 v7.5 厳守ルール（ネガティブ・ガードレールのみ固定、表現の切り口は自由に勝負せよ）】
1. **文字数とリズム厳守**: 読み上げ本文は **{char_budget}**。10〜15秒ごとに新しい事実・転換・情景を入れ、同義反復を禁止。
2. **Anti-Patch-Overload（電報調・Wikipedia朗読禁止）**: 読み上げ本文は人間が聴いて心地よい **3〜4ビートの話し言葉** に絞り、細かい法務例外や寸法レンジの詳細注記はすべてキャプションへ逃がせ。
3. **一次発言・年号・字幕品格ロック**: 鍵括弧「…」には検証済みの実発言のみを入れ意訳・創作セリフは絶対に入れない。本文に子どもっぽい平仮名逃げを書かず正しい漢字表記とし、TTS誤読リスク語は `tts_reading_map` へ分離せよ。
4. **自然な保存・議論トリガー**: 最後またはキャプションに、日本人が思わずツッコミ・体験談・保存をしたくなる1点集中の問いかけを設計せよ（ハッシュタグ4〜6個、credits.txt厳禁）。
"""
        jobs.append({"writer_id": wid, "channel_id": channel_id, "angle": angle_desc, "prompt": prompt})
    return jobs


def _select_panel_personas(personas: list[str], panel_mode: str = "full") -> list[str]:
    """Return full 4-persona panel (`full` = 45 agents) or lean 2-persona panel (`lean` = 27 agents: 1 core_fan + 1 critical_factchecker)."""
    mode = str(panel_mode or "full").strip().lower()
    if mode != "lean" or len(personas) <= 2:
        return list(personas)
    core = next((pid for pid in personas if PERSONAS.get(pid, {}).get("archetype") == "core_fan"), personas[0])
    crit = next((pid for pid in personas if PERSONAS.get(pid, {}).get("archetype") == "critical_factchecker" and pid != core), personas[-1])
    return [core, crit]


def prepare_blind_jobs(
    packets_dir: Path,
    multimodal: bool = True,
    use_calibration_notes: bool = False,
    panel_mode: str = "full",
) -> dict[str, Any]:
    """Scan anonymized packet folders and emit dedicated specialist jobs/candidate (`full`: 4P+1D=45, `lean`: 2P+1D=27)."""
    mem = load_calibration_memory()
    pcal = mem.get("persona_calibration", {})
    mode = "lean" if str(panel_mode or "full").strip().lower() == "lean" else "full"
    expected_personas = 2 if mode == "lean" else 4
    objective_map: dict[str, Any] = {}
    format_map: dict[str, str] = {}
    channel_map: dict[str, str] = {}
    jobs: list[dict[str, Any]] = []

    packet_subs = [
        sub for sub in sorted(packets_dir.iterdir())
        if sub.is_dir() and any((sub / fn).is_file() for fn in ("video.mp4", "qc_video.mp4", "script.txt", "meta.json"))
    ]

    def _prep_one_packet(sub: Path):
        cid = sub.name
        meta = json.loads((sub / "meta.json").read_text(encoding="utf-8")) if (sub / "meta.json").is_file() else {}
        cap = (sub / "caption.txt").read_text(encoding="utf-8") if (sub / "caption.txt").is_file() else ""
        scr = (sub / "script.txt").read_text(encoding="utf-8") if (sub / "script.txt").is_file() else ""
        ff_probe = preflight._find_ffmpeg()
        vid_src = (sub / "video.mp4") if (sub / "video.mp4").is_file() else (sub / "qc_video.mp4")
        probe_dur = _probe_duration(vid_src, ff_probe) if (ff_probe and vid_src.is_file()) else 0.0
        ch = _resolve_channel_from_meta(meta, cid=cid, duration_s=probe_dur)
        cfg = CHANNEL_ROUTING[ch]
        director = CHANNEL_DIRECTORS[ch]
        genre_jp = meta.get("genre_jp") or cfg["genre_jp"]
        fmt = cfg["format"]
        cov_for_measure = (sub / "cover_9x16.png") if (fmt == "long_16x9" and (sub / "cover_9x16.png").is_file()) else (sub / "cover.jpg")
        obj = analyze_video_objective(
            vid_src, cov_for_measure, caption_text=cap, script_text=scr, genre_jp=genre_jp, format_kind=fmt,
        )
        if multimodal and (sub / "video.mp4").is_file():
            _ensure_qc_proxy(sub / "video.mp4", ffmpeg_bin=ff_probe)

        # Tokyo Studio v8.0: Emit Director BEFORE Personas so default queue naturally supports Two-Tier Director Triage
        dir_prompt = build_blind_director_prompt(
            candidate_id=cid, packet_dir=sub, genre_jp=genre_jp,
            viral_anchor_jp=cfg["viral_anchor_jp"], script_text=scr, caption_text=cap,
            format_kind=fmt, channel_id=ch, objective=obj, multimodal=multimodal,
        )
        cjobs = [{
            "candidate_id": cid, "channel_id": ch, "format_kind": fmt, "persona_id": director["id"], "kind": "director",
            "role": f"{cid} | Director {director['name_ja']} ({ch} Specialist)",
            "prompt": dir_prompt,
            "schema": LONG_DIRECTOR_VERDICT_SCHEMA if fmt == "long_16x9" else DIRECTOR_VERDICT_SCHEMA,
        }]
        for pid in _select_panel_personas(cfg["personas"], mode):
            cal_note = ""
            if use_calibration_notes:
                offset = float(_lookup_persona_cal(pcal, pid).get("score_bias_offset", 0.0))
                if offset <= -0.4:
                    cal_note = f"あなたは過去のブラインド審査で甘く採点する傾向があった（補正 {offset:+.2f}）。より辛口に採点せよ。"
            prompt = build_blind_persona_prompt(
                candidate_id=cid, packet_dir=sub, persona_id=pid, genre_jp=genre_jp,
                viral_anchor_jp=cfg["viral_anchor_jp"], script_text=scr, caption_text=cap,
                multimodal=multimodal, format_kind=fmt, calibration_notes=cal_note,
                duration_s=float(obj.get("duration_s") or 0.0),
            )
            cjobs.append({
                "candidate_id": cid, "channel_id": ch, "format_kind": fmt, "persona_id": pid, "kind": "persona",
                "role": f"{cid} | {PERSONAS[pid]['name_ja']} ({PERSONAS[pid]['age']}{PERSONAS[pid]['gender']}·{PERSONAS[pid]['archetype']})",
                "prompt": prompt, "schema": PERSONA_VERDICT_SCHEMA,
            })
        return cid, ch, fmt, obj, cjobs

    # Schedule longest videos (largest MP4s) first across 4 worker threads to saturate 4-core runners
    if len(packet_subs) > 1 and multimodal:
        from concurrent.futures import ThreadPoolExecutor
        ordered_subs = sorted(
            packet_subs,
            key=lambda s: (s / "video.mp4").stat().st_size if (s / "video.mp4").is_file() else 0,
            reverse=True,
        )
        with ThreadPoolExecutor(max_workers=min(4, len(ordered_subs))) as ex:
            prepped_map = {res[0]: res for res in ex.map(_prep_one_packet, ordered_subs)}
        prepped = [prepped_map[s.name] for s in packet_subs if s.name in prepped_map]
    else:
        prepped = [_prep_one_packet(s) for s in packet_subs]

    for cid, ch, fmt, obj, cjobs in prepped:
        format_map[cid] = fmt
        channel_map[cid] = ch
        objective_map[cid] = obj
        jobs.extend(cjobs)

    return {
        "packets_dir": str(packets_dir.resolve()),
        "multimodal": multimodal,
        "panel_mode": mode,
        "expected_personas": expected_personas,
        "calibration_notes_applied": bool(use_calibration_notes),
        "format_map": format_map,
        "channel_map": channel_map,
        "objective": objective_map,
        "jobs": jobs,
    }


IMAGE_QC_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": [
        "channel_id", "director_id", "overall_visual_score", "character_consistency_score",
        "historical_cultural_accuracy_score", "rejected_shots", "visual_flaws",
        "must_regenerate_before_render", "verdict",
    ],
    "properties": {
        "channel_id": {"type": "string"},
        "director_id": {"type": "string"},
        "overall_visual_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "character_consistency_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "historical_cultural_accuracy_score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "rejected_shots": {"type": "array", "items": {"type": "string"}},
        "visual_flaws": {"type": "array", "items": {"type": "string"}},
        "must_regenerate_before_render": {"type": "boolean"},
        "verdict": {"type": "string", "enum": ["PASS", "REVISE", "KILL"]},
    },
}


def build_image_qc_prompt(
    channel_id: str,
    sheet_path: Path | list[Path],
    topic_ja: str,
    script_summary_ja: str = "",
) -> str:
    """Gate 3 Pre-Render Visual & Cultural Accuracy Audit by the channel's Dedicated Specialist Director.

    Catches AI anachronisms (e.g. Chinese terracotta warriors instead of Japanese Haniwa on K10),
    broken AI Japanese text, Western interiors in K12/K13 Japanese family dramas, face drift across shots,
    and blurry/unusable photos BEFORE spending Cloud render time.
    """
    d = CHANNEL_DIRECTORS[channel_id]
    cfg = CHANNEL_ROUTING[channel_id]
    if isinstance(sheet_path, (list, tuple)):
        sheet_list = [Path(p).resolve() for p in sheet_path if str(p).strip()]
    else:
        sheet_list = [Path(sheet_path).resolve()] if str(sheet_path or "").strip() else []
    if not sheet_list:
        raise ValueError(f"Gate 3 build_image_qc_prompt for {channel_id} requires at least one sheet path")
    if len(sheet_list) == 1:
        read_instr = f"1. `read_file` でコンタクトシート／素材一覧画像 `{sheet_list[0]}`（ImageOptions: MediaResolution='high'）を1ターン目で確認せよ（外部コマンド不要）。"
    else:
        bullets = "\n".join(f"   - `{p}`" for p in sheet_list)
        read_instr = (
            "1. 以下の全コンタクトシート画像を1ターン目で並列 `read_file`（ImageOptions: MediaResolution='high'）で確認せよ（外部コマンド不要）：\n"
            + bullets
        )
    ch_mem_block = _format_channel_memory_brief(channel_id, current_text=f"{topic_ja} {script_summary_ja}")
    visual_bible_block = ""
    try:
        from tools import visual_prompt_kit as _vpk
        visual_bible_block = _vpk.format_gate3_visual_rules(channel_id)
    except Exception:
        visual_bible_block = ""
    return f"""あなたは「{d['name_ja']}（{d['age']}歳・{d['role_ja']}）」です。
本レンダリング（MP4書き出し）に入る前の **Gate 3（画像・素材・時代考証チェック）** を担当します。
{ch_mem_block}{visual_bible_block}
【必須手順】
{read_instr}
2. 以下を厳格査定し、2ターン目で直ちに `finish` ツールにJSONを返せ：
   - **時代・文化考証（日本らしさ）**: 日本の古墳なのに中国兵馬俑風、日本の家庭なのに欧米キッチン・左ハンドル車、AI生成の崩壊した謎漢字・ロゴが混入していないか。
   - **人物・作画の一貫性**: 連続シーンで同一人物（夫婦・主人公）の顔・髪型・服装・色調がバラバラになっていないか。
   - **スマホ35%縮小での訴求力**: 暗すぎて潰れていないか、白余白だらけで弱くないか、テキスト被り・切れがないか。
   - **ジャンル基準**: {cfg['viral_anchor_jp']}

【審査対象】
- チャンネル: `{channel_id}` ({cfg['genre_jp']})
- 企画タイトル: {topic_ja}
- 脚本要旨: {script_summary_ja or '（画像シートとタイトル基準で査定）'}

問題ショットがあれば `rejected_shots` に番号/特徴を明記し、1枚でも致命的考証ミスや文字崩壊があれば `must_regenerate_before_render=true`、`verdict="REVISE"` または `"KILL"` を出せ。
`channel_id`="{channel_id}"、`director_id`="{d['id']}" を必ず入れよ。
"""


def prepare_image_qc_spec(items: list[dict[str, Any]], *, verify_exists: bool = False) -> dict[str, Any]:
    """Build a Gate 3 Pre-Render Image & Cultural Accuracy QC spec for `tools/image_qc_workflow.py`."""
    jobs: list[dict[str, Any]] = []
    seen_job_ids: dict[str, int] = {}
    for item in items:
        ch = _normalize_channel_code(item["channel_id"])
        if not ch:
            raise ValueError(f"Unknown channel_id in Gate 3 items: {item.get('channel_id')!r}")
        d = CHANNEL_DIRECTORS[ch]
        if "sheet_paths" in item and item["sheet_paths"] is not None:
            raw_paths = item["sheet_paths"]
            if isinstance(raw_paths, (str, Path)):
                raw_paths = [raw_paths]
            sheet_list = [Path(p).resolve() for p in raw_paths if str(p).strip()]
        else:
            sp_raw = str(item.get("sheet_path") or "").strip()
            sheet_list = [Path(sp_raw).resolve()] if sp_raw else []
        if not sheet_list:
            raise ValueError(f"Gate 3 item for {ch} has no non-empty sheet_path/sheet_paths")
        if verify_exists:
            missing = [str(p) for p in sheet_list if not p.is_file()]
            if missing:
                raise FileNotFoundError(f"Gate 3 sheet file(s) not found for {ch}: {missing}")
        base_id = str(item.get("job_id") or (f"{ch}:{sheet_list[0].name}" if len(sheet_list) == 1 else f"{ch}:sheets_{len(sheet_list)}"))
        count = seen_job_ids.get(base_id, 0) + 1
        seen_job_ids[base_id] = count
        job_id = base_id if count == 1 else f"{base_id}#{count}"
        prompt = build_image_qc_prompt(
            channel_id=ch,
            sheet_path=sheet_list if len(sheet_list) > 1 else sheet_list[0],
            topic_ja=item["topic_ja"],
            script_summary_ja=item.get("script_summary_ja", ""),
        )
        jobs.append({
            "job_id": job_id,
            "channel_id": ch,
            "director_id": d["id"],
            "role": f"Gate 3 Image QC | {ch} Director {d['name_ja']} ({sheet_list[0].name})" if len(sheet_list) == 1 else f"Gate 3 Image QC | {ch} Director {d['name_ja']} ({len(sheet_list)} sheets)",
            "sheet_path": str(sheet_list[0]),
            "sheet_paths": [str(p) for p in sheet_list],
            "topic_ja": item["topic_ja"],
            "prompt": prompt,
            "schema": IMAGE_QC_SCHEMA,
        })
    return {"jobs": jobs}


def prepare_tournament_spec(topics: list[dict[str, str]], mode: str = "full") -> dict[str, Any]:
    """Build Gate 2 multi-channel tournament spec (`v8`/`quad`: 4W+5J unlimited-quota mode, `full`: 3W+5J, `lean`: 2W+2J)."""
    raw_m = str(mode or "full").strip().lower()
    eff_mode = "lean" if raw_m == "lean" else ("v8" if raw_m in ("v8", "quad") else "full")
    mem = load_calibration_memory()
    floors_cfg = mem.get("script_gate_floors") or {}
    channels_out: list[dict[str, Any]] = []
    for item in topics:
        ch = _normalize_channel_code(item["channel_id"])
        if not ch:
            raise ValueError(f"Unknown channel_id in tournament topics: {item.get('channel_id')!r}")
        cfg = CHANNEL_ROUTING[ch]
        d = CHANNEL_DIRECTORS[ch]
        fmt = cfg["format"]
        fl = floors_cfg.get(fmt) or {}
        script_floor = float(fl.get("winner_avg_min", 7.8 if fmt == "long_16x9" else 7.5))
        max_ai = float(fl.get("max_ai_smell", 3.0 if fmt == "long_16x9" else 3.5))
        ch_mem_block = _format_channel_memory_brief(ch, mem, current_text=item["topic_brief"])
        fact_notes = str(item.get("fact_pack") or item.get("research_notes") or "").strip()
        writers = build_script_tournament_prompts(ch, item["topic_brief"], fact_notes, mode=eff_mode)
        judges: list[dict[str, str]] = []
        persona_ids = (
            [pid for pid in cfg["personas"] if PERSONAS.get(pid, {}).get("archetype") == "critical_factchecker"][:1]
            if eff_mode == "lean"
            else list(cfg["personas"])
        )
        for pid in persona_ids:
            p = PERSONAS[pid]
            judges.append({
                "judge_id": pid,
                "role": f"{ch} Judge | {p['name_ja']} ({p['age']}{p['gender']}·{p['archetype']})",
                "prompt_prefix": (
                    f"あなたは日本の視聴者「{p['name_ja']}（{p['age']}歳・{p['gender']}・{p['location']}・{p['job']}）」です。\n"
                    f"視聴習慣: {p['viewing_habit']}\n"
                    f"即スワイプ地雷: {' ／ '.join(p['swipe_triggers'])}\n"
                    f"保存・コメントしたくなるツボ: {' ／ '.join(p['engagement_triggers'])}\n"
                    f"基準（9.0点アンカー）: {cfg['viral_anchor_jp']}\n"
                    f"{ch_mem_block}"
                    "【厳格比較＋2バスケット分離ルール】提示された全案に甘い点をつけるな。修正指示は必ず【A: 読み上げ本文の必須修正（body_spoken_fixes・最大4項目、電報調・Wikipedia化厳禁）】と【B: キャプション・テロップへ逃がす詳細注記（caption_footnote_fixes）】に分けて出力せよ。\n"
                ),
            })
        judges.append({
            "judge_id": d["id"],
            "role": f"{ch} Director | {d['name_ja']} (Specialist)",
            "prompt_prefix": (
                f"あなたは「{d['name_ja']}（{d['age']}歳・{d['role_ja']}）」です。\n"
                f"専門チェック基準:\n" + "\n".join(f"- {c}" for c in d["audit_checklist"]) + "\n"
                f"ジャンル9.0点アンカー: {cfg['viral_anchor_jp']}\n"
                f"{ch_mem_block}"
                "【厳格比較＋Anti-Wikipedia拒否権】編集長として各案を厳しく採点し、勝者案に対しても必ず【A: 読み上げ本文の修正（body_spoken_fixes・自然な会話3〜4ビート維持）】と【B: キャプション補足（caption_footnote_fixes）】を明確に分離して指示せよ。\n"
            ),
        })
        channels_out.append({
            "channel_id": ch,
            "format": fmt,
            "genre_jp": cfg["genre_jp"],
            "viral_anchor_jp": cfg["viral_anchor_jp"],
            "director_name_ja": d["name_ja"],
            "director_role_ja": d["role_ja"],
            "topic_brief": item["topic_brief"],
            "research_notes": fact_notes,
            "fact_pack": fact_notes,
            "script_floor": script_floor,
            "max_ai_smell": max_ai,
            "max_rewrite_rounds": int(fl.get("max_rewrite_rounds", 2)),
            "channel_pitfalls": (mem.get("channel_pitfall_memory") or {}).get(ch) or [],
            "writers": writers,
            "judges": judges,
        })
    return {"mode": eff_mode, "channels": channels_out}


def _cmd_prepare_image_qc(args: argparse.Namespace) -> int:
    raw_items = json.loads(Path(args.items).read_text(encoding="utf-8"))
    items = raw_items.get("items", raw_items) if isinstance(raw_items, dict) else raw_items
    doc = prepare_image_qc_spec(items, verify_exists=True)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Prepared Gate 3 Image QC: {len(doc['jobs'])} specialist director job(s) -> {out}")
    return 0


def _cmd_prepare_tournament(args: argparse.Namespace) -> int:
    topics = json.loads(Path(args.topics).read_text(encoding="utf-8"))
    if isinstance(topics, dict):
        topics = topics.get("topics", [])
    doc = prepare_tournament_spec(topics, mode=getattr(args, "mode", "lean"))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    n_w = sum(len(c["writers"]) for c in doc["channels"])
    n_j = sum(len(c["judges"]) for c in doc["channels"])
    print(f"Prepared Gate 2 tournament ({doc.get('mode', 'lean')}): {len(doc['channels'])} channels ({n_w} writers + {n_j} specialist judges) -> {out}")
    return 0


def _cmd_measure(args: argparse.Namespace) -> int:
    pdir = Path(args.dir)
    meta = json.loads((pdir / "meta.json").read_text(encoding="utf-8")) if (pdir / "meta.json").is_file() else {}
    cap = (pdir / "caption.txt").read_text(encoding="utf-8") if (pdir / "caption.txt").is_file() else ""
    scr = (pdir / "script.txt").read_text(encoding="utf-8") if (pdir / "script.txt").is_file() else ""
    ff_probe = preflight._find_ffmpeg()
    probe_dur = _probe_duration(pdir / "video.mp4", ff_probe) if (ff_probe and (pdir / "video.mp4").is_file()) else 0.0
    ch = _resolve_channel_from_meta(meta, cid=pdir.name, duration_s=probe_dur)
    fmt = CHANNEL_ROUTING[ch]["format"]
    cov = (pdir / "cover_9x16.png") if (fmt == "long_16x9" and (pdir / "cover_9x16.png").is_file()) else (pdir / "cover.jpg")
    res = analyze_video_objective(
        pdir / "video.mp4", cov, caption_text=cap, script_text=scr,
        genre_jp=meta.get("genre_jp") or CHANNEL_ROUTING[ch]["genre_jp"], format_kind=fmt,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def _cmd_prepare_blind_jobs(args: argparse.Namespace) -> int:
    doc = prepare_blind_jobs(
        Path(args.packets_dir),
        multimodal=not args.script_only,
        use_calibration_notes=args.use_calibration_notes,
        panel_mode=getattr(args, "panel_mode", "full"),
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Prepared {len(doc['jobs'])} specialist blind jobs ({doc.get('panel_mode', 'full')}) across {len(doc['objective'])} candidates -> {out}")
    return 0


def _cmd_aggregate(args: argparse.Namespace) -> int:
    verdicts_doc = json.loads(Path(args.verdicts).read_text(encoding="utf-8"))
    raw_map = verdicts_doc.get("raw", verdicts_doc)
    obj_map = verdicts_doc.get("objective", {})
    fmt_map = verdicts_doc.get("format_map", {})
    ch_map = verdicts_doc.get("channel_map", {})
    cal_applied = bool(verdicts_doc.get("calibration_notes_applied", False))
    exp_p = int(verdicts_doc.get("expected_personas") or (2 if verdicts_doc.get("panel_mode") == "lean" else 4))
    aggregated = {
        cid: aggregate_candidate_verdicts(
            cid,
            payload.get("personas", []),
            payload.get("director"),
            obj_map.get(cid),
            format_kind=_infer_format_kind(cid, obj_map.get(cid), fmt_map, ch_map),
            expected_personas=exp_p,
            calibration_notes_applied=cal_applied,
        )
        for cid, payload in sorted(raw_map.items())
    }
    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(
            json.dumps({"format_map": fmt_map, "objective": obj_map, "aggregated": aggregated}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    print(json.dumps(aggregated, ensure_ascii=False, indent=2))
    return 0


def _cmd_score_backtest(args: argparse.Namespace) -> int:
    verdicts_doc = json.loads(Path(args.verdicts).read_text(encoding="utf-8"))
    truth_doc = json.loads(Path(args.truth).read_text(encoding="utf-8"))
    raw_map = verdicts_doc.get("raw", verdicts_doc)
    obj_map = verdicts_doc.get("objective", {})
    fmt_map = verdicts_doc.get("format_map", {})
    ch_map = verdicts_doc.get("channel_map", {})
    cal_applied = bool(verdicts_doc.get("calibration_notes_applied", False))
    exp_p = int(verdicts_doc.get("expected_personas") or (2 if verdicts_doc.get("panel_mode") == "lean" else 4))
    aggregated = {
        cid: aggregate_candidate_verdicts(
            cid,
            payload.get("personas", []),
            payload.get("director"),
            obj_map.get(cid),
            format_kind=_infer_format_kind(cid, obj_map.get(cid), fmt_map, ch_map),
            expected_personas=exp_p,
            calibration_notes_applied=cal_applied,
        )
        for cid, payload in raw_map.items()
    }
    summary = evaluate_backtest(aggregated, raw_map, truth_doc)
    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(
            json.dumps(
                {"format_map": fmt_map, "objective": obj_map, "aggregated": aggregated, "summary": summary},
                ensure_ascii=False, indent=2,
            ),
            encoding="utf-8",
        )
    if args.update_memory:
        apply_calibration_to_memory(summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tokyo Studio v7.0 — 9-Channel Frozen Standard (45 Japanese Specialist Agents)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_m = sub.add_parser("measure")
    p_m.add_argument("--dir", required=True)
    p_m.set_defaults(func=_cmd_measure)

    p_pb = sub.add_parser("prepare-blind-jobs")
    p_pb.add_argument("--packets-dir", required=True)
    p_pb.add_argument("--out", required=True)
    p_pb.add_argument("--script-only", action="store_true")
    p_pb.add_argument("--use-calibration-notes", action="store_true")
    p_pb.add_argument("--panel-mode", choices=["full", "lean"], default="full")
    p_pb.set_defaults(func=_cmd_prepare_blind_jobs)

    p_pt = sub.add_parser("prepare-tournament")
    p_pt.add_argument("--topics", required=True)
    p_pt.add_argument("--out", required=True)
    p_pt.add_argument("--mode", choices=["v8", "full", "lean"], default="v8")
    p_pt.set_defaults(func=_cmd_prepare_tournament)

    p_iq = sub.add_parser("prepare-image-qc")
    p_iq.add_argument("--items", required=True)
    p_iq.add_argument("--out", required=True)
    p_iq.set_defaults(func=_cmd_prepare_image_qc)

    p_ag = sub.add_parser("aggregate")
    p_ag.add_argument("--verdicts", required=True)
    p_ag.add_argument("--out", default="")
    p_ag.set_defaults(func=_cmd_aggregate)

    p_sb = sub.add_parser("score-backtest")
    p_sb.add_argument("--verdicts", required=True)
    p_sb.add_argument("--truth", required=True)
    p_sb.add_argument("--out", default="")
    p_sb.add_argument("--update-memory", action="store_true")
    p_sb.set_defaults(func=_cmd_score_backtest)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
