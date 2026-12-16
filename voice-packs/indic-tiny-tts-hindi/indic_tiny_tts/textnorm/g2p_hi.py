"""Rule-based Hindi grapheme-to-phoneme converter (``G2P_VERSION`` "hi-g2p-1.0").

Pure Python, standard library only, deterministic, MIT (no eSpeak, nothing GPL). Spec:
hi-g2p v1 (internal design note). eSpeak NG hi output is used only as an offline
evaluation reference, never at runtime.

Input contract: one utterance of native Devanagari text as produced by ``textnorm`` (dataset mode
``text_for_chars(text, "hi")`` for training rows, ``normalize_for_inference(text, "hi", ...).text`` at
runtime; the two are byte-identical for native-only text). Numbers, Latin words and symbols must already
be read out by ``textnorm``; anything left that is not Devanagari is dropped and reported in
``G2PResult.dropped``.

Output: ``g2p(text) -> list[str]`` = model-input tokens in the format of the ``phone_tokens`` column of
``sulabhkatiyar/indic-tts-multilingual-phonemes``: one token per phone (``SYMBOLS``), ``" "`` between words,
punctuation tokens ``, . ? ! ; : -`` attached right after the last phone of the word before them (danda -> ``.``).
``g2p_string`` / ``parse_string`` give a lossless one-line form (tokens joined by spaces, word boundary ``|``).

Rules (v1.0), applied per word (spec section 6 is the reference):
1. Parse aksharas: consonant (+ nukta) (+ virama | vowel sign | inherent schwa) (+ anusvara/chandrabindu/visarga).
   ज्ञ -> ɡ j, क्ष -> k ʃ, ऋ/ृ -> ɾ ɪ.
2. Word-final schwa is deleted, except (a) single-vowel words (न, व), (b) a final conjunct ending in य or र
   (सत्य, मित्र, केंद्र).
3. Medial schwa deletion, right to left, context V C _ C V (समझना -> s ə m ə ɟʰ n aː, कमरे -> k ə m ɾ eː); a nasal
   vowel counts as V. Kept before a nasal-consonant coda, a visarga or a conjunct.
   3b. Also after a cluster V C1 C2 _ before the word-final suffix ता (+ optional nasal mark) when C1 != C2 and C2
       is not य/र/व (स्वच्छता -> s ʋ ə c cʰ t aː; पुस्तकें, सत्यता keep it).
   3c. A word with 3+ independent vowel letters (letter names, ईएसआईसी) drops a schwa before an independent vowel.
4. Chandrabindu -> nasal vowel (हँसना -> h ə̃ s n aː). Anusvara: after a long vowel -> nasal vowel (मां, में);
   after a short vowel before a stop, affricate, nasal (nukta stops q x ɣ ɽ ɽʰ included) or फ़ -> homorganic nasal
   (पंखा -> p ə ŋ kʰ aː, हिंदी -> h ɪ n d iː); after a short vowel elsewhere -> nasal vowel (संसार -> s ə̃ s aː ɾ);
   word-final after ə -> m (स्वयं).
5. Visarga -> h. Explicit word-final virama -> no vowel.
6. Word-final members ``KEEP_SUFFIXES`` (करण नगर हरण वरण गमन वहन) and any final C+रण: rules 2-3 run on stem and
   member separately, rule 4 on the joined word (वर्गीकरण, श्रीनगर, आचरण, लिप्यंतरण). Inflected forms are not split.
   ``EXCEPTIONS`` (read-only, empty in v1.0) override whole words.
"""
from __future__ import annotations

import unicodedata
from types import MappingProxyType
from dataclasses import dataclass, field
from functools import lru_cache

G2P_VERSION = "hi-g2p-1.0"
LANG = "hi"

WORD_SEP = " "  # word-boundary token (same as the dataset's phone_tokens)
STRING_WORD_SEP = "|"  # how WORD_SEP is written in g2p_string()
PUNCT_TOKENS = (",", ".", "?", "!", ";", ":", "-")


def _c(cp):
    return chr(cp)


# ---------------------------------------------------------------- Devanagari code points (built with chr())
VIRAMA = _c(0x094D)
NUKTA = _c(0x093C)
ANUSVARA = _c(0x0902)
CHANDRABINDU = _c(0x0901)
VISARGA = _c(0x0903)
AVAGRAHA = _c(0x093D)
OM = _c(0x0950)
ZW = {_c(0x200C), _c(0x200D), _c(0x200B), _c(0xFEFF), _c(0x2060), _c(0x00AD)}

# consonant -> phone (U+0915..U+0939, plus the rare extras)
CONSONANTS = {
    _c(0x0915): "k", _c(0x0916): "kʰ", _c(0x0917): "ɡ", _c(0x0918): "ɡʰ", _c(0x0919): "ŋ",
    _c(0x091A): "c", _c(0x091B): "cʰ", _c(0x091C): "ɟ", _c(0x091D): "ɟʰ", _c(0x091E): "ɲ",
    _c(0x091F): "ʈ", _c(0x0920): "ʈʰ", _c(0x0921): "ɖ", _c(0x0922): "ɖʰ", _c(0x0923): "ɳ",
    _c(0x0924): "t", _c(0x0925): "tʰ", _c(0x0926): "d", _c(0x0927): "dʰ", _c(0x0928): "n",
    _c(0x0929): "n",  # ऩ (NNNA, Tamil loans)
    _c(0x092A): "p", _c(0x092B): "pʰ", _c(0x092C): "b", _c(0x092D): "bʰ", _c(0x092E): "m",
    _c(0x092F): "j", _c(0x0930): "ɾ", _c(0x0931): "ɾ", _c(0x0932): "l", _c(0x0933): "ɭ", _c(0x0934): "ɭ",
    _c(0x0935): "ʋ", _c(0x0936): "ʃ", _c(0x0937): "ʂ", _c(0x0938): "s", _c(0x0939): "h",
}
# consonant + nukta -> phone (NFC keeps U+0958..U+095F decomposed as base + nukta)
NUKTA_CONSONANTS = {
    _c(0x0915): "q", _c(0x0916): "x", _c(0x0917): "ɣ", _c(0x091C): "z", _c(0x091D): "ʒ",
    _c(0x0921): "ɽ", _c(0x0922): "ɽʰ", _c(0x092B): "f", _c(0x092F): "j",
}
# dependent vowel signs -> phones
VOWEL_SIGNS = {
    _c(0x093E): ("aː",), _c(0x093F): ("ɪ",), _c(0x0940): ("iː",), _c(0x0941): ("ʊ",), _c(0x0942): ("uː",),
    _c(0x0943): ("ɾ", "ɪ"), _c(0x0944): ("ɾ", "iː"), _c(0x0962): ("l", "ɪ"), _c(0x0963): ("l", "iː"),
    _c(0x0945): ("ɛ",), _c(0x0946): ("eː",), _c(0x0947): ("eː",), _c(0x0948): ("ɛː",),
    _c(0x0949): ("ɔ",), _c(0x094A): ("oː",), _c(0x094B): ("oː",), _c(0x094C): ("ɔː",),
}
# independent vowels -> phones
VOWELS = {
    _c(0x0904): ("eː",), _c(0x0905): ("ə",), _c(0x0906): ("aː",), _c(0x0907): ("ɪ",), _c(0x0908): ("iː",),
    _c(0x0909): ("ʊ",), _c(0x090A): ("uː",), _c(0x090B): ("ɾ", "ɪ"), _c(0x0960): ("ɾ", "iː"),
    _c(0x090C): ("l", "ɪ"), _c(0x0961): ("l", "iː"), _c(0x090D): ("ɛ",), _c(0x090E): ("eː",),
    _c(0x090F): ("eː",), _c(0x0910): ("ɛː",), _c(0x0911): ("ɔ",), _c(0x0912): ("oː",), _c(0x0913): ("oː",),
    _c(0x0914): ("ɔː",),
}
PUNCT = {",": ",", _c(0x060C): ",", ".": ".", _c(0x0964): ".", _c(0x0965): ".", "|": ".", _c(0x2026): ".",
         "?": "?", "!": "!", ";": ";", ":": ":", "-": "-", _c(0x2013): "-", _c(0x2014): "-"}

VOWEL_PHONES = ("ə", "aː", "ɪ", "iː", "ʊ", "uː", "eː", "ɛː", "oː", "ɔː", "ɛ", "ɔ")
# vowel -> its nasal vowel (short and long i/u share ĩ/ũ, as in eSpeak hi)
NASALISE = {"ə": "ə̃", "ɪ": "ĩ", "ʊ": "ũ", "aː": "ã", "iː": "ĩ", "uː": "ũ", "eː": "ẽː", "ɛː": "ɛ̃", "oː": "õ",
            "ɔː": "ɔ̃", "ɛ": "ɛ̃", "ɔ": "ɔ̃"}
# homorganic nasal for an anusvara before a stop / affricate / nasal (by place)
HOMORGANIC = {}
for _nasal, _phones in (("ŋ", "k kʰ ɡ ɡʰ ŋ q x ɣ"), ("ɲ", "c cʰ ɟ ɟʰ ɲ"), ("ɳ", "ʈ ʈʰ ɖ ɖʰ ɳ ɽ ɽʰ"),
                        ("n", "t tʰ d dʰ n"), ("m", "p pʰ b bʰ m f")):
    for _p in _phones.split():
        HOMORGANIC[_p] = _nasal
CONSONANT_PHONES = tuple(sorted(set(CONSONANTS.values()) | set(NUKTA_CONSONANTS.values())))

# --------------------------------------------------------------------------------------------- inventory
# phone -> (IPA value, eSpeak NG hi phone(s) it corresponds to, example). Every symbol except "ə̃" is in the
# 181-symbol phone_inventory.json of the phoneme dataset (symbol_to_id).
INVENTORY = {
    # vowels
    "ə": ("ə", "ə ʌ", "अब"), "aː": ("aː", "aː", "आम"), "ɪ": ("ɪ", "ɪ", "इस"), "iː": ("iː", "iː i", "ईख, पानी"),
    "ʊ": ("ʊ", "ʊ", "उस"), "uː": ("uː", "uː u", "ऊन"), "eː": ("eː", "eː", "एक"), "ɛː": ("ɛː", "ɛː", "ऐसा"),
    "oː": ("oː", "oː", "ओर"), "ɔː": ("ɔː", "ɔː", "और"), "ɛ": ("æ~ɛ", "ɛ", "कॅनाडा (ॅ)"), "ɔ": ("ɒ~ɔ", "ɔ", "कॉलेज (ॉ)"),
    # nasal vowels
    "ə̃": ("ə̃", "ʌ n / ə n (eSpeak has no nasal schwa)", "हँसना, संसार"), "ã": ("ãː", "ã", "मां"), "ĩ": ("ĩː", "ĩ", "नहीं"), "ũ": ("ũː", "ũ", "हूं"), "ẽː": ("ẽː", "ẽː", "में"),
    "ɛ̃": ("ɛ̃ː", "ɛ̃", "हैं"), "õ": ("õː", "õ", "लोगों"), "ɔ̃": ("ɔ̃ː", "ɔ̃", "भौंरा"),
    # stops / affricates
    "k": ("k", "k kː", "कम"), "kʰ": ("kʰ", "kʰ", "खाना"), "ɡ": ("ɡ", "ɡ", "गाना"), "ɡʰ": ("ɡʱ", "ɡʰ", "घर"),
    "c": ("tʃ", "c cː", "चाय"), "cʰ": ("tʃʰ", "cʰ cʰcʰ", "छत"), "ɟ": ("dʒ", "ɟ", "जल"), "ɟʰ": ("dʒʱ", "ɟʰ", "झील"),
    "ʈ": ("ʈ", "ʈ ʈʈ", "टमाटर"), "ʈʰ": ("ʈʰ", "ʈʰ", "ठंड"), "ɖ": ("ɖ", "ɖ", "डर"), "ɖʰ": ("ɖʱ", "ɖʰ", "ढोल"),
    "t": ("t̪", "t tː", "तब"), "tʰ": ("t̪ʰ", "tʰ", "थाली"), "d": ("d̪", "d", "दिन"), "dʰ": ("d̪ʱ", "dʰ", "धन"),
    "p": ("p", "p pː", "पल"), "pʰ": ("pʰ", "pʰ", "फल"), "b": ("b", "b", "बस"), "bʰ": ("bʱ", "bʰ", "भारत"),
    "q": ("q", "q", "क़ानून"),
    # nasals
    "ŋ": ("ŋ", "ŋ", "पंखा"), "ɲ": ("ɲ", "ɲ", "चंचल"), "ɳ": ("ɳ", "ɳ", "कारण"), "n": ("n", "n", "नाम"),
    "m": ("m", "m", "मन"),
    # flaps / approximants / laterals
    "ɾ": ("ɾ", "ɾ r", "राम"), "ɽ": ("ɽ", "ɽ", "लड़का"), "ɽʰ": ("ɽʱ", "ɽ h", "पढ़ना"), "l": ("l", "l", "लाल"),
    "ɭ": ("ɭ", "ɭ", "ळ (Marathi loans)"), "j": ("j", "j", "यह"), "ʋ": ("ʋ", "ʋ w", "वह"),
    # fricatives
    "f": ("f", "f", "फ़िल्म"), "z": ("z", "z", "ज़रूर"), "ʒ": ("ʒ", "(none: झ़ rare)", "टेलीविझ़न"),
    "x": ("x", "x", "ख़बर"), "ɣ": ("ɣ", "ɣ", "ग़लत"), "ʃ": ("ʃ", "ʃ", "शाम"), "ʂ": ("ʂ~ʃ", "ʂ", "भाषा"),
    "s": ("s", "s", "सब"), "h": ("ɦ", "h", "हम"),
}
# phone symbols are stored decomposed (NFD: "a" + U+0303), exactly as in the dataset's phone_tokens; never NFC them
NASALISE = {v: unicodedata.normalize("NFD", n) for v, n in NASALISE.items()}
INVENTORY = {unicodedata.normalize("NFD", k): v for k, v in INVENTORY.items()}
SYMBOLS = tuple(sorted(INVENTORY))  # phone symbols only; model input adds WORD_SEP and PUNCT_TOKENS
TOKENS = (WORD_SEP,) + PUNCT_TOKENS + SYMBOLS  # every token g2p() can emit

# whole-word overrides (NFC word -> space-separated phones). Kept small; each entry needs a reason.
EXCEPTIONS = MappingProxyType({})  # read-only: word_phones() caches its results


@dataclass
class G2PResult:
    tokens: list  # model input (= g2p(text))
    words: list = field(default_factory=list)  # Devanagari words, in order
    word_phones: list = field(default_factory=list)  # phones per word, aligned with `words`
    dropped: list = field(default_factory=list)  # non-Devanagari letters/digits/symbols that were not read
    g2p_version: str = G2P_VERSION


# ------------------------------------------------------------------------------------------- word level
def _parse(word):
    """Word -> list of items: ['C', phone] | ['V', phone, inherent] | ['N', chandrabindu] | ['H']."""
    items = []
    chars = [ch for ch in word if ch not in ZW]
    i, n = 0, len(chars)
    while i < n:
        ch = chars[i]
        if ch in CONSONANTS:
            j = i + 1
            phone = CONSONANTS[ch]
            if j < n and chars[j] == NUKTA:
                phone = NUKTA_CONSONANTS.get(ch, phone)
                j += 1
            # conjunct specials
            if ch == _c(0x091C) and phone == "ɟ" and j + 1 < n and chars[j] == VIRAMA and chars[j + 1] == _c(0x091E):
                items.append(["C", "ɡ"])  # ज्ञ -> ɡ j
                chars[j + 1] = _c(0x092F)
                i = j + 1
                continue
            if ch == _c(0x0937) and items and items[-1] == ["C", "k"] and i >= 2 and chars[i - 1] == VIRAMA:
                phone = "ʃ"  # क्ष -> k ʃ
            items.append(["C", phone])
            if j < n and chars[j] == VIRAMA:
                j += 1  # no vowel
            elif j < n and chars[j] in VOWEL_SIGNS:
                vs = VOWEL_SIGNS[chars[j]]
                for p in vs[:-1]:
                    items.append(["C", p])
                items.append(["V", vs[-1], False])
                j += 1
            else:
                items.append(["V", "ə", True])
            i = j
        elif ch in VOWELS:
            vs = VOWELS[ch]
            for p in vs[:-1]:
                items.append(["C", p])
            items.append(["V", vs[-1], False, True])  # 4th field: independent vowel letter
            i += 1
        elif ch in (ANUSVARA, CHANDRABINDU):
            if items and items[-1][0] == "V":
                items.append(["N", ch == CHANDRABINDU])
            i += 1
        elif ch == VISARGA:
            if items and items[-1][0] == "V":
                items.append(["H"])
            i += 1
        elif ch == OM:
            items += [["V", "oː", False], ["C", "m"]]
            i += 1
        else:  # stray nukta / virama / vowel sign, avagraha, other marks: not pronounced
            i += 1
    return items


def _delete_schwas(items):
    vowels = [k for k, it in enumerate(items) if it[0] == "V"]
    # 2. word-final schwa
    last = items[-1] if items else None
    if last and last[0] == "V" and last[2] and len(vowels) > 1:
        cons = items[-2][1] if len(items) >= 2 and items[-2][0] == "C" else None
        cluster = len(items) >= 3 and items[-3][0] == "C"
        if not (cluster and cons in ("j", "ɾ")):
            items.pop()
    # 3c. letter-name strings (acronyms written as one word, 3+ independent vowel letters): a schwa directly
    # before an independent vowel letter is dropped (ईएसआईसी, एलएएमवी); one hiatus (गई, मुंबई, वाकई) keeps it
    if sum(1 for it in items if len(it) > 3) >= 3:
        items = [it for k, it in enumerate(items)
                 if not (it[0] == "V" and it[2] and k + 1 < len(items) and len(items[k + 1]) > 3)]
    # 3. medial schwa, right to left; a nasal vowel (N not realised as a consonant) counts as the vowel before
    k = len(items) - 1
    while k >= 2:
        it = items[k]
        if (it[0] == "V" and it[2] and k + 2 < len(items) and items[k + 1][0] == "C" and items[k + 2][0] == "V"
                and items[k - 1][0] == "C" and _vowel_before(items, k - 2, items[k - 1][1])):
            del items[k]
        k -= 1
    return items


def _vowel_before(items, k, cons):
    """True if items[k] closes a vowel (V, or N realised as a nasal vowel). Rule 3b: also when items[k] is the
    first consonant of a two-consonant cluster after a vowel, the cluster ends in `cons` (not य/र/व, not a
    geminate) and the schwa is followed by the word-final suffix ता (स्वच्छता, उपलब्धता)."""
    kind = items[k][0]
    if kind == "V" or (kind == "N" and _nasal_consonant(items, k) is None):
        return True
    tail = items[k + 2:]  # the schwa, then the rest of the word
    return (kind == "C" and cons not in ("j", "ɾ", "ʋ") and k >= 1 and items[k - 1][0] == "V"
            and items[k][1] != items[k + 1][1]
            and [it[:2] for it in tail[1:3]] == [["C", "t"], ["V", "aː"]] and all(it[0] == "N" for it in tail[3:]))


def _nasal_consonant(items, k):
    """N item at k -> the nasal consonant it is realised as, or None when it nasalises the vowel before it."""
    it, prev = items[k], items[k - 1]
    if it[1] or prev[0] != "V" or prev[1] not in ("ə", "ɪ", "ʊ"):
        return None  # chandrabindu, or anusvara after a long vowel
    nxt = items[k + 1][1] if k + 1 < len(items) and items[k + 1][0] == "C" else None
    if nxt in HOMORGANIC:
        return HOMORGANIC[nxt]
    if nxt is None and k + 1 == len(items) and prev[1] == "ə":
        return "m"  # word-final anusvara after schwa (स्वयं)
    return None


def _realise(items):
    out = []
    for k, it in enumerate(items):
        kind = it[0]
        if kind in ("C", "V"):
            out.append(it[1])
        elif kind == "H":
            out.append("h")
        elif kind == "N":
            if not out or out[-1] not in NASALISE:
                continue
            cons = _nasal_consonant(items, k)
            if cons:
                out.append(cons)
            else:
                out[-1] = NASALISE[out[-1]]
    return out


# word-final compound members / suffixes whose two schwas stay (eval v1: वर्गीकरण, श्रीनगर, उदाहरण, विवरण, आगमन).
# The word is read as stem + member, each with the normal rules.
KEEP_SUFFIXES = ("करण", "नगर", "हरण", "वरण", "गमन", "वहन")


def _rules(*parts):
    """Schwa rules per part (stem, member), nasal realisation over the joined parts (संचरण -> s ə ɲ c ...)."""
    items = []
    for part in parts:
        items += _delete_schwas(_parse(part))
    return _realise(items)


@lru_cache(maxsize=65536)
def word_phones(word: str) -> tuple:
    """One Devanagari word (NFC) -> tuple of phones (no boundary/punctuation tokens)."""
    word = unicodedata.normalize("NFC", word)
    if word in EXCEPTIONS:
        return tuple(EXCEPTIONS[word].split())
    if len(word) > 3 and word.endswith("रण") and word[-3] in CONSONANTS and word[-4] not in (VIRAMA, NUKTA):
        return tuple(_rules(word[:-3], word[-3:]))  # -Cरण (आचरण, व्याकरण, आवरण): C ə ɾ ə ɳ
    for suf in KEEP_SUFFIXES:
        stem = word[:-len(suf)]
        if word.endswith(suf) and stem and stem[-1] not in (VIRAMA, NUKTA) and stem[-1] not in ZW:
            return tuple(_rules(stem, suf))
    return tuple(_rules(word))


# ------------------------------------------------------------------------------------- utterance level
def _is_word_char(ch):
    cp = ord(ch)
    return (0x0900 <= cp <= 0x097F and cp not in (0x0964, 0x0965, 0x0970) and not 0x0966 <= cp <= 0x096F) \
        or ch in ZW


_KNOWN = (set(CONSONANTS) | set(VOWELS) | set(VOWEL_SIGNS) | ZW
          | {VIRAMA, NUKTA, ANUSVARA, CHANDRABINDU, VISARGA, AVAGRAHA, OM})


def g2p_detail(text: str) -> G2PResult:
    """Utterance -> G2PResult (tokens, words, word_phones, dropped)."""
    text = unicodedata.normalize("NFC", text or "")
    entries, dropped, cur = [], [], []

    def flush():
        if cur:
            entries.append(("w", "".join(cur)))
            cur.clear()

    for ch in text:
        if _is_word_char(ch):
            cur.append(ch)
            if ch not in _KNOWN and unicodedata.category(ch)[0] in "LM":
                dropped.append(ch)  # Devanagari letter/mark outside the tables (ॲ, ॻ, ...): not read
            continue
        flush()
        if ch in PUNCT:
            entries.append(("p", PUNCT[ch]))
        elif not ch.isspace() and unicodedata.category(ch)[0] in "LNS":
            dropped.append(ch)  # Latin/other-script letters, digits, symbols: textnorm should have read them
    flush()

    tokens, words, wphones = [], [], []
    for kind, val in entries:
        if kind == "p":
            if tokens:
                tokens.append(val)
            continue
        phones = word_phones(val)
        if not phones:
            continue
        words.append(val)
        wphones.append(list(phones))
        if tokens and tokens[-1] != WORD_SEP:
            tokens.append(WORD_SEP)
        tokens.extend(phones)
    while tokens and tokens[-1] == WORD_SEP:
        tokens.pop()
    return G2PResult(tokens=tokens, words=words, word_phones=wphones, dropped=dropped)


def g2p(text: str) -> list:
    """Utterance (native Devanagari, textnorm output) -> model-input token list (phones, " ", punctuation)."""
    return g2p_detail(text).tokens


def g2p_string(text: str) -> str:
    """Lossless one-line form: tokens joined by single spaces, the word boundary written as "|"."""
    return to_string(g2p(text))


def to_string(tokens) -> str:
    return " ".join(STRING_WORD_SEP if t == WORD_SEP else t for t in tokens)


def parse_string(s: str) -> list:
    """Inverse of to_string / g2p_string."""
    return [WORD_SEP if t == STRING_WORD_SEP else t for t in s.split(" ") if t]
