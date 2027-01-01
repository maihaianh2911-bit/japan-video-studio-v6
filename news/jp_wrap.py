"""Lexical-safe Japanese phrase tokenization and balanced subtitle wrapping across all 14 channel renderers.

Repairs BudouX segmentation splits that chop single Japanese words or compound expressions mid-stem:
  - Kana vocabulary containing particle-lookalike syllables (`きのこ`, `たくあん`, `たまご`, `たばこ`, `からだ`, `うっかり`...)
  - Transitive `-asu` / `-osu` verbs whose okurigana starts with `と/や/が/わ/こ` (`落とす`, `冷やしたり`, `増やす`, `逃がす`, `起こす`...)
  - Compound verbs & verbal nouns (`切り替える`, `吸い込む`, `滑り止め`, `乗り換える`, `建て替える`, `見分ける`, `立ち続ける`...)
  - Kanji compound nouns (`笑顔`, `車内`, `雨用`, etc.) & noun/number suffixes (`子どもたち`, `私たち`, `90年前`, `3日後`, `20年ぶり`...)
  - Short quoted expressions (`「…」`, `『…』`) kept intact on one row / one subtitle card whenever they fit.
"""
from __future__ import annotations

from functools import lru_cache
import re

import budoux

_DETACHED_ALWAYS_STARTERS = ("なかった", "ちみつ")
_DETACHED_ENCLITIC_STARTERS = ("すら", "さえ", "しか", "ばかり", "なのに")
_CLAUSE_END_PUNCT = ("、", "，", "。", "」", "』", "！", "？", "!", "?")
_SHIKA_WORDS = ("しかし", "しかも", "しかた", "しかけ", "しかる", "しかく", "しかめ")
_NAKU_WORDS = ("なくす", "なくし", "なくな", "なくせ", "なくそ", "なくっ")
_SAE_WORDS = ("さえぎ",)


def is_detached_row_starter(
    prev: str,
    row: str,
    *,
    include_nai: bool = False,
    include_dake: bool = False,
) -> bool:
    """Return True if `row` starts with a detached Japanese enclitic/suffix (excluding standalone conjunctions/verbs)."""
    if not row:
        return False
    prev_is_punct = bool(prev) and prev.endswith(_CLAUSE_END_PUNCT)
    if row.startswith(_DETACHED_ALWAYS_STARTERS):
        return True
    if include_nai and row.startswith("ない") and not prev_is_punct:
        return True
    if row.startswith("なく") and not row.startswith(_NAKU_WORDS):
        return True
    if row.startswith(_DETACHED_ENCLITIC_STARTERS):
        if prev_is_punct:
            return False
        if row.startswith("しか") and row.startswith(_SHIKA_WORDS):
            return False
        if row.startswith("さえ") and row.startswith(_SAE_WORDS):
            return False
        return True
    if include_dake and row.startswith("だけ"):
        if not prev_is_punct and not row.startswith(("ではなく", "ではない")):
            return True
    return False


_RUBY_NUM_ATOM = r"[0-9０-９]+(?:,[0-9０-９]{3})*(?:[.．][0-9０-９]+)?"
_RUBY_NUM_EXPR = _RUBY_NUM_ATOM + r"(?:(?:兆|億|万)" + _RUBY_NUM_ATOM + r")*"
_RUBY_NUM_UNIT = (
    r"(?:年間|日間|か月|ヶ月|ヵ月|箇月|万人|千人|万石|万両|億円|万円|兆円"
    r"|年|月|日|世紀|歳|才|代|倍|割|人|名|隻|本|門|度|藩|通|挺|両|石|回|里|万|億|兆|円|％|%)"
)
INLINE_RUBY_RE = re.compile(
    r"\{([^{}|]+)\|([^{}|]+)\}"
    r"|([0-9０-９一二三四五六七八九十百千数何幾]+(?:か月|ヶ月|ヵ月|箇月|か日|か国|ヶ国|ヵ国|箇国|か所|ヶ所|ヵ所|箇所))\[([^\]\s]+)\]"
    r"|(" + _RUBY_NUM_EXPR + r")(" + _RUBY_NUM_UNIT + r"?)([一-龥々ヶヵ]+)\[([^\]\s]+)\]"
    r"|(" + _RUBY_NUM_EXPR + r")\[([^\]\s]+)\]"
    r"|([一-龥々ヶヵ]+)\[([^\]\s]+)\]"
)
_FW_DIGITS_TRANS = str.maketrans("０１２３４５６７８９，．", "0123456789,.")


def _int_reading_prefixes(n: int) -> tuple[str, ...]:
    if n < 0:
        return ()
    if n == 0:
        return ("ぜろ", "れい")
    if n == 1:
        return ("いち", "いっ", "ひと", "つい")
    if n == 2:
        return ("に", "ふた", "ふつ")
    if n == 3:
        return ("さん", "みっ", "み")
    if n == 4:
        return ("よん", "よっ", "よ", "し")
    if n == 5:
        return ("ご", "いつ")
    if n == 6:
        return ("ろく", "ろっ", "むい", "むっ", "む")
    if n == 7:
        return ("なな", "しち", "なの")
    if n == 8:
        return ("はち", "はっ", "よう", "やっ", "や")
    if n == 9:
        return ("きゅう", "く", "ここの")
    if n == 10:
        return ("じゅう", "じゅっ", "じっ", "とお")
    if n < 20:
        return ("じゅう", "じゅっ")
    if n == 20:
        return ("にじゅう", "にじゅっ", "にじっ", "はつか", "はたち")
    if n < 100:
        tens = ("", "", "に", "さん", "よん", "ご", "ろく", "なな", "はち", "きゅう")[n // 10]
        if n % 10 == 0:
            return (tens + "じゅう", tens + "じゅっ", tens + "じっ")
        return (tens + "じゅう", tens + "じゅっ")
    if n < 1000:
        h_map = {
            1: ("ひゃく", "ひゃっ", "いっぴゃく"),
            2: ("にひゃく", "にひゃっ"),
            3: ("さんびゃく", "さんびゃっ"),
            4: ("よんひゃく", "よんひゃっ"),
            5: ("ごひゃく", "ごひゃっ"),
            6: ("ろっぴゃく", "ろっぴゃっ"),
            7: ("ななひゃく", "ななひゃっ"),
            8: ("はっぴゃく", "はっぴゃっ"),
            9: ("きゅうひゃく", "きゅうひゃっ"),
        }
        return h_map[n // 100]
    if n < 10000:
        th_map = {
            1: ("せん", "いっせん"),
            2: ("にせん",),
            3: ("さんぜん",),
            4: ("よんせん",),
            5: ("ごせん",),
            6: ("ろくせん",),
            7: ("ななせん",),
            8: ("はっせん",),
            9: ("きゅうせん",),
        }
        return th_map[n // 1000]
    if n < 100_000_000:
        q = n // 10000
        return tuple(p + "まん" for p in _int_reading_prefixes(q)) + (("まん",) if q == 1 else ())
    q = n // 100_000_000
    return tuple(p + "おく" for p in _int_reading_prefixes(q))


def reading_starts_with_number(num_str: str, reading: str, unit: str = "") -> bool:
    """Return True if Japanese furigana `reading` begins with the spoken reading of leading Arabic numeral `num_str`."""
    if not num_str or not reading:
        return False
    rd = "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ン" else c for c in reading.strip())
    norm = num_str.translate(_FW_DIGITS_TRANS).replace(",", "")
    m_lead = re.match(r"^(\d+)(?:\.(\d+))?(兆|億|万)?", norm)
    if not m_lead:
        return False
    int_val = int(m_lead.group(1))
    has_dec = m_lead.group(2) is not None
    mag = m_lead.group(3) or ""
    base_prefs = _int_reading_prefixes(int_val)
    if has_dec:
        prefs = tuple(p + "てん" for p in base_prefs)
    elif mag == "万":
        prefs = tuple(p + "まん" for p in base_prefs) + (("まん",) if int_val == 1 else ())
    elif mag == "億":
        prefs = tuple(p + "おく" for p in base_prefs)
    elif mag == "兆":
        prefs = tuple(p + "ちょう" for p in base_prefs)
    else:
        prefs = base_prefs
    min_extra = 2 if unit else 1
    return any(rd.startswith(p) and len(rd) >= len(p) + min_extra for p in prefs)


NO_END = "(（「『[〔【〈《"
NO_START = ")）」』]〕】〉》、。，．,.！？!?：；:;・ー…‥々ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ％%"

# Explicit vocabulary & morphological spans (matched FIRST so generic kanji+kana never eats into them).
EXPLICIT_LOCKED_RE = re.compile(
    r"「[^」\n]{1,14}」|『[^』\n]{1,14}』"
    # Kana words whose internal syllables (`の/や/と/が/は/に`) trick BudouX or particle heuristics
    r"|きのこ|キノコ|たくあん|タクアン|たけのこ|タケノコ|たまご|タマゴ|たらこ|タラコ|たばこ|タバコ"
    r"|はちみつ|ハチミツ|しょうゆ|みりん|わさび|からし|とうふ|うどん|そば|から揚げ|唐揚げ|ではなく|ではない"
    r"|果糖ぶどう糖液糖|ぶどう糖果糖液糖|高果糖液糖|異性化液糖|プロセスチーズ|ナチュラルチーズ"
    r"|みかん|ミカン|りんご|リンゴ|いちご|イチゴ|しめじ|えのき|まいたけ|なめこ|わかめ|ひじき|きなこ|あんこ"
    r"|おやつ|おなか|からだ|こころ|いのち|ひとり|ふたり|ふるさと|てのひら|手のひら|足の裏|目の前|女の子|男の子"
    r"|子ども(?:たち|達)?|子供(?:たち|達)?|おとな|大人(?:たち|達)?"
    r"|うっかり|しっかり|ゆっくり|はっきり|ぴったり|そっくり|ぎっしり|すっきり|たっぷり|こっそり|ばっちり"
    r"|やっぱり|やはり|いきなり|そのまま|このまま|あのまま|どのくらい|どれくらい|わずか|およそ|たった"
    r"|ひとつ|ふたつ|みっつ|よっつ|いつつ|むっつ|ななつ|やっつ|ここのつ|いくつ"
    # Pronouns / human nouns + plural or polite suffixes (`子どもたち`, `私たち`, `人たち`, `家族たち`)
    r"|(?:私|僕|俺|彼|彼女|人|親|母|父|妻|夫|家族|若者|年寄り|高齢者|先輩|後輩|同僚|住民|国民|日本人|女性|男性)(?:たち|達|ら)"
    r"|[一-龥々]{1,5}(?:たち|達|さん|ちゃん|くん|君|さま|様)"
    # Compound Japanese calendar dates (`2007年6月1日`, `平成19年6月`, `2017年3月以降`) & compound large units (`1兆5200億円`, `3年10ヶ月`)
    r"|(?:(?:昭和|平成|令和|明治|大正)?[0-9０-９元]+年[0-9０-９]+月(?:[0-9０-９]+日)?|[0-9０-９]+月[0-9０-９]+日)(?:前後|以降|以前|前|後|先|まで|から|間)?"
    r"|[0-9０-９]+兆[0-9０-９,]+(?:億|万)?円?|[0-9０-９]+億[0-9０-９,]+万円?"
    r"|[0-9０-９]+年[0-9０-９]+(?:か月|ヶ月|カ月|箇月)(?:前後|以降|以前|前|後|先|ぶり|間|半|弱|強|超|未満|以内|以上|以下|ほど|くらい|ぐらい)?"
    r"|[0-9０-９]+時間[0-9０-９]+分(?:前後|前|後|間|半|弱|強|超|未満|以内|以上|以下|ほど)?"
    r"|[0-9０-９]+分[0-9０-９]+秒(?:前後|前|後|間|半|弱|強|超|未満|以内|以上|以下|ほど)?"
    # Numbers / counters + temporal or degree suffixes (`90年前`, `5％前後`, `2t車`, `100円玉`, `1円玉8枚分`, `20万円分`, `4時間目`)
    r"|[0-9０-９]+円玉[0-9０-９]+枚分"
    r"|[0-9０-９]+(?:,[0-9０-９]{3})*(?:[.,．][0-9０-９]+)?"
    r"(?:億|万|千|百)?"
    r"(?:年間|か年|年|か月|ヶ月|カ月|箇月|月|週間|週|日間|日|時間|分|秒|世紀|世代|歳|才|代|回|度|倍|割|％|%|G"
    r"|円玉|円|万円|億円|兆円|人|万人|千人|匹|頭|羽|本|枚|個|つ目|つ|位|選|階|軒|台|両|錠|粒|席|桁目|桁|番目|点"
    r"|キロメートル|キロ|km/s|km²|㎢|km|m/s|メートル|m|センチ|cm|ミリ|mm|g|グラム|kg|t車|トン車|t|トン|W|ワット|hPa|気圧|℃)"
    r"(?:前後|以降|以前|前|後|先|ぶり|目|玉|分|間|半|弱|強|超|未満|以内|以上|以下|ほど|くらい|ぐらい|ごと|近く)?"
    r"|(?:第[0-9０-９一二三四五六七八九十]+位|[一二三四五六七八九十]+つ目|(?:数|何|幾|半)(?:十|百|千|万)?(?:年|日|時間|分|秒|回|人|世紀)(?:前後|以降|以前|前|後|先|ぶり|間|以上|以下)?)"
    # Transitive `-asu` / `-osu` verbs whose okurigana begins with `と/や/が/わ/こ` (`落とす`, `冷やしたり`, `逃がす`, `起こす`)
    r"|[一-龥々][かがさたなばまらわやこごとどのほぼもろよ][すさしせそ](?:んや|たり|たら|て|た|ない|なく|ず|ます|ました|ません|れる|れば)?"
    # Compound verbs & verbal nouns (`切り替える`, `吸い込む`, `滑り止め`, `乗り換える`, `建て替える`, `見分ける`, `立ち続ける`)
    r"|(?:建て|捨て|当て|育て|混ぜ|並べ|比べ|調べ|食べ|着せ|見せ|乗り|切り|すり|駆け|寝|老け|抱え|抑え|支え|備え|変え|伝え|考え|重ね|続け|抜け|開け|閉め|止め|集め|始め|決め|温め|冷め|見|出)"
    r"[一-龥々]{1,2}[ぁ-ん]{0,5}"
    r"|[一-龥々]{1,2}[いきぎしちびみり][一-龥々]{1,2}[ぁ-ん]{0,5}"
    # Cinema v8.0: Lock Katakana loanwords (`グリーンランド`, `メルカトル`, `ナポレオン`, `コンテキスト`) intact
    r"|[ァ-ヴー]{3,16}"
)
# Consecutive kanji compounds + optional polite prefix & okurigana (trimmed before any explicit locked span).
KANJI_LOCKED_RE = re.compile(
    r"[おご御]?[一-龥々]{2,8}(?:(?![はがも](?:わずか|およそ|たった|さらに|しかも|ほとんど))[ぁ-ん]{1,3})?"
)
LOCKED_SPAN_RE = re.compile(EXPLICIT_LOCKED_RE.pattern + "|" + KANJI_LOCKED_RE.pattern)
_VIS_PUNCT_RE = re.compile(r"[\s、。，．！？!?「」『』（）()【】…・―—]+")

NUMBER_END_RE = re.compile(r"[0-9０-９.,．，]$")
NUMBER_TAIL_RE = re.compile(r"[0-9０-９.,．，％%]|[兆億万]?円")
MONTHS_RE = re.compile(r"[0-9０-９数何幾][かヶカヵケ箇]$")


@lru_cache(maxsize=1)
def _parser():
    return budoux.load_default_japanese_parser()


def locked_spans(text: str) -> list[tuple[int, int]]:
    """Return non-overlapping `(start, end)` character spans in `text` that must not be broken internally."""
    explicit: list[tuple[int, int]] = []
    for m in EXPLICIT_LOCKED_RE.finditer(text):
        s, e = m.start(), m.end()
        if explicit and s < explicit[-1][1]:
            if e > explicit[-1][1]:
                explicit[-1] = (explicit[-1][0], e)
        else:
            explicit.append((s, e))

    combined: list[tuple[int, int]] = list(explicit)
    for m in KANJI_LOCKED_RE.finditer(text):
        s, e = m.start(), m.end()
        # Trim trailing kana before any explicit locked span (e.g. `日本のたばこ` -> `日本の` + `たばこ`)
        skip = False
        for es, ee in explicit:
            if es <= s and e <= ee:
                skip = True
                break
            if s < es < e:
                e = es
            elif es < s < ee:
                s = ee
        if skip or e <= s:
            continue
        # Only keep trimmed kanji span if it still contains >=2 chars
        if e - s >= 2:
            combined.append((s, e))

    combined.sort()
    spans: list[tuple[int, int]] = []
    for s, e in combined:
        if spans and s < spans[-1][1]:
            if e > spans[-1][1]:
                spans[-1] = (spans[-1][0], e)
        else:
            spans.append((s, e))
    return spans


def has_unclosed_quote(left: str, right: str) -> bool:
    """True when splitting between `left` and `right` leaves an unclosed `「…` or `『…` whose closing bracket is in `right`."""
    for op, cl in (("「", "」"), ("『", "』"), ("（", "）"), ("(", ")")):
        if left.count(op) > left.count(cl) and cl in right:
            return True
    return False


def atomic_phrases(value: str) -> list[str]:
    """Segment `value` into natural Japanese phrase units while strictly preserving locked lexical spans & kinsoku."""
    if not value:
        return []
    spans = locked_spans(value)

    # 1. Start from BudouX's own boundaries. Only insert a new start boundary `s` when BudouX mistakenly split
    #    INSIDE `[s + 1, e - 1]` after gluing a preceding particle (e.g. `['子ども', 'たちが笑', '顔で']` -> split before `笑顔`).
    raw_chunks = _parser().parse(value)
    budoux_pts: set[int] = {0, len(value)}
    pos = 0
    for ch in raw_chunks:
        pos += len(ch)
        budoux_pts.add(pos)

    boundaries = set(budoux_pts)
    illegal: set[int] = set()
    post_particle_breaks = (
        "だけ", "すら", "さえ", "こそ", "ばかり", "くらい", "ぐらい",
        "には", "では", "とは", "にも", "なのに", "けれど", "ながら",
    )
    enclitic_particles = ("すら", "さえ", "だけ", "しか", "ほど", "ばかり", "くらい", "ぐらい", "なのに", "より")
    for s, e in spans:
        had_internal_split = any(s < pt < e for pt in budoux_pts)
        for idx in range(s + 1, e):
            illegal.add(idx)
        if had_internal_split and s > 0 and (
            value[s - 1] in "はがをにへでとやも、。！？」』）"
            or not ("\u4e00" <= value[s - 1] <= "\u9fff" and "\u4e00" <= value[s] <= "\u9fff")
        ):
            boundaries.add(s)
        elif s > 0 and value[s:e] in ("わずか", "およそ", "たった") and value[s - 1] in "はがも、":
            boundaries.add(s)
        elif (
            s >= 3
            and (
                "\u4e00" <= value[s] <= "\u9fff"
                or "\u30a1" <= value[s] <= "\u30fa"
                or value[s] in "「『0123456789０１２３４５６７８９"
            )
            and value[:s].endswith(post_particle_breaks)
        ):
            boundaries.add(s)
        # Keep trailing punctuation / closing brackets / single case particle glued to the span
        p_end = e
        while p_end < len(value) and value[p_end] in NO_START:
            illegal.add(p_end)
            p_end += 1
        if p_end < len(value) and value[p_end] in "はがをにへでとやも" and not any(s2 == p_end for s2, _ in spans):
            nxt_after = p_end + 1
            if nxt_after >= len(value) or value[nxt_after] not in "はもこそ":
                illegal.add(p_end)

    clean_pts = sorted(b for b in boundaries if b == 0 or b == len(value) or b not in illegal)
    pieces = [value[a:b] for a, b in zip(clean_pts, clean_pts[1:]) if b > a]

    # 2. Enforce opening/closing bracket kinsoku, numbers+units, enclitic particles (`とすら`, `14キロなのに`, `前でだけ`), and `4か月` / `お願い事` gluing
    parts: list[str] = []
    for piece in pieces:
        for sub in re.split(f"(?=[{re.escape(NO_END)}])", piece):
            if not sub:
                continue
            is_enclitic = (
                bool(parts)
                and not parts[-1].endswith(("、", "，", "。", "！", "？", "」", "』", "）", ")"))
                and (
                    sub in enclitic_particles
                    or any(
                        sub.startswith(ep)
                        and (len(sub) == len(ep) or sub[len(ep)] in "はがもをにへと、，。！？・")
                        and not (ep == "しか" and sub.startswith(_SHIKA_WORDS))
                        and not (ep == "さえ" and sub.startswith(_SAE_WORDS))
                        for ep in ("すら", "さえ", "だけ", "しか", "ばかり", "なのに", "より")
                    )
                )
            )
            if parts and (
                sub[0] in NO_START
                or parts[-1][-1] in NO_END
                or sub.isspace()
                or is_enclitic
                or (NUMBER_END_RE.search(parts[-1]) and NUMBER_TAIL_RE.match(sub))
                or (MONTHS_RE.search(parts[-1]) and sub.startswith("月"))
                or (parts[-1].endswith("お願い") and sub.startswith("事"))
            ):
                parts[-1] += sub
            else:
                parts.append(sub)

    # Re-merge any short `「[^」]{1,14}」` / `『[^』]{1,14}』` split by the NO_END lookahead above
    merged: list[str] = []
    i = 0
    while i < len(parts):
        cur = parts[i]
        if any(op in cur and cl not in cur for op, cl in (("「", "」"), ("『", "』"))):
            acc = cur
            j = i + 1
            while j < len(parts) and len(acc) + len(parts[j]) <= 16:
                acc += parts[j]
                if (acc.count("「") <= acc.count("」")) and (acc.count("『") <= acc.count("』")):
                    cur = acc
                    i = j
                    break
                j += 1
        merged.append(cur)
        i += 1
    return merged


def split_balanced_rows(
    text: str,
    max_rows: int = 2,
    max_chars_one: int = 12,
    target_max_chars: int = 15,
    strip_comma_at_break: bool = False,
) -> list[str]:
    """Wrap `text` into `1..max_rows` balanced, word-safe Japanese rows using `atomic_phrases`."""
    clean = (text or "").strip()
    if not clean:
        return []
    if "\n" in clean:
        explicit = [r.strip() for r in clean.splitlines() if r.strip()]
        if (
            1 <= len(explicit) <= max_rows
            and all(r[0] not in NO_START for r in explicit[1:])
            and all(r[-1] not in NO_END for r in explicit[:-1])
        ):
            return explicit

    flat = clean.replace("\n", "")
    if len(flat) <= max_chars_one or max_rows <= 1:
        return [flat]

    tokens = atomic_phrases(flat)
    if len(tokens) <= 1:
        return [flat]

    n_tok = len(tokens)

    def row_str(a: int, b: int, is_last: bool) -> str:
        s = "".join(tokens[a:b]).strip()
        if strip_comma_at_break and not is_last:
            s = s.rstrip("、")
        return s

    best_rows: list[str] | None = None
    best_score = 1e18

    for k_rows in range(2, max_rows + 1):
        if n_tok < k_rows:
            break
        ideal = len(flat) / k_rows
        dp: list[dict[int, tuple[float, int]]] = [{} for _ in range(k_rows + 1)]
        dp[0][0] = (0.0, -1)
        for r in range(1, k_rows + 1):
            for i in range(r, n_tok - (k_rows - r) + 1):
                best_c = 1e18
                best_p = -1
                for p in dp[r - 1]:
                    if p >= i:
                        continue
                    seg = row_str(p, i, r == k_rows)
                    if not seg:
                        continue
                    left_all = "".join(tokens[:i])
                    right_all = "".join(tokens[i:])
                    if (r >= 2 and seg[0] in NO_START) or (r < k_rows and right_all and (right_all[0] in NO_START or seg[-1] in NO_END)):
                        continue
                    c = dp[r - 1][p][0] + (len(seg) - ideal) ** 2
                    if len(seg) > target_max_chars:
                        c += (len(seg) - target_max_chars) * 28.0
                    vis_len = len(_VIS_PUNCT_RE.sub("", seg))
                    if vis_len <= 2:
                        c += 180.0
                    elif len(seg) <= 3:
                        c += 45.0
                    if r < k_rows and seg.endswith("の") and not seg.endswith(("もの", "ことなの", "なの")):
                        c += 36.0
                    if r < k_rows and is_detached_row_starter(left_all, right_all, include_nai=True, include_dake=True):
                        c += 140.0
                    if r < k_rows and "".join(tokens[p:i]).endswith(("、", "，")):
                        c -= 26.0
                    elif r < k_rows and "".join(tokens[p:i]).endswith(("。", "」", "』", "！", "？")):
                        c -= 12.0
                    if r < k_rows and has_unclosed_quote(left_all, right_all):
                        c += 22.0
                    if c < best_c:
                        best_c = c
                        best_p = p
                if best_p >= 0:
                    dp[r][i] = (best_c, best_p)
        if n_tok in dp[k_rows]:
            total_cost = dp[k_rows][n_tok][0]
            cuts = []
            cur = n_tok
            for r in range(k_rows, 0, -1):
                prev = dp[r][cur][1]
                cuts.append((prev, cur, r == k_rows))
                cur = prev
            cuts.reverse()
            cand_rows = [row_str(a, b, is_last) for a, b, is_last in cuts]
            max_len = max(len(x) for x in cand_rows)
            adj_score = total_cost + (k_rows - 2) * (14.0 if max_len <= target_max_chars else 0.0)
            if adj_score < best_score:
                best_score = adj_score
                best_rows = cand_rows
            if k_rows == 2 and max_len <= target_max_chars:
                return cand_rows

    return best_rows or [flat]
