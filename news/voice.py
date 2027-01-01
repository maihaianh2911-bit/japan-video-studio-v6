"""Synthesize short Japanese lines and time captions against the generated WAV."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
from io import BytesIO
import json
import os
import re
import subprocess
import threading
import uuid
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import wave

from .render import caption_chunks, reading_weight

VOICEVOX = os.environ.get("VOICEVOX_URL", "http://127.0.0.1:50021")
AIVIS = os.environ.get("AIVIS_URL", "http://127.0.0.1:10101")
_ACTIVE_BASE_URL = None
_THREAD_BASE_URL = threading.local()
_SYNCED_DICT_KEYS: set[tuple[str, str]] = set()
_SYNCED_DICT_LOCK = threading.Lock()


@dataclass(frozen=True)
class Caption:
    start: float
    end: float
    text: str
    # (share of the text, share of the time) points: how far the voice has read at which moment of the caption,
    # from the real lengths of the sounds (spoken_times); empty when unknown (the renderer then estimates)
    marks: tuple = ()


PAUSES = "、，。．！？!?…"            # where the voice pauses
SMALL_KANA = "ゃゅょぁぃぅぇぉゎャュョァィゥェォヮ"   # said together with the kana before: no sound of their own
LEAD = 0.1                           # a caption comes this much before its first sound, when the voice pauses there


def sounds_of(char):
    """How many sounds (morae) a character is: exactly known for kana, None for kanji, digits and letters."""
    if char in SMALL_KANA:
        return 0.0
    if "\u3041" <= char <= "\u3096" or "\u30a1" <= char <= "\u30fa" or char == "ー":
        return 1.0
    return None


def spoken_times(text, query, duration):
    """When the voice says every character of `text`: a list of (begin, end) in seconds from the start of the
    line's sound, from the real lengths VOICEVOX gave for every sound (audio_query: accent_phrases[].moras[]
    .consonant_length / vowel_length, pause_mora), stretched to the real `duration`. The pauses and the sounds are
    exact; which sounds belong to which character is exact for kana, and kanji share the remaining sounds of their
    stretch between two pauses by their usual weight. A mark or a bracket takes no time (it comes with the
    character before it). None when the text and the reading cannot be laid side by side (another number of
    pauses, no sounds): the caller then estimates."""
    phrases = query.get("accent_phrases") or []
    groups, pauses = [[]], []
    for number, phrase in enumerate(phrases):
        groups[-1] += [(mora.get("consonant_length") or 0.0) + (mora.get("vowel_length") or 0.0)
                       for mora in phrase.get("moras") or []]
        pause = phrase.get("pause_mora")
        if pause and number < len(phrases) - 1:
            pauses.append((pause.get("vowel_length") or 0.0) * (query.get("pauseLengthScale") or 1.0))
            groups.append([])
    # the text in stretches of spoken characters, cut where a pause mark stands between two of them
    stretches, waiting = [[]], False
    for index, char in enumerate(text):
        if char in PAUSES:
            waiting = bool(stretches[-1])
        elif reading_weight(char) > 0 or sounds_of(char) is not None:
            if waiting:
                stretches.append([])
            waiting = False
            stretches[-1].append(index)
    if len(stretches) != len(groups) or not all(stretches) or not all(groups) or duration <= 0:
        return None
    said = {}   # character index -> (begin, end), before stretching
    clock = query.get("prePhonemeLength") or 0.0
    for stretch, lengths, pause in zip(stretches, groups, [*pauses, 0.0]):
        known = [sounds_of(text[index]) for index in stretch]
        guessed = [reading_weight(text[index]) if sounds is None else 0.0 for index, sounds in zip(stretch, known)]
        rest = len(lengths) - sum(sounds or 0.0 for sounds in known)
        if sum(guessed) > 0 and rest > 0:      # kana take their own sounds, the kanji share the others
            counts = [weight * rest / sum(guessed) if sounds is None else sounds
                      for sounds, weight in zip(known, guessed)]
        elif not sum(guessed) and abs(rest) < 0.5:   # kana only, and as many sounds as kana
            counts = known
        else:                                  # the counts do not fit: every character by its usual weight
            weights = [reading_weight(text[index]) for index in stretch]
            counts = [weight * len(lengths) / (sum(weights) or 1.0) for weight in weights]
        edges = [0.0]
        for length in lengths:
            edges.append(edges[-1] + length)

        def moment(sounds):   # seconds into this stretch after that many sounds
            whole = min(int(sounds), len(lengths) - 1)
            return edges[whole] + (edges[whole + 1] - edges[whole]) * min(1.0, sounds - whole)

        done = 0.0
        for index, count in zip(stretch, counts):
            said[index] = (clock + moment(done), clock + moment(done + count))
            done += count
        clock += edges[-1] + pause
    total = clock + (query.get("postPhonemeLength") or 0.0)
    scale = duration / total if total > 0 else 1.0
    times, last = [], said[stretches[0][0]][0] * scale
    for index in range(len(text)):
        if index in said:
            times.append((said[index][0] * scale, said[index][1] * scale))
            last = times[-1][1]
        else:
            times.append((last, last))
    return times


def _snap_cuts_to_pcm_valleys(cuts, raw_pcm: bytes, rate: int, position: float, duration: float, texts):
    """Snap interior multi-chunk caption cut boundaries to genuine silence/breath valleys in `raw_pcm`.

    Eliminates 1-2s early/late subtitle drift on neural Style-Bert-VITS2 (AivisSpeech) lines whose
    actual pause rhythm differs from `/audio_query` stub durations.
    """
    if not raw_pcm or len(cuts) < 3 or rate <= 0 or duration <= 0.8:
        return cuts
    import array
    import math

    samples = array.array("h")
    samples.frombytes(raw_pcm[: (len(raw_pcm) // 2) * 2])
    win = max(1, int(rate * 0.020))  # 20ms analysis frames
    n_frames = len(samples) // win
    if n_frames < 20:
        return cuts
    rms = []
    for i in range(n_frames):
        seg = samples[i * win : (i + 1) * win]
        s2 = sum(x * x for x in seg)
        rms.append(math.sqrt(s2 / win))
    peak = max(rms) if rms else 0.0
    if peak <= 10.0:
        return cuts
    active = sorted(r for r in rms if r > peak * 0.04)
    if not active:
        return cuts
    active_med = active[len(active) // 2]
    quiet_thr = max(peak * 0.015, active_med * 0.16)
    # Identify contiguous quiet runs >= 40ms (2 frames)
    valleys = []
    i = 0
    while i < n_frames:
        if rms[i] <= quiet_thr:
            j = i
            while j < n_frames and rms[j] <= quiet_thr:
                j += 1
            if j - i >= 2:
                valleys.append((i * 0.020, j * 0.020, (j - i) * 0.020))
            i = j
        else:
            i += 1
    if not valleys:
        return cuts

    # Cinema v8.0: Punctuation-aware global monotonic DP across interior cuts (eliminates cascading drift
    # on 3-4 chunk Style-Bert-VITS2 lines while giving strong preference to >=80ms natural breath pauses).
    n_int = len(cuts) - 2
    candidates: list[list[tuple[float, float]]] = []
    for k in range(1, len(cuts) - 1):
        t_est = cuts[k] - position
        prev_txt = (texts[k - 1] if (k - 1) < len(texts) else "").strip()
        is_punct = prev_txt.endswith(("、", "，", "。", "．", "！", "？", "!", "?", "」", "』", "…"))
        max_shift = 0.90 if is_punct else 0.58
        lo = max(0.28, t_est - max_shift)
        hi = min(duration - 0.28, t_est + max_shift)
        cands: list[tuple[float, float]] = [(t_est, 0.95 if is_punct else 0.65)]
        for v0, v1, vlen in valleys:
            t_cut = max(v0, v1 - 0.06)
            if t_cut < lo or t_cut > hi:
                continue
            if is_punct:
                bonus = min(0.45, (0.16 if vlen >= 0.08 else 0.04) + vlen * 0.65)
            else:
                bonus = min(0.26, (0.08 if vlen >= 0.08 else 0.02) + vlen * 0.45)
            cands.append((t_cut, abs(t_cut - t_est) - bonus))
        candidates.append(cands)

    # DP over interior cuts enforcing non-overlapping minimum chunk hold
    min_holds = [
        min(max(0.32, (cuts[i + 1] - cuts[i]) * 0.58), max(0.45, (cuts[i + 1] - cuts[i]) * 0.45))
        for i in range(len(cuts) - 1)
    ]
    dp_cost: list[list[float]] = []
    dp_prev: list[list[int]] = []
    for idx, cands in enumerate(candidates):
        costs_cur: list[float] = []
        prevs_cur: list[int] = []
        for t_c, local_c in cands:
            if idx == 0:
                if t_c < min_holds[0]:
                    costs_cur.append(1e9)
                else:
                    costs_cur.append(local_c)
                prevs_cur.append(-1)
            else:
                best_v = 1e9
                best_p = -1
                for p_i, (t_p, _) in enumerate(candidates[idx - 1]):
                    if dp_cost[idx - 1][p_i] >= 1e8:
                        continue
                    if t_c - t_p < min_holds[idx]:
                        continue
                    v = dp_cost[idx - 1][p_i] + local_c
                    if v < best_v:
                        best_v = v
                        best_p = p_i
                costs_cur.append(best_v)
                prevs_cur.append(best_p)
        dp_cost.append(costs_cur)
        dp_prev.append(prevs_cur)

    # Pick best terminal state respecting final chunk hold
    best_last_i = -1
    best_total = 1e9
    for i_c, (t_c, _) in enumerate(candidates[-1]):
        if duration - t_c >= min_holds[-1] and dp_cost[-1][i_c] < best_total:
            best_total = dp_cost[-1][i_c]
            best_last_i = i_c
    if best_last_i < 0:
        return cuts

    snapped = list(cuts)
    cur_i = best_last_i
    for idx in range(n_int - 1, -1, -1):
        snapped[idx + 1] = position + candidates[idx][cur_i][0]
        cur_i = dp_prev[idx][cur_i]
        if cur_i < 0 and idx > 0:
            return cuts
    return snapped


def line_captions(chunks, position, duration, times, exact, pcm=None, rate=24000):
    """The captions of one spoken line. Without `times`, or when not `exact`, each caption gets its share of the
    line by its number of characters (as always); `exact`: it starts when the voice reaches it (a little before,
    when the voice pauses there). With `times` every caption also carries its marks."""
    texts = [chunk.replace("\n", "") for chunk in chunks]
    length = sum(map(len, texts))
    offsets = [sum(map(len, texts[:number])) for number in range(len(texts) + 1)]
    if times and exact and len(times) >= length:
        cuts = [position]
        for offset in offsets[1:-1]:
            begins = next((begin for begin, end in times[offset:] if end > begin), times[offset][0])
            cuts.append(position + max(times[offset - 1][1], begins - LEAD))
        cuts.append(position + duration)
        if any(cuts[i + 1] <= cuts[i] + 0.04 for i in range(len(cuts) - 1)):
            cuts = None
    else:
        cuts = None
    if cuts is None:
        cuts = [position]
        if exact:
            weights = [sum(max(0.0, reading_weight(ch)) for ch in t) for t in texts]
            w_tot = sum(weights)
            for text, wt in zip(texts, weights):
                share = (wt / w_tot) if w_tot > 0 else (len(text) / max(1, length))
                cuts.append(cuts[-1] + duration * share)
        else:
            for text in texts:
                cuts.append(cuts[-1] + duration * len(text) / max(1, length))
    if exact and pcm and len(chunks) >= 2:
        cuts = _snap_cuts_to_pcm_valleys(cuts, pcm, rate, position, duration, texts)
    captions = []
    for number, chunk in enumerate(chunks):
        start, end = cuts[number], cuts[number + 1]
        marks = []
        if times and end > start:
            first, size = offsets[number], len(texts[number])
            for count in range(size):
                for share, moment in zip((count, count + 1), times[first + count]):
                    mark = (round(share / size, 4), round((position + moment - start) / (end - start), 4))
                    if not marks or mark != marks[-1]:
                        marks.append(mark)
        captions.append(Caption(start, end, chunk, tuple(marks)))
    return captions


def request(path, *, params=None, data=None):
    base = getattr(_THREAD_BASE_URL, "url", None) or _ACTIVE_BASE_URL or os.environ.get("VOICEVOX_URL") or VOICEVOX
    url = base + path + (f"?{urlencode(params)}" if params else "")
    headers = {"Content-Type": "application/json"} if data else {}
    with urlopen(Request(url, data=data, headers=headers), timeout=90) as response:
        return response.read()


_DEFAULT_REQUEST = request


SPEAKER, STYLE = "青山龍星", "ノーマル"   # default Short narrator; "aivis:<name>/<style>" selects AivisSpeech 1.3.1
KOSHITSU_BARITONE_B_CANDIDATES = (("麒ヶ島宗麟", "ノーマル"), ("剣崎雌雄", "ノーマル"), ("玄野武宏", "ノーマル"))

# Selective rare/historical proper-noun reading overrides for 16:9 `rekishi` documentaries on AivisSpeech
# (Style-Bert-VITS2): keeps 95%+ of each sentence in natural Kanji+Kana so DeBERTa generates authentic human
# documentary prosody while preventing pyopenjtalk from misreading rare historical compounds (e.g. 徴兵軍 -> ちょうへいぐん).
REKISHI_AIVIS_RARE_READINGS: tuple[tuple[str, str], ...] = tuple(
    sorted(
        {
            "睡虎地秦簡": "すいこちしんかん",
            "焚書坑儒": "ふんしょこうじゅ",
            "指鹿為馬": "しろくいば",
            "破釜沈船": "はふちんせん",
            "二世皇帝": "にせいこうてい",
            "始皇帝陵": "しこうていりょう",
            "秩禄処分": "ちつろくしょぶん",
            "大久保利通": "おおくぼとしみち",
            "篠原国幹": "しのはらくにもと",
            "西郷隆盛": "さいごうたかもり",
            "桐野利秋": "きりのとしあき",
            "村田新八": "むらたしんぱち",
            "別府晋介": "べっぷしんすけ",
            "乃木希典": "のぎまれすけ",
            "山縣有朋": "やまがたありとも",
            "川路利良": "かわじとしよし",
            "土方歳三": "ひじかたとしぞう",
            "武者返し": "むしゃがえし",
            "熊本鎮台": "くまもとちんだい",
            "東京鎮台": "とうきょうちんだい",
            "鳥羽・伏見": "とば・ふしみ",
            "戊辰戦争": "ぼしんせんそう",
            "西南戦争": "せいなんせんそう",
            "徴兵軍": "ちょうへいぐん",
            "徴兵令": "ちょうへいれい",
            "廃刀令": "はいとうれい",
            "田原坂": "たばるざか",
            "谷干城": "たにたてき",
            "抜刀隊": "ばっとうたい",
            "私学校": "しがっこう",
            "近衛兵": "このえへい",
            "神風連": "しんぷうれん",
            "可愛岳": "えのだけ",
            "新選組": "しんせんぐみ",
            "近藤勇": "こんどういさみ",
            "五稜郭": "ごりょうかく",
            "大沢郷": "だいたくごう",
            "阿房宮": "あぼうきゅう",
            "兵馬俑": "へいばよう",
            "秦直道": "しんちょくどう",
            "函谷関": "かんこくかん",
            "法三章": "ほうさんしょう",
            "旧六国": "きゅうりっこく",
            "家禄": "かろく",
            "下野": "げや",
            "城山": "しろやま",
            "陳勝": "ちんしょう",
            "呉広": "ごこう",
            "漁陽": "ぎょよう",
            "焚書": "ふんしょ",
            "霊渠": "れいきょ",
            "鉅鹿": "きょろく",
            "咸陽": "かんよう",
            "関中": "かんちゅう",
            "武関": "ぶかん",
            "趙高": "ちょうこう",
            "李斯": "りし",
            "胡亥": "こがい",
            "扶蘇": "ふそ",
            "蒙恬": "もうてん",
            "章邯": "しょうかん",
            "子嬰": "しえい",
            "項羽": "こうう",
            "劉邦": "りゅうほう",
            "蕭何": "しょうか",
            "匈奴": "きょうど",
            "南越": "なんえつ",
            "傀儡": "かいらい",
            "宦官": "かんがん",
            "組紐": "くみひも",
            # Cinema v6.1 (calibrated from Dot 1 45-agent Gate 5 catches on K06/K08):
            "清国": "しんこく",
            "薩賊": "さつぞく",
            "大坂": "おおさか",
            "岩倉具視": "いわくらともみ",
            "草履": "ぞうり",
            # Cinema v6.2/v6.7 (AivisSpeech rare proper-noun/archaeological/historical readings):
            # RULE: NEVER force all-hiragana on ordinary words or insert mid-compound commas (`、`) —
            # Style-Bert-VITS2 DeBERTa reads natural Kanji+Kana cleanly, whereas pure-hiragana/mid-word
            # commas caused `4〜6月->しのつから`, `推定、500トン`, `橋に火が->かしにひが`, `平方キロ` flatness.
            "生石神社": "おうしこじんじゃ",
            "石の宝殿": "いしのほうでん",
            "播磨国風土記": "はりまのくにふどき",
            "石舞台古墳": "いしぶたいこふん",
            "天井石": "てんじょうせき",
            "物部守屋": "もののべのもりや",
            "弓削大連": "ゆげのおおむらじ",
            "高砂市": "たかさごし",
            "浮石": "うきいし",
            "若泉敬": "わかいずみけい",
            "密使": "みっし",
            "肩代わり": "かたがわり",
            "署名入り": "しょめい入り",
            "現職首相": "げんしょくしゅしょう",
            "糸魚川": "いといがわ",
            "苗場山": "なえばさん",
            "佐渡島": "さどがしま",
            "下越": "かえつ",
            "上越": "じょうえつ",
            "中越": "ちゅうえつ",
            "標準報酬月額": "ひょうじゅんほうしゅうげつがく",
            "定時決定": "ていじけってい",
            "4〜6月": "4月から6月",
            "3〜5月": "3月から5月",
            "温かい": "あたたかい",
            "冷えていた": "ひえていた",
            "帰宅後": "きたくご",
            "禁足巨石": "きんそくきょせき",
            "北緯60度": "ほくいろくじゅうど",
            "北緯72度": "ほくいななじゅうにど",
            "たった1県": "たったいっけん",
            "1県": "いっけん",
            "太平洋側": "たいへいようがわ",
            "末っ子": "すえっこ",
            "越後山脈": "えちごさんみゃく",
            "三国山脈": "みくにさんみゃく",
            "信濃川": "しなのがわ",
            "千曲川": "ちくまがわ",
            "石室": "せきしつ",
            "1995年": "せんきゅうひゃくきゅうじゅうごねん",
            "阪神淡路大震災": "はんしんあわじだいしんさい",
            "核抜き": "かくぬき",
            "非核三原則": "ひかくさんげんそく",
            "渡河": "とか",
            "渡河直後": "とかちょくご",
            "ネマン川": "ねまんがわ",
            "穀物倉": "こくもつぐら",
            "硝煙": "しょうえん",
            "架橋部隊": "かきょうぶたい",
            "離反": "りはん",
            "独ソ戦": "どくそせん",
            "ボロ布": "ぼろぬの",
            "20日間": "はつかかん",
            "消防ポンプ": "しょうぼうポンプ",
            "ベレジナ川": "べれじながわ",
            "ネイ元帥": "ねいげんすい",
            "プロイセン": "ぷろいせん",
            "帝国軍": "ていこくぐん",
            "赤痢": "せきり",
            "蔓延": "まんえん",
            "一斉に": "いっせいに",
            "コサック騎兵": "コサックきへい",
            "1806年": "せんはっぴゃくろくねん",
            "1810年": "せんはっぴゃくじゅうねん",
            "1812年": "せんはっぴゃくじゅうにねん",
            "1814年": "せんはっぴゃくじゅうよねん",
            "1815年": "せんはっぴゃくじゅうごねん",
            "1853年": "せんはっぴゃくごじゅうさんねん",
            "1854年": "せんはっぴゃくごじゅうよねん",
            "1858年": "せんはっぴゃくごじゅうはちねん",
            "1860年": "せんはっぴゃくろくじゅうねん",
            "1864年": "せんはっぴゃくろくじゅうよねん",
            "1866年": "せんはっぴゃくろくじゅうろくねん",
            "1867年": "せんはっぴゃくろくじゅうななねん",
            "1868年": "せんはっぴゃくろくじゅうはちねん",
            "1941年": "せんきゅうひゃくよんじゅういちねん",
            "大艦隊": "だいかんたい",
            "鉄則を": "てっそくを",
            "慶喜": "よしのぶ",
            "無血開城": "むけつかいじょう",
            "6分で": "ろっぷんで",
            "7分で": "ななふんで",
            "8分で": "はっぷんで",
            "近衛兵": "このえへい",
            "退位": "たいい",
            "銃を杖に": "じゅうをつえに",
            "杖にした": "つえにした",
            "大和魂": "やまとだましい",
            "7300挺": "ななせんさんびゃくちょう",
            "巨椋池": "おぐらいけ",
            "相模の浦賀沖": "さがみのうらがおき",
            "中島三郎助": "なかじまさぶろうすけ",
            "堀達之助": "ほりたつのすけ",
            "与力": "よりき",
            "通詞": "つうじ",
            "上喜撰": "じょうきせん",
            "たった四杯で": "たったしはいで",
            "高速行軍": "こうそくこうぐん",
            "阿部正弘": "あべまさひろ",
            "老中首座": "ろうじゅうしゅざ",
            "外様大名": "とざまだいみょう",
            "急逝": "きゅうせい",
            "井伊直弼": "いいなおすけ",
            "彦根藩主": "ひこねはんしゅ",
            "孝明天皇": "こうめいてんのう",
            "勅許": "ちょっきょ",
            "安政の大獄": "あんせいのたいごく",
            "橋本左内": "はしもとさない",
            "留魂録": "りゅうこんろく",
            "身はたとひ": "みはたとい",
            "留め置かまし": "とどめおかまし",
            "旧暦6月3日": "きゅうれきろくがつみっか",
            "旧暦3月3日": "きゅうれきさんがつみっか",
            "旧暦1月3日": "きゅうれきいちがつみっか",
            "井伊の駕籠": "いいのかご",
            "駕籠": "かご",
            "柄袋": "つかぶくろ",
            "9万2400両": "きゅうまんにせんよんひゃくりょう",
            "木戸孝允": "きどたかよし",
            "下賜": "かし",
            "錦の御旗": "にしきのみはた",
            "徳川慶喜": "とくがわよしのぶ",
            "上表": "じょうひょう",
            "諸侯会議": "しょこうかいぎ",
            "恭順": "きょうじゅん",
            "命を賭した": "いのちをとした",
            "合議に賭けた": "ごうぎにかけた",
            "勝海舟": "かつかいしゅう",
            "40藩": "よんじゅっぱん",
            "東郷平八郎": "とうごうへいはちろう",
            "秋山真之": "あきやまさねゆき",
            "信濃丸": "しなのまる",
            "鎮海湾": "ちんかいわん",
            "下瀬火薬": "しもせかやく",
            "丁字戦法": "ていじせんぽう",
            "林則徐": "りんそくじょ",
            "道光帝": "どうこうてい",
            "欽差大臣": "きんさだいじん",
            "割譲": "かつじょう",
            "海国図志": "かいこくずし",
        }.items(),
        key=lambda kv: len(kv[0]),
        reverse=True,
    )
)


def _load_external_tts_readings() -> dict[str, str]:
    """Load unified Japanese proper-noun & mystery readings from `data/tts_user_dict.json` (Cinema v8.0)."""
    dict_path = Path(__file__).resolve().parent.parent / "data" / "tts_user_dict.json"
    if not dict_path.is_file():
        return {}
    try:
        raw = json.loads(dict_path.read_text(encoding="utf-8"))
        rd = raw.get("readings") if isinstance(raw, dict) else None
        if isinstance(rd, dict):
            return {str(k).strip(): str(v).strip() for k, v in rd.items() if str(k).strip() and str(v).strip()}
    except Exception:
        pass
    return {}


def _hira_to_kata(text: str) -> str:
    return "".join(chr(ord(c) + 0x60) if "\u3041" <= c <= "\u3096" else c for c in (text or ""))


_EXTERNAL_TTS_READINGS = _load_external_tts_readings()
_MERGED_RARE_DICT = {**_EXTERNAL_TTS_READINGS, **dict(REKISHI_AIVIS_RARE_READINGS)}
REKISHI_AIVIS_RARE_READINGS = tuple(sorted(_MERGED_RARE_DICT.items(), key=lambda kv: len(kv[0]), reverse=True))


def sync_tts_user_dict(base_url: str, extra_readings: dict[str, str] | None = None) -> bool:
    """Import unified Japanese proper-noun pronunciation dictionary into VOICEVOX / AivisSpeech via `/import_user_dict`.
    Idempotent per `(base_url, dict_hash)` and gracefully ignored when running offline/mocked tests."""
    if not base_url or request is not _DEFAULT_REQUEST:
        return False
    merged = dict(_EXTERNAL_TTS_READINGS)
    if isinstance(extra_readings, dict):
        for k, v in extra_readings.items():
            ks, vs = str(k).strip(), str(v).strip()
            if ks and vs:
                merged[ks] = vs
    if not merged:
        return False
    payload_words: dict[str, dict] = {}
    for surf, rd in sorted(merged.items()):
        # VOICEVOX/AivisSpeech `/import_user_dict` requires full UserDictWord schema (14 fields);
        # skip 1-char / comma / quote surfaces to avoid hijacking everyday verbs/particles.
        if len(surf) < 2 or "," in surf or '"' in surf or "\n" in surf:
            continue
        kata = re.sub(r"[、，。．・\s]+", "", _hira_to_kata(rd))
        if not kata or not re.fullmatch(r"[ァ-ヴー]+", kata):
            continue
        wid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"jvs-tts:{surf}"))
        payload_words[wid] = {
            "surface": surf,
            "priority": 7,
            "context_id": 1348,
            "part_of_speech": "名詞",
            "part_of_speech_detail_1": "固有名詞",
            "part_of_speech_detail_2": "一般",
            "part_of_speech_detail_3": "*",
            "inflectional_type": "*",
            "inflectional_form": "*",
            "stem": "*",
            "yomi": kata,
            "pronunciation": kata,
            "accent_type": 0,
            "accent_associative_rule": "*",
        }
    if not payload_words:
        return False
    d_hash = hashlib.sha256(json.dumps(payload_words, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]
    cache_key = (base_url, d_hash)
    with _SYNCED_DICT_LOCK:
        if cache_key in _SYNCED_DICT_KEYS:
            return True
    try:
        req = Request(
            base_url.rstrip("/") + "/import_user_dict?override=true",
            data=json.dumps(payload_words, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(req, timeout=30):
            pass
        with _SYNCED_DICT_LOCK:
            _SYNCED_DICT_KEYS.add(cache_key)
        return True
    except Exception:
        return False


# Cinema v6.0 Universal TTS Homophone & Kana-Boundary Pronunciation Guard (calibrated from Blind Japanese Backtest):
# Prevents catastrophic misreadings across ALL channels (VOICEVOX & AivisSpeech) such as:
#   - 巨大墓だ -> 「きょだいバカだ」 ("giant idiot")
#   - 島村農水大臣 -> 「しまむらの薄い大臣」 ("Shimamura's thin minister")
#   - 人口は約115万人 / 全長は約 -> 「じんこう はやく」 ("population faster!")
UNIVERSAL_TTS_SAFE_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    ("島村農水大臣", "しまむら、のうすいだいじん"),
    ("しまむらのうすいだいじん", "しまむら、のうすいだいじん"),
    ("農水大臣", "のうすいだいじん"),
    ("巨大墓", "きょだいなはか"),
    ("きょだいばか", "きょだいなはか"),
    ("きょだいぼ", "きょだいなはか"),
    ("給料平均", "きゅうりょう、へいきん"),
    ("きゅうりょうへいきん", "きゅうりょう、へいきん"),
)
_WA_YAKU_KANJI_RE = re.compile(r"は約(?=[0-9０-９一二三四五六七八九十百千万億])")
_NUMERIC_RENDAKU_SUBS: tuple[tuple[re.Pattern, str], ...] = (
    # Protect irregular Japanese rendaku on money/unit counters that Style-Bert-VITS2 slurs at fast speed
    # (e.g. `10万8千円` -> `10万はっせんえん`), while NEVER breaking comma/decimal numbers (`1,800円`, `3.600円`).
    (re.compile(r"(?<![0-9０-９,，.．])8千円"), "はっせんえん"),
    (re.compile(r"(?<![0-9０-９,，.．])3千円"), "さんぜんえん"),
    (re.compile(r"(?<![0-9０-９,，.．])1千円"), "いっせんえん"),
    (re.compile(r"(?<![0-9０-９,，.．])800円"), "はっぴゃくえん"),
    (re.compile(r"(?<![0-9０-９,，.．])600円"), "ろっぴゃくえん"),
    (re.compile(r"(?<![0-9０-９,，.．])300円"), "さんびゃくえん"),
)
_OPEN_BRACKETS = frozenset("「『（(")
_CLOSE_BRACKETS = frozenset("」』）)")
_TERM_PUNCT = frozenset("。！？!?")


_QUOTE_PAIRS = {"「": "」", "『": "』"}


def _unwrap_outer_dialogue_quote(s: str) -> str:
    """If the entire segment is enclosed by one outer pair of silent Japanese quotes (`「…。」`),
    unwrap the outer quotes so multi-sentence dialogue lines like `「なんだ急に。茶葉くらいしか出せんぞ」`
    split cleanly into atomic sentences for Style-Bert-VITS2 instead of triggering BERT attention stutters."""
    t = (s or "").strip()
    while len(t) >= 3 and t[0] in _QUOTE_PAIRS and t[-1] == _QUOTE_PAIRS[t[0]]:
        open_q, close_q = t[0], t[-1]
        depth = 0
        closed_early = False
        for i, ch in enumerate(t):
            if ch == open_q:
                depth += 1
            elif ch == close_q:
                depth -= 1
                if depth == 0 and i < len(t) - 1:
                    closed_early = True
                    break
        if not closed_early and depth == 0:
            t = t[1:-1].strip()
        else:
            break
    return t


def _split_depth0_sentences(s: str) -> list[str]:
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    n = len(s)
    for i, ch in enumerate(s):
        buf.append(ch)
        if ch in _OPEN_BRACKETS:
            depth += 1
        elif ch in _CLOSE_BRACKETS:
            depth = max(0, depth - 1)
        elif ch in _TERM_PUNCT and depth == 0:
            j = i + 1
            while j < n and s[j].isspace():
                j += 1
            if j < n and s[j] not in _TERM_PUNCT and s[j] not in _CLOSE_BRACKETS:
                seg = "".join(buf).strip()
                if seg:
                    parts.append(seg)
                buf = []
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _split_aivis_sentences(text: str) -> list[str]:
    """Split multi-sentence narration & outer-quoted dialogue into atomic single sentences for Style-Bert-VITS2.
    Preserves mid-sentence embedded quotes (`母は「わかった。もういいよ」と言った。`) intact as 1 unit while
    splitting full-line quoted dialogue (`「なんだ急に。茶葉くらいしか出せんぞ」` -> `['なんだ急に。', '茶葉くらいしか出せんぞ']`)
    so AivisSpeech never stutters on multi-sentence dialogue lines."""
    s = (text or "").strip()
    if not s:
        return []
    unwrapped = _unwrap_outer_dialogue_quote(s)
    raw_parts = _split_depth0_sentences(unwrapped)
    parts: list[str] = []
    for p in raw_parts:
        inner = _unwrap_outer_dialogue_quote(p)
        sub = _split_depth0_sentences(inner) if inner != p else [p]
        if len(sub) >= 2 and all(len(x) >= 4 for x in sub):
            parts.extend(sub)
        else:
            parts.append(p)
    if len(parts) >= 2 and all(len(p) >= 4 for p in parts):
        return parts
    return [unwrapped if (unwrapped and unwrapped != s) else s]
_WA_YAKU_KANA_UNIT = (
    r"(?:じゅう|じゅっ|じっ|ひゃく|ひゃっ|びゃく|びゃっ|ぴゃく|ぴゃっ|せん|ぜん|まん|おく|ちょう|てん"
    r"|ねん|かげつ|にち|じかん|ふん|ぷん|びょう|にん|ばい|わり|ぱーせんと|めーとる|きろ|せんち|みり|ぐらむ|とん|えん|ど|かい|ほん|ぼん|ぽん|まい|こ|ひき|とう|だい|けん|せき"
    r"|パーセント|メートル|キロ)"
)
_WA_YAKU_KANA_RE = re.compile(
    r"([ぁ-んァ-ヴー])(?<!いち)はやく(?="
    r"[0-9０-９一二三四五六七八九十百千万億]"
    r"|(?:ひゃく|ひゃっ|びゃく|びゃっ|ぴゃく|ぴゃっ|まん|おく|ちょう)"
    r"|(?:ぜろ|れい)てん"
    r"|(?:じゅう|じゅっ|じっ)(?:いち|いっ|に|さん|よん|ご|ろく|ろっ|なな|しち|はち|はっ|きゅう|" + _WA_YAKU_KANA_UNIT + r")"
    + r"|(?!にほん)(?:いち|いっ|に|さん|よん|ご|ろく|ろっ|なな|しち|はち|はっ|きゅう|せん|ぜん|すう)" + _WA_YAKU_KANA_UNIT
    + r")"
)
from .jp_wrap import INLINE_RUBY_RE as _RUBY_INLINE_RE, reading_starts_with_number as _reading_starts_with_number
_SHORT_GEO_BOUNDARY_KEYS = frozenset({
    "下野", "関中", "南越", "大坂", "武関", "霊渠", "鉅鹿", "咸陽", "清国", "草履", "手記", "退位",
    "与力", "通詞", "急逝", "勅許", "駕籠", "柄袋", "下賜", "上表", "恭順", "硝煙", "離反", "渡河",
    "刑場", "猶予", "大鯰", "鯰絵", "弘化", "明暦", "享保", "宝永", "嘉永", "浦賀",
    "大館", "剥製", "河童", "如月", "片足", "最恐", "怪異", "縁側",
})
_WAVE_RANGE_RE = re.compile(
    r"([0-9０-９]+)[〜～]([0-9０-９]+)(年間|日間|時間|か月|ヶ月|ヵ月|月|日|年|時|分|秒|人|万人|万|億|歳|度|回|倍|割|％|%)"
)
_RARE_READING_MAP = dict(REKISHI_AIVIS_RARE_READINGS)
_DIGIT_LEAD_KEYS = [k for k, _ in REKISHI_AIVIS_RARE_READINGS if k and (k[0].isdigit() or "０" <= k[0] <= "９")]
_BOUNDARY_GUARD_KEYS = [
    k for k, _ in REKISHI_AIVIS_RARE_READINGS
    if k not in _DIGIT_LEAD_KEYS and (k in _SHORT_GEO_BOUNDARY_KEYS or (len(k) <= 2 and k in _EXTERNAL_TTS_READINGS))
]
_BOUNDARY_GUARD_SET = frozenset(_BOUNDARY_GUARD_KEYS)
_LONG_NON_DIGIT_KEYS = [
    k for k, _ in REKISHI_AIVIS_RARE_READINGS
    if k not in _BOUNDARY_GUARD_SET and k not in _DIGIT_LEAD_KEYS
]
_RARE_LONG_PAT = re.compile("|".join(re.escape(k) for k in _LONG_NON_DIGIT_KEYS))
_RARE_DIGIT_PAT = re.compile(
    r"(?<![0-9０-９,，.．])(?:" + "|".join(re.escape(k) for k in _DIGIT_LEAD_KEYS) + r")"
) if _DIGIT_LEAD_KEYS else None
_RARE_BOUNDARY_PAT = re.compile(
    r"(?<![一-龥々ヶヵ])(?:"
    + "|".join(re.escape(k) for k in _BOUNDARY_GUARD_KEYS)
    + r")(?![一-龥々ヶヵ])"
)


def sanitize_spoken_ja(text: str, source_line: str = "") -> str:
    """Protect Japanese TTS input against proven catastrophic homophone & particle-boundary misreadings."""
    out = (text or "").strip()
    if not out:
        return out
    out = _WAVE_RANGE_RE.sub(r"\1\3から\2\3", out)
    for pat_nr, rep_nr in _NUMERIC_RENDAKU_SUBS:
        out = pat_nr.sub(rep_nr, out)
    for bad, safe in UNIVERSAL_TTS_SAFE_REPLACEMENTS:
        if bad in out:
            out = out.replace(bad, safe)
    out = _WA_YAKU_KANJI_RE.sub("は、やく", out)
    # When source_line is known and lacks "は約"/"は、約", never rewrite ordinary 早く/速く adverbs in pure-kana say
    if not source_line or "は約" in source_line or "は、約" in source_line:
        out = _WA_YAKU_KANA_RE.sub(r"\1は、やく", out)
    return out


def _apply_ruby_readings(line: str, ruby_markup: str, fallback_say: str = "") -> str:
    """Apply explicit verified `漢字[よみ]` / `{語句|よみ}` readings linearly onto `line` for AivisSpeech.

    Linear single-pass token reconstruction handles mixed kanji+kana counters (e.g. `三か月[さんかげつ]`),
    preserves preceding numbers/dates (`260年続[つづ]いた`, `60万の大軍[たいぐん]`) and 100% of Japanese
    particles (`は/が/を/に/で/の/と`), and avoids substring/homograph corruption.
    """
    if not ruby_markup or ("[" not in ruby_markup and "{" not in ruby_markup):
        return line
    raw = ruby_markup.replace("\n", "").strip()
    clean_line = line.replace("\n", "").strip()
    plain_parts: list[str] = []
    spoken_parts: list[str] = []
    pos = 0
    for m in _RUBY_INLINE_RE.finditer(raw):
        if m.start() > pos:
            seg = raw[pos:m.start()]
            plain_parts.append(seg)
            spoken_parts.append(seg)
        if m.group(1) is not None:
            base, rd = m.group(1), m.group(2).strip()
            plain_parts.append(base)
            spoken_parts.append(rd or base)
        elif m.group(3) is not None:
            base, rd = m.group(3), m.group(4).strip()
            plain_parts.append(base)
            spoken_parts.append(rd or base)
        elif m.group(5) is not None:
            num_s, unit_s, kanji_s, rd = m.group(5), m.group(6) or "", m.group(7), m.group(8).strip()
            prefix = num_s + unit_s
            plain_parts.append(prefix + kanji_s)
            if _reading_starts_with_number(num_s, rd, unit=unit_s):
                spoken_parts.append(rd or (prefix + kanji_s))
            else:
                spoken_parts.append(prefix + (rd or kanji_s))
        elif m.group(9) is not None:
            base, rd = m.group(9), m.group(10).strip()
            plain_parts.append(base)
            spoken_parts.append(rd or base)
        else:
            base, rd = m.group(11), m.group(12).strip()
            plain_parts.append(base)
            spoken_parts.append(rd or base)
        pos = m.end()
    if pos < len(raw):
        tail = raw[pos:]
        plain_parts.append(tail)
        spoken_parts.append(tail)
    reconstructed = "".join(plain_parts)
    norm_pct = lambda s: re.sub(r"([0-9０-９])パーセント", r"\g<1>％", s)
    if reconstructed == clean_line or norm_pct(reconstructed) == norm_pct(clean_line):
        return "".join(spoken_parts)
    # Never run unsafe global str.replace() on mismatched ruby_markup (corrupts homographs & dates);
    # prefer explicit verified fallback_say when provided, else leave line intact for boundary-safe rare-reading pass.
    if fallback_say and fallback_say.strip():
        return fallback_say.strip()
    return line


def _apply_reading_map(text: str, reading_map: dict[str, str] | None) -> str:
    """Apply explicit story-level `tts_reading_map` overrides (longest key first, digit-boundary safe)
    across BOTH AivisSpeech and VOICEVOX lines (including 1-char keys & symbols like `鍵`/`🌙`)."""
    out = text or ""
    if not out or not isinstance(reading_map, dict) or not reading_map:
        return out
    for k_rm, v_rm in sorted(
        ((str(k).strip(), str(v).strip()) for k, v in reading_map.items() if str(k).strip() and str(v).strip()),
        key=lambda kv: len(kv[0]),
        reverse=True,
    ):
        if k_rm[0].isdigit() or "０" <= k_rm[0] <= "９":
            out = re.sub(r"(?<![0-9０-９,，.．])" + re.escape(k_rm), v_rm, out)
        else:
            out = out.replace(k_rm, v_rm)
    return out


def _rekishi_aivis_spoken(line: str, fallback_say: str = "", ruby_markup: str = "",
                          reading_map: dict[str, str] | None = None) -> str:
    """Prepare natural Japanese Kanji+Kana text for AivisSpeech Style-Bert-VITS2 (DeBERTa).

    NEVER expand visual furigana tags (`漢字[よみ]`) into all-hiragana: all-hiragana destroys DeBERTa's
    Kanji word boundaries and causes particle confusion (`反対派` -> `はんたいわ`), consonant collapse,
    and slurred compounds. Keep 95%+ natural Kanji+Kana and substitute ONLY verified rare/historical
    readings via `REKISHI_AIVIS_RARE_READINGS`, `data/tts_user_dict.json`, and story `tts_reading_map`.
    """
    text = (line or "").strip()
    if not text:
        return sanitize_spoken_ja(fallback_say)
    # Strip outer Japanese quote brackets & leading ellipses (`「……ご飯、足りる？」` -> `ご飯、足りる？`)
    # so Style-Bert-VITS2 never garbles leading ellipses into nasal groans (`んおえも` / `ごーはん`).
    text = re.sub(r"^[「『（【\s]*[…‥・\.]+", "", text)
    text = re.sub(r"[「『][…‥・\.]+", "", text)
    text = text.strip("「」『』 ")
    # Expand generalized wave-dash numeric ranges (`4〜6月` -> `4月から6月`, `10〜20分` -> `10分から20分`)
    text = _WAVE_RANGE_RE.sub(r"\1\3から\2\3", text)
    # Apply explicit story-level `tts_reading_map` overrides first (longest key first, digit-boundary safe)
    text = _apply_reading_map(text, reading_map)
    # Single-pass rare-reading substitution with digit lookbehind & kanji boundary guards
    text = _RARE_LONG_PAT.sub(lambda m: _RARE_READING_MAP[m.group(0)], text)
    if _RARE_DIGIT_PAT is not None:
        text = _RARE_DIGIT_PAT.sub(lambda m: _RARE_READING_MAP[m.group(0)], text)
    text = _RARE_BOUNDARY_PAT.sub(lambda m: _RARE_READING_MAP[m.group(0)], text)
    return sanitize_spoken_ja(text, source_line=line)


def resolve_koshitsu_role_voice(role: str, speakers_cache=None) -> tuple[str, str]:
    r = (role or "").strip()
    if is_voicevox_choice(r):
        return parse_voicevox_voice(r)
    rl = r.lower()
    if not r or r.upper() == "A" or rl in ("husband", "male", "narrator", "夫", "男"):
        return SPEAKER, STYLE
    if rl in ("wife", "female", "woman", "妻", "女"):
        if speakers_cache:
            avail = {sp.get("name") for sp in speakers_cache if isinstance(sp, dict)}
            for cname, cstyle in (("No.7", "アナウンス"), ("四国めたん", "ノーマル"), ("冥鳴ひまり", "ノーマル")):
                if cname in avail:
                    return cname, cstyle
            return SPEAKER, STYLE
        return "No.7", "アナウンス"
    if r.upper() in ("B", "2", "ELDER", "RIVAL"):
        if speakers_cache:
            avail = {sp.get("name") for sp in speakers_cache if isinstance(sp, dict)}
            for cand_name, cand_style in KOSHITSU_BARITONE_B_CANDIDATES:
                if cand_name in avail:
                    return cand_name, cand_style
            return SPEAKER, STYLE
        return KOSHITSU_BARITONE_B_CANDIDATES[0]
    if "/" in r:
        sp, _, st = r.partition("/")
        return sp.strip() or SPEAKER, st.strip() or STYLE
    return r, STYLE


def is_aivis_choice(choice: str = "") -> bool:
    return isinstance(choice, str) and choice.strip().lower().startswith("aivis")


def parse_aivis_voice(choice: str = "") -> tuple[str, str]:
    """Parse 'aivis', 'aivis:まお', or 'aivis:まお/おちつき' -> (speaker_name, style_name)."""
    raw = (choice or "").strip()
    after = raw.partition(":")[2].strip() if ":" in raw else ""
    if not after:
        return "まお", "おちつき"
    if "/" in after:
        sp, _, st = after.partition("/")
        return sp.strip() or "まお", st.strip() or "ノーマル"
    return after, "ノーマル"


ROLE_FEMALE_LEAD = ("イッチ", "スレ主", "投稿者", "主", "嫁", "妹", "妻", "娘", "私")
ROLE_FEMALE_SHARP = ("義母", "姑", "トメ", "兄嫁", "義姉", "義妹", "姉", "母", "ママ友")
ROLE_MALE_REL = ("兄", "長男", "夫", "旦那", "義父", "弟", "父", "上司", "社長")
ROLE_CROWD = ("スレ民", "名無し", "名無しさん", "住民", "コメント")


def role_voice(who: str = "") -> tuple[str, str]:
    """Distinct Japanese VOICEVOX voices per speaker role on Channel 12 ('2ch')."""
    w = (who or "").strip()
    if not w:
        return SPEAKER, STYLE
    if any(k in w for k in ROLE_FEMALE_SHARP):
        return "四国めたん", "ツンツン"
    if any(k in w for k in ROLE_MALE_REL):
        return "玄野武宏", "ノーマル"
    if any(k in w for k in ROLE_CROWD):
        return "剣崎雌雄", "ノーマル"
    if any(k in w for k in ROLE_FEMALE_LEAD):
        return "No.7", "アナウンス"
    return "冥鳴ひまり", "ノーマル"


def is_voicevox_choice(choice: str = "") -> bool:
    return isinstance(choice, str) and choice.strip().lower().startswith("voicevox:")


def parse_voicevox_voice(choice: str = "") -> tuple[str, str]:
    """Parse 'voicevox:No.7/アナウンス' or 'voicevox:No.7' -> (speaker_name, style_name)."""
    raw = (choice or "").strip()
    after = raw.partition(":")[2].strip() if ":" in raw else raw
    if not after:
        return SPEAKER, STYLE
    if "/" in after:
        sp, _, st = after.partition("/")
        return sp.strip() or SPEAKER, st.strip() or STYLE
    return after, STYLE


def voice_name(choice=""):
    """(name, style) of the voice: 青山龍星/ノーマル by default, or explicit AivisSpeech / VOICEVOX speaker."""
    if is_aivis_choice(choice):
        return parse_aivis_voice(choice)
    if is_voicevox_choice(choice):
        return parse_voicevox_voice(choice)
    return SPEAKER, STYLE


def voice_credit(choice="", others=(), beats=(), multi_voice=False):
    """The credit VOICEVOX / AivisSpeech asks for, on screen and in credits.txt (supports mixed Aivis+VOICEVOX casts)."""
    names = []
    aivis_names = []
    for one in (choice, *others):
        if is_aivis_choice(one):
            an = parse_aivis_voice(one)[0]
            if an not in aivis_names:
                aivis_names.append(an)
            continue
        if one or not any(is_aivis_choice(x) for x in (choice, *others)):
            name = voice_name(one)[0]
            if name not in names:
                names.append(name)
    if beats:
        for beat in beats:
            for r_tok in getattr(beat, "voice_roles", ()) or ():
                if not r_tok:
                    continue
                if is_aivis_choice(r_tok):
                    an = parse_aivis_voice(r_tok)[0]
                    if an not in aivis_names:
                        aivis_names.append(an)
                else:
                    rname = resolve_koshitsu_role_voice(r_tok)[0]
                    if rname not in names:
                        names.append(rname)
    if multi_voice and beats:
        for beat in beats:
            for idx in range(len(beat.lines)):
                info = beat.posts[idx] if getattr(beat, "posts", ()) and idx < len(beat.posts) else None
                rname = role_voice(info[0] if info else "")[0]
                if rname not in names:
                    names.append(rname)
    parts = [f"VOICEVOX:{name}" for name in names] + [f"AivisSpeech:{name}" for name in aivis_names]
    return "、".join(parts)


def speaker_id_for(name: str, wanted: str, speakers_cache=None) -> int:
    speakers = speakers_cache if speakers_cache is not None else json.loads(request("/speakers"))
    found = next((style["id"] for speaker in speakers if speaker["name"] == name
                  for style in speaker["styles"] if style["name"] == wanted), None)
    if found is None:
        found = next((speaker["styles"][0]["id"] for speaker in speakers if speaker["name"] == name and speaker.get("styles")), None)
    if found is None:
        available = ", ".join(f"{speaker['name']}/{style['name']}" for speaker in speakers for style in speaker["styles"])
        raise RuntimeError(f"VOICEVOX voice {name}/{wanted} not found in this engine. Available: {available}")
    return found


def speaker_id(choice=""):
    """The engine's id of the one voice (`voice_name`: `choice` is not read)."""
    name, wanted = voice_name(choice)
    return speaker_id_for(name, wanted)


SOURCE_LOUDNESS = -17   # LUFS: a line of the source's own sound stands as loud as the voice (about -16 before the mix)


def source_sound(path, rate):
    """The sound of a file of the repository (a clip the owner's source video gave: its hook, a line of its
    dialogue), mono 16-bit at the voice's rate and brought to the voice's loudness, as raw frames. The ghost-story
    channel (owner, 30/11/2026: "lấy giọng của họ luôn đc ko"): the line is heard in the source's own voice."""
    file = Path(__file__).resolve().parent.parent / path
    if not file.is_file():
        raise FileNotFoundError(f"sound of a line not found: {path}")
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(file), "-vn",
                           "-af", f"loudnorm=I={SOURCE_LOUDNESS}:TP=-1.5:LRA=11,aresample={rate}",
                           "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"],
                          check=True, capture_output=True).stdout


def fallback_spoken_times(text, query, duration):
    """Mora-and-pause-aware character timestamps when quotes/say cause `spoken_times` stretch counts to differ."""
    from .render import reading_weight
    phrases = query.get("accent_phrases") or []
    mora_spans = []
    clock = query.get("prePhonemeLength") or 0.0
    pause_scale = query.get("pauseLengthScale") or 1.0
    for idx, phr in enumerate(phrases):
        for m in phr.get("moras") or ():
            ml = (m.get("consonant_length") or 0.0) + (m.get("vowel_length") or 0.0)
            mora_spans.append((clock, clock + ml))
            clock += ml
        pm = phr.get("pause_mora")
        if pm and idx < len(phrases) - 1:
            clock += (pm.get("vowel_length") or 0.0) * pause_scale
    total = clock + (query.get("postPhonemeLength") or 0.0)
    if not mora_spans or total <= 0 or duration <= 0:
        return None
    scale = duration / total
    mora_spans = [(a * scale, b * scale) for a, b in mora_spans]
    weights = [0.0 if ch in PAUSES else max(0.0, reading_weight(ch)) for ch in text]
    w_sum = sum(weights)
    if w_sum <= 0:
        return None
    n_m = len(mora_spans)

    def time_at_mora(pos: float, is_end: bool) -> float:
        pos = max(0.0, min(float(n_m), pos))
        if pos >= n_m:
            return mora_spans[-1][1]
        idx = int(pos)
        frac = pos - idx
        if frac <= 1e-6 and idx > 0 and is_end:
            return mora_spans[idx - 1][1]
        a, b = mora_spans[idx]
        return a + (b - a) * frac

    times = []
    acc = 0.0
    last_t = mora_spans[0][0]
    for w in weights:
        if w <= 0:
            times.append((last_t, last_t))
        else:
            m0 = (acc / w_sum) * n_m
            acc += w
            m1 = (acc / w_sum) * n_m
            t0 = max(last_t, time_at_mora(m0, False))
            t1 = max(t0, time_at_mora(m1, True))
            times.append((t0, t1))
            last_t = t1
    return times


def _smooth_pcm_edges(raw_pcm: bytes, rate: int, fade_in_ms: float = 12.0, fade_out_ms: float = 24.0) -> bytes:
    """Remove DC offset and apply half-cosine fade-in/out at BOTH buffer edges AND active voiced onset/tail
    (> -48 dBFS), eliminating inter-sentence and Style-Bert-VITS2 trailing-padding click/pop transients."""
    n_samples = len(raw_pcm) // 2
    if n_samples < 64 or rate <= 0:
        return raw_pcm
    import array
    import math
    samples = array.array("h")
    samples.frombytes(raw_pcm[: n_samples * 2])
    # Remove mild DC bias only on real bipolar AC audio waveforms (never distort synthetic unipolar test pulses)
    s_min, s_max = min(samples), max(samples)
    if s_min < -64 and s_max > 64:
        mean_val = sum(samples) / n_samples
        if 12.0 < abs(mean_val) < 1500.0:
            dc = int(round(mean_val))
            for idx in range(n_samples):
                v = samples[idx] - dc
                samples[idx] = -32767 if v < -32767 else (32767 if v > 32767 else v)

    fi = min(n_samples // 4, max(1, int(round(rate * fade_in_ms / 1000.0))))
    fo = min(n_samples // 3, max(1, int(round(rate * fade_out_ms / 1000.0))))
    for i in range(fi):
        g = 0.5 * (1.0 - math.cos(math.pi * i / fi))
        samples[i] = int(round(samples[i] * g))
    for k in range(fo):
        idx = n_samples - 1 - k
        g = 0.5 * (1.0 - math.cos(math.pi * k / fo))
        samples[idx] = int(round(samples[idx] * g))

    # Voiced-tail click guard: if speech ends abruptly inside trailing silence padding (> 12ms before buffer end),
    # taper the final 16ms of active voiced energy smoothly into zero so truncated neural tails never click.
    voiced_thr = 140  # ~ -47 dBFS
    last_voiced = n_samples - 1
    while last_voiced > fo and abs(samples[last_voiced]) < voiced_thr:
        last_voiced -= 1
    tail_pad = (n_samples - 1) - last_voiced
    if tail_pad > int(rate * 0.012) and last_voiced > fi + 64:
        t_fade = min(last_voiced - fi, max(1, int(round(rate * 0.016))))
        for k in range(t_fade):
            idx = last_voiced - k
            g = 0.5 * (1.0 - math.cos(math.pi * k / t_fade))
            samples[idx] = int(round(samples[idx] * g))
    return samples.tobytes()


def _chapter_chime_pcm(seconds: float, rate: int) -> bytes:
    """Soft, refined documentary harmonic chime (-30 dBFS crystal/temple overtone, 0% bass thud) for 1.7s Chapter Cards."""
    import array
    import math

    frames = max(0, round(rate * seconds))
    if frames <= 0:
        return b""
    buf = array.array("h", [0] * frames)
    attack = max(1, round(rate * 0.038))
    tail_fade = max(1, round(rate * 0.16))
    for i in range(frames):
        t = i / rate
        env = math.exp(-2.45 * t)
        if i < attack:
            env *= 0.5 * (1.0 - math.cos(math.pi * i / attack))
        if i > frames - tail_fade:
            env *= max(0.0, (frames - i) / tail_fade)
        # Warm C5 (528 Hz) + G5 (792 Hz) + soft C6 (1056 Hz) documentary bell harmonic
        sig = (
            0.62 * math.sin(2.0 * math.pi * 528.0 * t)
            + 0.26 * math.sin(2.0 * math.pi * 792.0 * t) * math.exp(-1.2 * t)
            + 0.12 * math.sin(2.0 * math.pi * 1056.0 * t) * math.exp(-2.8 * t)
        )
        val = int(round(32767.0 * 0.032 * env * sig))
        buf[i] = max(-32767, min(32767, val))
    return buf.tobytes()


def _tts_cache_dir() -> Path | None:
    if request is not _DEFAULT_REQUEST or os.environ.get("NEWS_TTS_CACHE", "1") == "0":
        return None
    raw = os.environ.get("NEWS_TTS_CACHE_DIR") or str(Path.home() / ".cache" / "news-tts")
    p = Path(raw)
    try:
        p.mkdir(parents=True, exist_ok=True)
        return p
    except Exception:
        return None


def _tts_cache_key(engine_tag: str, speaker: int, spoken: str, params_sig: dict, dict_tag: str) -> str:
    blob = json.dumps(
        {"v": "8.3.1", "e": engine_tag, "sp": speaker, "t": spoken, "p": params_sig, "d": dict_tag},
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:32]


def narration(beats, destination: Path, speed, line_pause=0.0, scene_pause=0.0, exact=False, speaker_choice="",
              warm=False, multi_voice=False, punchlines=(), chapter_leads=(), line_rubies=(),
              reading_map=None, separate_chime: bool = False, serious_punch: bool = True):
    """The voice of every line, one after the other, with `line_pause` seconds of silence after each line (a quote
    also gets one before it and a longer one after it) and `scene_pause` more at the end of each scene.
    `exact` ("fx": text): a caption starts when the voice reaches it, not at its share of the characters.
    `warm` ("neon" style): slightly deeper, calmer late-night baritone warmth (`pitchScale=-0.015`).
    `multi_voice` ("2ch" style): distinct male/female VOICEVOX voices per character `who`.
    Cinema v8.0: imports unified Japanese user_dict via `/import_user_dict`, locks AivisSpeech `pitchScale=0.0`
    + native `tempoDynamicsScale`, caches synthesized lines by SHA-256, and synthesizes misses across 2 workers."""
    global _ACTIVE_BASE_URL
    prev_base = _ACTIVE_BASE_URL
    prev_thread_base = getattr(_THREAD_BASE_URL, "url", None)
    use_aivis = is_aivis_choice(speaker_choice)
    default_vv_base = os.environ.get("VOICEVOX_URL") or VOICEVOX
    aivis_base_url = os.environ.get("AIVIS_URL") or AIVIS
    aivis_checked: bool | None = None

    def _ensure_aivis_reachable() -> bool:
        nonlocal aivis_checked
        if aivis_checked is not None:
            return aivis_checked
        try:
            with urlopen(Request(aivis_base_url + "/version"), timeout=2.5):
                aivis_checked = True
        except Exception:
            aivis_checked = False
        return aivis_checked

    if use_aivis:
        if _ensure_aivis_reachable():
            _ACTIVE_BASE_URL = aivis_base_url
            _THREAD_BASE_URL.url = aivis_base_url
        elif os.environ.get("ALLOW_AIVIS_FALLBACK") == "1":
            print(f"warning: AivisSpeech unavailable at {aivis_base_url}; falling back to VOICEVOX", flush=True)
            use_aivis = False
            speaker_choice = ""
            _ACTIVE_BASE_URL = default_vv_base
            _THREAD_BASE_URL.url = default_vv_base
        else:
            raise RuntimeError(
                f"AivisSpeech requested ({speaker_choice!r}) but unavailable at {aivis_base_url} "
                f"(silent male VOICEVOX fallback is disabled)"
            )

    ids = {}
    aivis_ids = {}
    speakers_list = None
    aivis_speakers_list = None

    def line_voice_target(beat, index: int) -> tuple[int, bool, str]:
        """Return `(speaker_id, is_aivis_line, base_url)` allowing mixed 2-character dialogue (e.g. K13 husband+wife)."""
        global _ACTIVE_BASE_URL
        nonlocal speakers_list, aivis_speakers_list
        v_roles = getattr(beat, "voice_roles", ()) or ()
        role_tok = v_roles[index].strip() if index < len(v_roles) and isinstance(v_roles[index], str) else ""
        if role_tok and is_aivis_choice(role_tok) and not multi_voice:
            prev_u = _ACTIVE_BASE_URL
            prev_tu = getattr(_THREAD_BASE_URL, "url", None)
            try:
                if not _ensure_aivis_reachable():
                    raise RuntimeError("AivisSpeech unreachable")
                _ACTIVE_BASE_URL = aivis_base_url
                _THREAD_BASE_URL.url = aivis_base_url
                if aivis_speakers_list is None:
                    aivis_speakers_list = json.loads(request("/speakers"))
                sp_n, st_n = parse_aivis_voice(role_tok)
                akey = (sp_n, st_n)
                if akey not in aivis_ids:
                    aivis_ids[akey] = speaker_id_for(sp_n, st_n, aivis_speakers_list)
                return aivis_ids[akey], True, aivis_base_url
            except Exception as exc:
                _ACTIVE_BASE_URL = prev_u
                _THREAD_BASE_URL.url = prev_tu
                if os.environ.get("ALLOW_AIVIS_FALLBACK") == "1":
                    role_tok = "wife"
                else:
                    raise RuntimeError(
                        f"AivisSpeech per-line voice_role ({role_tok!r}) unavailable at {aivis_base_url}"
                    ) from exc
            finally:
                _ACTIVE_BASE_URL = prev_u
                _THREAD_BASE_URL.url = prev_tu
        if role_tok and not multi_voice:
            _ACTIVE_BASE_URL = default_vv_base
            _THREAD_BASE_URL.url = default_vv_base
            if speakers_list is None:
                speakers_list = json.loads(request("/speakers"))
            v_key = resolve_koshitsu_role_voice(role_tok, speakers_list)
            if v_key not in ids:
                ids[v_key] = speaker_id_for(v_key[0], v_key[1], speakers_list)
            return ids[v_key], False, default_vv_base
        if not multi_voice:
            active_u = aivis_base_url if use_aivis else default_vv_base
            _ACTIVE_BASE_URL = active_u
            _THREAD_BASE_URL.url = active_u
            if "default" not in ids:
                if use_aivis:
                    sp_n, st_n = parse_aivis_voice(speaker_choice)
                    if aivis_speakers_list is None:
                        aivis_speakers_list = json.loads(request("/speakers"))
                    ids["default"] = speaker_id_for(sp_n, st_n, aivis_speakers_list)
                else:
                    ids["default"] = speaker_id(speaker_choice)
            return ids["default"], use_aivis, active_u
        _ACTIVE_BASE_URL = default_vv_base
        _THREAD_BASE_URL.url = default_vv_base
        info = beat.posts[index] if getattr(beat, "posts", ()) and index < len(beat.posts) else None
        v_key = role_voice(info[0] if info else "")
        if v_key not in ids:
            if speakers_list is None:
                speakers_list = json.loads(request("/speakers"))
            ids[v_key] = speaker_id_for(v_key[0], v_key[1], speakers_list)
        return ids[v_key], False, default_vv_base

    is_rekishi_doc = len(chapter_leads) > 0
    captions = []
    intervals = []
    position = 0.0
    rate = 24000
    cache_dir = _tts_cache_dir()
    dict_tag = hashlib.sha256(
        json.dumps(
            {"ext": _EXTERNAL_TTS_READINGS, "rm": reading_map if isinstance(reading_map, dict) else {}},
            sort_keys=True,
            ensure_ascii=False,
        ).encode("utf-8")
    ).hexdigest()[:12]

    # Phase 1: Resolve all line voice targets, spoken texts, and acoustic query overrides up front
    # so we can sync `/import_user_dict` once per active engine and synthesize cache misses across 2 workers!
    planned: list[list[dict]] = []
    engines_to_sync: set[str] = set()
    try:
        for b_idx, beat in enumerate(beats):
            b_punch = punchlines[b_idx] if b_idx < len(punchlines) else ()
            b_rubies = line_rubies[b_idx] if b_idx < len(line_rubies) else ()
            beat_jobs: list[dict] = []
            for index, line in enumerate(beat.lines):
                speaker, line_is_aivis, line_base_url = line_voice_target(beat, index)
                is_punch_line = index < len(b_punch) and bool(b_punch[index])
                chunks = caption_chunks(line)
                sound = beat.sounds[index] if index < len(beat.sounds) else ""
                job: dict = {
                    "b_idx": b_idx, "index": index, "line": line, "chunks": chunks,
                    "sound": sound, "speaker": speaker, "line_is_aivis": line_is_aivis,
                    "base_url": line_base_url, "is_punch_line": is_punch_line,
                }
                if not sound:
                    engines_to_sync.add(line_base_url)
                    ruby_mk = b_rubies[index] if index < len(b_rubies) else ""
                    if line_is_aivis:
                        raw_say = beat.say[index] if beat.say and index < len(beat.say) else ""
                        spoken = _rekishi_aivis_spoken(line, raw_say, ruby_markup=ruby_mk, reading_map=reading_map)
                    else:
                        raw_vv = beat.say[index] if (beat.say and index < len(beat.say) and beat.say[index]) else line
                        spoken = sanitize_spoken_ja(_apply_reading_map(raw_vv, reading_map), source_line=line)
                    if is_rekishi_doc:
                        q_spd = max(1.00, speed * 0.98) if index in beat.quotes else speed
                        q_ovr = dict(
                            speedScale=q_spd, pitchScale=0.0, intonationScale=1.0,
                            tempoDynamicsScale=0.94,
                            prePhonemeLength=0.08, postPhonemeLength=0.14,
                            pauseLengthScale=0.96, outputSamplingRate=rate, outputStereo=False,
                        )
                    elif line_is_aivis:
                        # Cinema v8.0: LOCK pitchScale=0.0 across ALL Style-Bert-VITS2 speakers (zero PyWorld vocoder
                        # distortion!) and express dynamics natively via `tempoDynamicsScale` (0.88..1.24).
                        v_roles_ln = getattr(beat, "voice_roles", ()) or ()
                        r_tok_ln = v_roles_ln[index] if index < len(v_roles_ln) else ""
                        sp_aivis, _ = parse_aivis_voice(r_tok_ln if is_aivis_choice(r_tok_ln) else speaker_choice)
                        if sp_aivis == "まお":
                            base_spd = min(1.12, speed)
                        elif sp_aivis == "fumifumi":
                            base_spd = min(1.20, speed * 1.05)
                        elif sp_aivis == "morioki":
                            base_spd = min(1.20, speed * 1.06)
                        elif sp_aivis == "凛音エル":
                            base_spd = min(1.16, speed)
                        elif sp_aivis == "Shinjou Tomoharu":
                            base_spd = min(1.26, speed * 1.06)
                        elif sp_aivis == "阿井田 茂":
                            base_spd = min(1.24, speed * 1.04)
                        else:
                            base_spd = min(1.18, speed)
                        q_spd = max(0.98, base_spd * 0.96) if (index in beat.quotes or is_punch_line) else base_spd
                        aivis_pitch = 0.0
                        aivis_pause = 0.78 if sp_aivis in ("まお", "Shinjou Tomoharu") else (0.85 if sp_aivis == "凛音エル" else 0.84)
                        td_scale = 0.96 if index in beat.quotes else (1.06 if is_punch_line else 1.00)
                        q_ovr = dict(
                            speedScale=q_spd, pitchScale=aivis_pitch, intonationScale=1.0,
                            tempoDynamicsScale=td_scale,
                            prePhonemeLength=0.07, postPhonemeLength=0.11,
                            pauseLengthScale=aivis_pause, outputSamplingRate=rate, outputStereo=False,
                        )
                    elif warm:
                        v_roles_ln = getattr(beat, "voice_roles", ()) or ()
                        r_tok_ln = v_roles_ln[index].strip() if index < len(v_roles_ln) and isinstance(v_roles_ln[index], str) else ""
                        eff_vv_name = resolve_koshitsu_role_voice(r_tok_ln)[0] if r_tok_ln else voice_name(speaker_choice)[0]
                        is_baritone = (eff_vv_name == SPEAKER)
                        q_spd = max(1.02, speed * 0.96) if index in beat.quotes else speed
                        q_ovr = dict(
                            speedScale=q_spd,
                            pitchScale=-0.015 if is_baritone else 0.0,
                            intonationScale=1.08 if is_baritone else 1.0,
                            prePhonemeLength=0.05 if index in beat.quotes else 0.035,
                            postPhonemeLength=0.09 if index in beat.quotes else 0.065,
                            pauseLengthScale=0.72 if index in beat.quotes else 0.68,
                            outputSamplingRate=rate,
                            outputStereo=False,
                        )
                    elif is_punch_line:
                        if serious_punch:
                            # Cinema v8.0: Serious-channel gravitas on yellow punchline (calm deliberate weight, not rushed comedy!)
                            p_spd = max(1.00, speed * 0.97)
                            q_ovr = dict(
                                speedScale=p_spd, intonationScale=1.06,
                                prePhonemeLength=0.07, postPhonemeLength=0.11,
                                pauseLengthScale=0.72, outputSamplingRate=rate, outputStereo=False,
                            )
                        else:
                            p_spd = min(1.22, speed * 1.03) if speed <= 1.20 else min(1.34, speed * 1.04)
                            q_ovr = dict(
                                speedScale=p_spd, intonationScale=1.18,
                                prePhonemeLength=0.10, postPhonemeLength=0.14,
                                pauseLengthScale=0.70, outputSamplingRate=rate, outputStereo=False,
                            )
                    elif index in beat.quotes:
                        q_ovr = dict(
                            speedScale=max(1.04, speed * 0.96), intonationScale=1.10,
                            prePhonemeLength=0.05, postPhonemeLength=0.09,
                            pauseLengthScale=0.72, outputSamplingRate=rate, outputStereo=False,
                        )
                    else:
                        q_ovr = dict(
                            speedScale=speed, prePhonemeLength=0.035, postPhonemeLength=0.065,
                            pauseLengthScale=0.66, outputSamplingRate=rate, outputStereo=False,
                        )
                    job["spoken"] = spoken
                    job["q_ovr"] = q_ovr
                    job["cache_key"] = (
                        _tts_cache_key("aivis" if line_is_aivis else "vv", speaker, spoken, q_ovr, dict_tag)
                        if cache_dir is not None else ""
                    )
                beat_jobs.append(job)
            planned.append(beat_jobs)

        # Sync unified pronunciation user dictionary once per active TTS server
        for eng_url in engines_to_sync:
            sync_tts_user_dict(eng_url, extra_readings=reading_map if isinstance(reading_map, dict) else None)

        # Phase 2: Synthesize TTS lines (cache-first, bounded 2-worker parallel when running against real server)
        def _synth_job(job: dict) -> tuple[bytes, dict]:
            ckey = job.get("cache_key") or ""
            if cache_dir is not None and ckey:
                pcm_p = cache_dir / f"{ckey}.pcm"
                q_p = cache_dir / f"{ckey}.query.json"
                if pcm_p.is_file() and q_p.is_file():
                    try:
                        return pcm_p.read_bytes(), json.loads(q_p.read_text(encoding="utf-8"))
                    except Exception:
                        pass
            _THREAD_BASE_URL.url = job["base_url"]
            sub_texts = _split_aivis_sentences(job["spoken"]) if (job["line_is_aivis"] and request is _DEFAULT_REQUEST) else [job["spoken"]]

            pcm_parts: list[bytes] = []
            last_query: dict = {}
            gap_pcm = b"\x00\x00" * round(rate * 0.12)
            for s_idx_sub, sub_t in enumerate(sub_texts):
                query = json.loads(request("/audio_query", params={"text": sub_t, "speaker": job["speaker"]}, data=b""))
                q_ovr = dict(job["q_ovr"])
                if not job["line_is_aivis"]:
                    q_ovr.pop("tempoDynamicsScale", None)
                elif "tempoDynamicsScale" not in query:
                    # Only keep tempoDynamicsScale if engine query schema recognizes it (AivisSpeech 1.3.1+)
                    q_ovr.pop("tempoDynamicsScale", None)
                query.update(q_ovr)
                wav = request("/synthesis", params={"speaker": job["speaker"]}, data=json.dumps(query).encode())
                with wave.open(BytesIO(wav)) as segment:
                    ch_n, sw_n, sr_n = segment.getnchannels(), segment.getsampwidth(), segment.getframerate()
                    seg_pcm = segment.readframes(segment.getnframes())
                if (ch_n, sw_n, sr_n) != (1, 2, rate):
                    seg_pcm = subprocess.run(
                        ["ffmpeg", "-v", "error", "-f", "wav", "-i", "pipe:0",
                         "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"],
                        input=wav, check=True, capture_output=True,
                    ).stdout
                seg_pcm = _smooth_pcm_edges(seg_pcm, rate)
                if s_idx_sub > 0:
                    pcm_parts.append(gap_pcm)
                pcm_parts.append(seg_pcm)
                last_query = query
            raw_pcm = b"".join(pcm_parts)
            query = last_query
            if cache_dir is not None and ckey:
                try:
                    tmp_pcm = cache_dir / f".{ckey}.{os.getpid()}.{threading.get_ident()}.pcm"
                    tmp_q = cache_dir / f".{ckey}.{os.getpid()}.{threading.get_ident()}.json"
                    tmp_pcm.write_bytes(raw_pcm)
                    tmp_q.write_text(json.dumps(query, ensure_ascii=False), encoding="utf-8")
                    os.replace(tmp_pcm, cache_dir / f"{ckey}.pcm")
                    os.replace(tmp_q, cache_dir / f"{ckey}.query.json")
                except Exception:
                    pass
            return raw_pcm, query

        tts_jobs = [job for bj in planned for job in bj if not job["sound"]]
        synth_results: dict[tuple[int, int], tuple[bytes, dict]] = {}
        has_aivis_job = any(j["line_is_aivis"] for j in tts_jobs)
        env_tts_w = os.environ.get("NEWS_TTS_WORKERS", "").strip()
        # AivisSpeech ONNX Runtime already uses all CPU cores per request; serialize by default to avoid
        # attention instability/thread contention while keeping 2-worker parallelism for VOICEVOX.
        max_tts_w = int(env_tts_w) if env_tts_w.isdigit() else (1 if has_aivis_job else 2)
        if request is _DEFAULT_REQUEST and max_tts_w >= 2 and len(tts_jobs) >= 2:
            with ThreadPoolExecutor(max_workers=min(max_tts_w, len(tts_jobs))) as pool:
                futs = [(job["b_idx"], job["index"], pool.submit(_synth_job, job)) for job in tts_jobs]
                for bi, li, fut in futs:
                    synth_results[(bi, li)] = fut.result()
        else:
            for job in tts_jobs:
                synth_results[(job["b_idx"], job["index"])] = _synth_job(job)

        # Phase 3: Deterministic assembly of voice.wav + aligned captions
        with wave.open(str(destination), "wb") as output:
            output.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            def silence(seconds):
                nonlocal position
                frames = round(rate * seconds)
                if frames > 0:
                    output.writeframesraw(b"\x00\x00" * frames)
                    position += frames / rate

            for b_idx, beat in enumerate(beats):
                start = position
                chap_sec = float(chapter_leads[b_idx]) if b_idx < len(chapter_leads) and chapter_leads[b_idx] else 0.0
                if chap_sec > 0.0:
                    if separate_chime:
                        # Cinema v8.0: Keep voice.wav pure speech; rekishi mixes harmonic bell cleanly on [sfx_bus]!
                        silence(chap_sec)
                    else:
                        chime_raw = _chapter_chime_pcm(chap_sec, rate)
                        if chime_raw:
                            output.writeframesraw(chime_raw)
                            position += (len(chime_raw) // 2) / rate
                b_punch = punchlines[b_idx] if b_idx < len(punchlines) else ()
                prev_speaker_key = None
                for job in planned[b_idx]:
                    index = job["index"]
                    line = job["line"]
                    speaker = job["speaker"]
                    line_is_aivis = job["line_is_aivis"]
                    line_base_url = job["base_url"]
                    is_punch_line = job["is_punch_line"]
                    chunks = job["chunks"]
                    sound = job["sound"]
                    cur_speaker_key = (line_base_url, speaker)
                    eff_lp_pre = line_pause if is_rekishi_doc else min(line_pause, 0.10 if line_is_aivis else 0.14)
                    if index in beat.quotes and index:
                        silence(eff_lp_pre)
                    elif index > 0 and prev_speaker_key is not None and cur_speaker_key != prev_speaker_key and not is_rekishi_doc:
                        # Cinema v7.1: natural conversational turn-taking breath when speaker switches (e.g. K13 wife <-> husband)
                        silence(0.24)
                    elif index > 0 and is_punch_line and not is_rekishi_doc:
                        # Cinema v7.1: subtle dramatic micro-breath (間) before climax/yellow takeaway line
                        silence(0.22)
                    prev_speaker_key = cur_speaker_key
                    if sound:
                        raw_pcm = source_sound(sound, rate)
                        duration = len(raw_pcm) / 2 / rate
                        output.writeframesraw(raw_pcm)
                        times = None
                    else:
                        raw_pcm, query = synth_results[(b_idx, index)]
                        duration = (len(raw_pcm) // 2) / rate
                        output.writeframesraw(raw_pcm)
                        plain_text = "".join(chunk.replace("\n", "") for chunk in chunks)
                        if line_is_aivis:
                            times = None
                        else:
                            try:
                                times = spoken_times(plain_text, query, duration)
                            except (AttributeError, KeyError, TypeError, ValueError):
                                times = None
                            if times is None and (warm or exact or is_rekishi_doc):
                                try:
                                    times = fallback_spoken_times(plain_text, query, duration)
                                except (AttributeError, KeyError, TypeError, ValueError):
                                    times = None
                    captions += line_captions(chunks, position, duration, times, exact, pcm=raw_pcm, rate=rate)
                    position += duration
                    is_last = (b_idx == len(beats) - 1 and index == len(beat.lines) - 1)
                    is_punch = index < len(b_punch) and bool(b_punch[index])
                    eff_lp = line_pause if is_rekishi_doc else min(line_pause, 0.10 if line_is_aivis else 0.14)
                    if is_punch and not is_last:
                        silence(max(0.22, eff_lp * 2.2))
                    elif not is_last:
                        silence(eff_lp * (1.35 if index in beat.quotes else 1.0))
                if b_idx == len(beats) - 1:
                    # Cinema v6.2: give every video a clean 0.45s natural outro breath so final words NEVER cut abruptly
                    silence(max(0.45, scene_pause if is_rekishi_doc else 0.45))
                elif not b_punch or not b_punch[-1]:
                    eff_sp = scene_pause if is_rekishi_doc else min(scene_pause, 0.24 if use_aivis else 0.24)
                    silence(eff_sp)
                intervals.append((start, position))
    finally:
        _ACTIVE_BASE_URL = prev_base
        _THREAD_BASE_URL.url = prev_thread_base
    return intervals, captions
