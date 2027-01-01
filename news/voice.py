"""Synthesize short Japanese lines and time captions against the generated WAV."""
from dataclasses import dataclass
from io import BytesIO
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import wave

from .render import caption_chunks, reading_weight

VOICEVOX = os.environ.get("VOICEVOX_URL", "http://127.0.0.1:50021")
AIVIS = os.environ.get("AIVIS_URL", "http://127.0.0.1:10101")
_ACTIVE_BASE_URL = None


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
    snapped = list(cuts)
    for k in range(1, len(snapped) - 1):
        t_est = snapped[k] - position
        est_left = max(0.35, snapped[k] - snapped[k - 1])
        est_right = max(0.35, snapped[k + 1] - snapped[k])
        min_l = min(est_left * 0.60, max(0.55, est_left * 0.48))
        min_r = min(est_right * 0.60, max(0.55, est_right * 0.48))
        lo = max((snapped[k - 1] - position) + min_l, t_est - 0.85)
        hi = min((snapped[k + 1] - position) - min_r, t_est + 0.85)
        if hi <= lo:
            continue
        # Prefer quiet valleys whose end (next clause onset) lies within [lo, hi]
        best = None
        best_cost = 1e9
        for v0, v1, vlen in valleys:
            # Cut slightly before next clause onset (60ms lead) while staying inside valley
            t_cut = max(v0, v1 - 0.06)
            if t_cut < lo or t_cut > hi:
                continue
            # Slight bonus for clearly pronounced breath/punctuation pauses (>= 100ms)
            bonus = min(0.28, vlen * 0.55)
            cost = abs(t_cut - t_est) - bonus
            if cost < best_cost:
                best_cost = cost
                best = t_cut
        if best is not None:
            snapped[k] = position + best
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
    base = _ACTIVE_BASE_URL or os.environ.get("VOICEVOX_URL") or VOICEVOX
    url = base + path + (f"?{urlencode(params)}" if params else "")
    headers = {"Content-Type": "application/json"} if data else {}
    with urlopen(Request(url, data=data, headers=headers), timeout=90) as response:
        return response.read()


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
            "たった四杯で": "たった、しはいで",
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
})
_RARE_READING_MAP = dict(REKISHI_AIVIS_RARE_READINGS)
_RARE_LONG_PAT = re.compile(
    "|".join(re.escape(k) for k, _ in REKISHI_AIVIS_RARE_READINGS if k not in _SHORT_GEO_BOUNDARY_KEYS)
)
_RARE_BOUNDARY_PAT = re.compile(
    r"(?<![一-龥々ヶヵ])(?:"
    + "|".join(re.escape(k) for k, _ in REKISHI_AIVIS_RARE_READINGS if k in _SHORT_GEO_BOUNDARY_KEYS)
    + r")(?![一-龥々ヶヵ])"
)


def sanitize_spoken_ja(text: str, source_line: str = "") -> str:
    """Protect Japanese TTS input against proven catastrophic homophone & particle-boundary misreadings."""
    out = (text or "").strip()
    if not out:
        return out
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


def _rekishi_aivis_spoken(line: str, fallback_say: str = "", ruby_markup: str = "") -> str:
    """Prepare natural Japanese Kanji+Kana text for AivisSpeech Style-Bert-VITS2 (DeBERTa).

    NEVER expand visual furigana tags (`漢字[よみ]`) into all-hiragana: all-hiragana destroys DeBERTa's
    Kanji word boundaries and causes particle confusion (`反対派` -> `はんたいわ`), consonant collapse,
    and slurred compounds. Keep 95%+ natural Kanji+Kana and substitute ONLY verified rare/historical
    readings via `REKISHI_AIVIS_RARE_READINGS`.
    """
    text = (line or "").strip()
    if not text:
        return sanitize_spoken_ja(fallback_say)
    # Strip outer Japanese quote brackets & leading ellipses (`「……ご飯、足りる？」` -> `ご飯、足りる？`)
    # so Style-Bert-VITS2 never garbles leading ellipses into nasal groans (`んおえも` / `ごーはん`).
    text = re.sub(r"^[「『（【\s]*[…‥・\.]+", "", text)
    text = re.sub(r"[「『][…‥・\.]+", "", text)
    text = text.strip("「」『』 ")
    # Single-pass rare-reading substitution with kanji boundary guards on short 2-char geographic/common terms
    text = _RARE_LONG_PAT.sub(lambda m: _RARE_READING_MAP[m.group(0)], text)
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
    """Apply short half-cosine fade-in/out on synthesized TTS PCM to eliminate inter-sentence click/pop transients."""
    n_samples = len(raw_pcm) // 2
    if n_samples < 64 or rate <= 0:
        return raw_pcm
    import array
    import math
    samples = array.array("h")
    samples.frombytes(raw_pcm[: n_samples * 2])
    fi = min(n_samples // 4, max(1, int(round(rate * fade_in_ms / 1000.0))))
    fo = min(n_samples // 3, max(1, int(round(rate * fade_out_ms / 1000.0))))
    for i in range(fi):
        g = 0.5 * (1.0 - math.cos(math.pi * i / fi))
        samples[i] = int(round(samples[i] * g))
    for k in range(fo):
        idx = n_samples - 1 - k
        g = 0.5 * (1.0 - math.cos(math.pi * k / fo))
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


def narration(beats, destination: Path, speed, line_pause=0.0, scene_pause=0.0, exact=False, speaker_choice="",
              warm=False, multi_voice=False, punchlines=(), chapter_leads=(), line_rubies=()):
    """The voice of every line, one after the other, with `line_pause` seconds of silence after each line (a quote
    also gets one before it and a longer one after it) and `scene_pause` more at the end of each scene.
    `exact` ("fx": text): a caption starts when the voice reaches it, not at its share of the characters.
    `warm` ("neon" style): slightly deeper, calmer late-night baritone warmth (`pitchScale=-0.015`).
    `multi_voice` ("2ch" style): distinct male/female VOICEVOX voices per character `who`."""
    global _ACTIVE_BASE_URL
    prev_base = _ACTIVE_BASE_URL
    use_aivis = is_aivis_choice(speaker_choice)
    if use_aivis:
        aivis_base = os.environ.get("AIVIS_URL") or AIVIS
        try:
            with urlopen(Request(aivis_base + "/version"), timeout=2.5):
                _ACTIVE_BASE_URL = aivis_base
        except Exception as exc:
            if os.environ.get("ALLOW_AIVIS_FALLBACK") == "1":
                print(f"warning: AivisSpeech unavailable at {aivis_base}; falling back to VOICEVOX", flush=True)
                use_aivis = False
                speaker_choice = ""
                _ACTIVE_BASE_URL = os.environ.get("VOICEVOX_URL") or VOICEVOX
            else:
                raise RuntimeError(
                    f"AivisSpeech requested ({speaker_choice!r}) but unavailable at {aivis_base} "
                    f"(silent male VOICEVOX fallback is disabled)"
                ) from exc
    ids = {}
    aivis_ids = {}
    speakers_list = None
    aivis_speakers_list = None
    default_vv_base = os.environ.get("VOICEVOX_URL") or VOICEVOX
    aivis_base_url = os.environ.get("AIVIS_URL") or AIVIS

    def line_voice_target(beat, index: int) -> tuple[int, bool, str]:
        """Return `(speaker_id, is_aivis_line, base_url)` allowing mixed 2-character dialogue (e.g. K13 husband+wife)."""
        global _ACTIVE_BASE_URL
        nonlocal speakers_list, aivis_speakers_list
        v_roles = getattr(beat, "voice_roles", ()) or ()
        role_tok = v_roles[index].strip() if index < len(v_roles) and isinstance(v_roles[index], str) else ""
        if role_tok and is_aivis_choice(role_tok) and not multi_voice:
            prev_u = _ACTIVE_BASE_URL
            try:
                with urlopen(Request(aivis_base_url + "/version"), timeout=2.0):
                    _ACTIVE_BASE_URL = aivis_base_url
                if aivis_speakers_list is None:
                    aivis_speakers_list = json.loads(request("/speakers"))
                sp_n, st_n = parse_aivis_voice(role_tok)
                akey = (sp_n, st_n)
                if akey not in aivis_ids:
                    aivis_ids[akey] = speaker_id_for(sp_n, st_n, aivis_speakers_list)
                return aivis_ids[akey], True, aivis_base_url
            except Exception as exc:
                _ACTIVE_BASE_URL = prev_u
                if os.environ.get("ALLOW_AIVIS_FALLBACK") == "1":
                    role_tok = "wife"
                else:
                    raise RuntimeError(
                        f"AivisSpeech per-line voice_role ({role_tok!r}) unavailable at {aivis_base_url}"
                    ) from exc
            finally:
                _ACTIVE_BASE_URL = prev_u
        if role_tok and not multi_voice:
            _ACTIVE_BASE_URL = default_vv_base
            if speakers_list is None:
                speakers_list = json.loads(request("/speakers"))
            v_key = resolve_koshitsu_role_voice(role_tok, speakers_list)
            if v_key not in ids:
                ids[v_key] = speaker_id_for(v_key[0], v_key[1], speakers_list)
            return ids[v_key], False, default_vv_base
        if not multi_voice:
            active_u = aivis_base_url if use_aivis else default_vv_base
            _ACTIVE_BASE_URL = active_u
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
    try:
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
                chime_raw = _chapter_chime_pcm(chap_sec, rate)
                if chime_raw:
                    output.writeframesraw(chime_raw)
                    position += (len(chime_raw) // 2) / rate
            b_punch = punchlines[b_idx] if b_idx < len(punchlines) else ()
            prev_speaker_key = None
            for index, line in enumerate(beat.lines):
                speaker, line_is_aivis, line_base_url = line_voice_target(beat, index)
                cur_speaker_key = (line_base_url, speaker)
                _ACTIVE_BASE_URL = line_base_url
                eff_lp_pre = line_pause if is_rekishi_doc else min(line_pause, 0.10 if line_is_aivis else 0.14)
                is_punch_line = index < len(b_punch) and bool(b_punch[index])
                if index in beat.quotes and index:
                    silence(eff_lp_pre)
                elif index > 0 and prev_speaker_key is not None and cur_speaker_key != prev_speaker_key and not is_rekishi_doc:
                    # Cinema v7.1: natural conversational turn-taking breath when speaker switches (e.g. K13 wife <-> husband)
                    silence(0.24)
                elif index > 0 and is_punch_line and not is_rekishi_doc:
                    # Cinema v7.1: subtle dramatic micro-breath (間) before climax/yellow takeaway line
                    silence(0.22)
                prev_speaker_key = cur_speaker_key
                chunks = caption_chunks(line)
                sound = beat.sounds[index] if index < len(beat.sounds) else ""
                if sound:   # the ghost-story channel: the source's own sound (a line of its dialogue, the hook)
                    raw_pcm = source_sound(sound, rate)
                    duration = len(raw_pcm) / 2 / rate
                    output.writeframesraw(raw_pcm)
                    times = None
                else:
                    b_rubies = line_rubies[b_idx] if b_idx < len(line_rubies) else ()
                    ruby_mk = b_rubies[index] if index < len(b_rubies) else ""
                    if line_is_aivis:
                        # Cinema v6.2: ALWAYS feed natural Kanji+Kana (with rare proper-noun/ruby overrides) to
                        # AivisSpeech Style-Bert-VITS2 so DeBERTa generates authentic human Japanese prosody & breathing!
                        raw_say = beat.say[index] if beat.say and index < len(beat.say) else ""
                        spoken = _rekishi_aivis_spoken(line, raw_say, ruby_markup=ruby_mk)
                    else:
                        spoken = sanitize_spoken_ja(beat.say[index] if beat.say else line, source_line=line)
                    query = json.loads(request("/audio_query", params={"text": spoken, "speaker": speaker},
                                               data=b""))
                    if is_rekishi_doc:
                        # NHK documentary ma (間): full human comma breathing (0.96) & pure native Style-Bert-VITS2
                        # neural waveform (pitchScale=0.0, intonationScale=1.0 avoids PyWorld vocoder artifacts).
                        q_spd = max(1.00, speed * 0.98) if index in beat.quotes else speed
                        query.update(speedScale=q_spd, pitchScale=0.0, intonationScale=1.0,
                                     prePhonemeLength=0.08, postPhonemeLength=0.14,
                                     pauseLengthScale=0.96, outputSamplingRate=rate, outputStereo=False)
                    elif line_is_aivis:
                        # Cinema v6.1/v6.3: natural Style-Bert-VITS2 neural prosody across all Aivis voices:
                        # keep -0.08 pitch for まお; pure 0.0 pitch + calibrated native speaking tempo for morioki/fumifumi/阿井田茂!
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
                            base_spd = min(1.36, speed * 1.13)
                        elif sp_aivis == "阿井田 茂":
                            base_spd = min(1.26, speed * 1.05)
                        else:
                            base_spd = min(1.18, speed)
                        q_spd = max(0.98, base_spd * 0.95) if (index in beat.quotes or is_punch_line) else base_spd
                        aivis_pitch = -0.08 if sp_aivis == "まお" else (-0.04 if sp_aivis == "凛音エル" else 0.0)
                        aivis_pause = 0.78 if sp_aivis in ("まお", "Shinjou Tomoharu") else (0.85 if sp_aivis == "凛音エル" else 0.84)
                        query.update(speedScale=q_spd, pitchScale=aivis_pitch, intonationScale=1.0,
                                     prePhonemeLength=0.07, postPhonemeLength=0.11,
                                     pauseLengthScale=aivis_pause, outputSamplingRate=rate, outputStereo=False)
                    elif warm:
                        v_roles_ln = getattr(beat, "voice_roles", ()) or ()
                        r_tok_ln = v_roles_ln[index].strip() if index < len(v_roles_ln) and isinstance(v_roles_ln[index], str) else ""
                        eff_vv_name = resolve_koshitsu_role_voice(r_tok_ln)[0] if r_tok_ln else voice_name(speaker_choice)[0]
                        is_baritone = (eff_vv_name == SPEAKER)
                        q_spd = max(1.02, speed * 0.96) if index in beat.quotes else speed
                        query.update(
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
                        # Comedic ma (間): distinct pre-beat + expressive intonation without turning into rushed 1.31x chatter
                        p_spd = min(1.22, speed * 1.03) if speed <= 1.20 else min(1.34, speed * 1.04)
                        query.update(speedScale=p_spd, intonationScale=1.18,
                                     prePhonemeLength=0.10, postPhonemeLength=0.14,
                                     pauseLengthScale=0.70, outputSamplingRate=rate, outputStereo=False)
                    elif index in beat.quotes:
                        query.update(speedScale=max(1.04, speed * 0.96), intonationScale=1.10,
                                     prePhonemeLength=0.05, postPhonemeLength=0.09,
                                     pauseLengthScale=0.72, outputSamplingRate=rate, outputStereo=False)
                    else:
                        query.update(speedScale=speed, prePhonemeLength=0.035, postPhonemeLength=0.065,
                                     pauseLengthScale=0.66, outputSamplingRate=rate, outputStereo=False)
                    wav = request("/synthesis", params={"speaker": speaker}, data=json.dumps(query).encode())
                    with wave.open(BytesIO(wav)) as segment:
                        ch_n, sw_n, sr_n = segment.getnchannels(), segment.getsampwidth(), segment.getframerate()
                        raw_pcm = segment.readframes(segment.getnframes())
                    if (ch_n, sw_n, sr_n) != (1, 2, rate):
                        raw_pcm = subprocess.run(
                            ["ffmpeg", "-v", "error", "-f", "wav", "-i", "pipe:0",
                             "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"],
                            input=wav, check=True, capture_output=True,
                        ).stdout
                    raw_pcm = _smooth_pcm_edges(raw_pcm, rate)
                    duration = (len(raw_pcm) // 2) / rate
                    output.writeframesraw(raw_pcm)
                    plain_text = "".join(chunk.replace("\n", "") for chunk in chunks)
                    if line_is_aivis:
                        # AivisSpeech /audio_query returns synthetic placeholder mora lengths that can collapse
                        # early chunks to 0.2s and cause 1-2s early subtitle drift; use reading-weight shares
                        # snapped directly to genuine silence valleys in `raw_pcm` instead!
                        times = None
                    else:
                        try:   # the real moment of every character; any surprise in the answer: the estimate, as before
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
    return intervals, captions
