"""Multilingual music intent parser supporting Kannada, Hindi, and English.

Handles native scripts and common romanized phrases without relying on
brittle exact-string matching. Produces strictly validated action proposals
— NEVER executes device operations directly.
"""

from dataclasses import dataclass
import re

from app.schemas.music import MusicActionParameters, MusicIntentType

_STOP_RE = re.compile(
    r"(ಹಾಡು\s*ನಿಲ್ಲಿಸು|ಹಾಡು\s*ಬಂದ್\s*ಮಾಡು|ಮ್ಯೂಸಿಕ್\s*ನಿಲ್ಲಿಸು"
    r"|haadu\s+nillisu|haadu\s+band\s+maadu|gaana\s+band\s+karo|gaana\s+rok\s+do"
    r"|गाना\s*बंद\s*करो|गाना\s*रोको|संगीत\s*बंद\s*करो"
    r"|\b(stop\s+(the\s+)?(music|song|bhajan|audio)|turn\s+off\s+(the\s+)?music)\b)",
    re.I,
)

_PAUSE_RE = re.compile(
    r"(ಪಾಸ್\s*ಮಾಡು|ಸ್ವಲ್ಪ\s*ನಿಲ್ಲಿಸು|gaana\s+pause|pause\s+karo"
    r"|\b(pause\s+(the\s+)?(music|song|bhajan|track)|hold\s+the\s+music)\b)",
    re.I,
)

_RESUME_RE = re.compile(
    r"(ಮತ್ತೆ\s*ಹಾಕು|ಮುಂದುವರಿಸು|phir\s+se\s+chalao|resume\s+karo"
    r"|फिर\s*से\s*चलाओ|आगे\s*चलाओ"
    r"|\b(resume\s+(the\s+)?(music|song|track)|unpause|continue\s+playing)\b)",
    re.I,
)

_NEXT_RE = re.compile(
    r"(ಮುಂದಿನ\s*ಹಾಡು|ಬೇರೆ\s*ಹಾಡು|mundina\s+haadu|next\s+haadu|agla\s+gaana"
    r"|अगला\s*गाना|दूसरा\s*गाना"
    r"|\b(next\s+(song|track|bhajan)|skip\s+(this\s+)?(song|track))\b)",
    re.I,
)

_PREV_RE = re.compile(
    r"(ಹಿಂದಿನ\s*ಹಾಡು|hindina\s+haadu|pichla\s+gaana|पिछला\s*गाना"
    r"|\b(previous\s+(song|track)|last\s+song|go\s+back\s+(a\s+)?song)\b)",
    re.I,
)

_VOL_UP_RE = re.compile(
    r"(ವॉल್ಯೂಮ್\s*ಜಾಸ್ತಿ|ವಾಲ್ಯೂಮ್\s*ಜಾಸ್ತಿ|ಸೌಂಡ್\s*ಜಾಸ್ತಿ"
    r"|volume\s+(swalpa\s+)?jaasti|sound\s+jaasti|awaaz\s+badhao|volume\s+badhao"
    r"|आवाज़\s*बढ़ाओ|वॉल्यूम\s*बढ़ाओ"
    r"|\b(increase\s+(the\s+)?volume|turn\s+(it|the\s+volume)\s+up|louder|volume\s+up)\b)",
    re.I,
)

_VOL_DOWN_RE = re.compile(
    r"(ವಾಲ್ಯೂಮ್\s*ಕಡಿಮೆ|ಸೌಂಡ್\s*ಕಡಿಮೆ|volume\s+(swalpa\s+)?kadime|awaaz\s+kam|volume\s+kam"
    r"|आवाज़\s*कम\s*करो|वॉल्यूम\s*कम\s*करो"
    r"|\b(decrease\s+(the\s+)?volume|lower\s+(the\s+)?volume|turn\s+(it|the\s+volume)\s+down|softer|volume\s+down)\b)",
    re.I,
)

_PLAY_TRIGGER_RE = re.compile(
    r"(ಹಾಡು\s*ಹಾಕು|ಭಜನೆ\s*ಹಾಕು|ಹಾಡು\s*ಪ್ಲೇ\s*ಮಾಡು|haadu\s+haaku|play\s+maadu|gaana\s+chalao|bhajan\s+chalao|gaana\s+sunao"
    r"|गाना\s*चलाओ|भजन\s*चलाओ|गाना\s*सुनाओ|भजन\s*सुनाओ|बजाओ"
    r"|\b(play|put\s+on|listen\s+to)\b)",
    re.I,
)

_DEVOTIONAL_RE = re.compile(
    r"(ಭಕ್ತಿ|ಭಜನೆ|ದೇವರ\s*ಹಾಡು|bhakti|bhajan|devotional|aarti|stotram|भक्ति|भजन|आरती|भगवान)",
    re.I,
)

_OLD_RE = re.compile(r"(ಹಳೆ|ಹಳೆಯ|old|classic|retro|purana|purane|पुराना|पुराने)", re.I)

_LANG_MAP = [
    (re.compile(r"(ಕನ್ನಡ|kannada|कन्नड़)", re.I), "kn-IN"),
    (re.compile(r"(हिंदी|हिन्दी|hindi|ಹಿಂದಿ)", re.I), "hi-IN"),
    (re.compile(r"(english|ಇಂಗ್ಲಿಷ್|अंग्रेज़ी)", re.I), "en-IN"),
]

_SONG_EXTRACT_EN = re.compile(
    r"(?:play|put\s+on)\s+(?:the\s+song\s+)?(.+?)(?:\s+song|\s+please|\s*$)",
    re.I,
)


@dataclass(frozen=True)
class DetectedMusicIntent:
    intent: MusicIntentType
    parameters: MusicActionParameters
    source_utterance: str


def _detect_language_pref(text: str) -> str | None:
    for pattern, code in _LANG_MAP:
        if pattern.search(text):
            return code
    return None


def detect_music_intent(transcript: str) -> DetectedMusicIntent | None:
    """Parse a natural-language utterance into a validated music action proposal."""
    text = transcript.strip()
    if not text:
        return None

    # Ignore pure greetings/questions that merely mention words like "song" without a request.
    if _STOP_RE.search(text):
        return DetectedMusicIntent("STOP_MUSIC", MusicActionParameters(), text)
    if _PAUSE_RE.search(text):
        return DetectedMusicIntent("PAUSE_MUSIC", MusicActionParameters(), text)
    if _RESUME_RE.search(text):
        return DetectedMusicIntent("RESUME_MUSIC", MusicActionParameters(), text)
    if _NEXT_RE.search(text):
        return DetectedMusicIntent("NEXT_TRACK", MusicActionParameters(), text)
    if _PREV_RE.search(text):
        return DetectedMusicIntent("PREVIOUS_TRACK", MusicActionParameters(), text)
    if _VOL_UP_RE.search(text):
        return DetectedMusicIntent(
            "ADJUST_VOLUME",
            MusicActionParameters(volume_direction="up", volume_delta=15),
            text,
        )
    if _VOL_DOWN_RE.search(text):
        return DetectedMusicIntent(
            "ADJUST_VOLUME",
            MusicActionParameters(volume_direction="down", volume_delta=-15),
            text,
        )

    if not _PLAY_TRIGGER_RE.search(text):
        return None

    lang_pref = _detect_language_pref(text)
    is_devotional = bool(_DEVOTIONAL_RE.search(text))
    is_old = bool(_OLD_RE.search(text))

    # Category request (devotional / old classics / generic music)
    if is_devotional or is_old:
        category = "devotional" if is_devotional else "old_classics"
        return DetectedMusicIntent(
            "PLAY_MUSIC_CATEGORY",
            MusicActionParameters(
                language=lang_pref,
                category=category,
                devotional=is_devotional,
            ),
            text,
        )

    # Check if a specific artist was requested ("songs by ...")
    artist_match = re.search(r"\b(?:songs?\s+by|music\s+by)\s+([a-zA-Z\s]{2,40})", text, re.I)
    if artist_match:
        return DetectedMusicIntent(
            "PLAY_ARTIST",
            MusicActionParameters(
                artist=artist_match.group(1).strip(),
                language=lang_pref,
            ),
            text,
        )

    # Specific song title extraction
    title: str | None = None
    m_en = _SONG_EXTRACT_EN.search(text)
    if m_en:
        cand = m_en.group(1).strip(" .,!?\"'")
        # Filter out vague generic phrases & Kannada/Hindi verb suffixes (e.g. "play maadu")
        if cand.lower() not in {
            "music", "a song", "songs", "some music", "something", "a", "it",
            "maadu", "maadi", "karo", "kijiye", "haaku", "chalao", "sunao",
        }:
            title = cand
    if title is None:
        # Remove trigger words for Kannada/Hindi transliterated song titles
        cleaned = _PLAY_TRIGGER_RE.sub("", text)
        cleaned = re.sub(r"\b(sakhie|antha|ondu|ek|mujhe|please|haadu|gaana)\b", "", cleaned, flags=re.I)
        cleaned = cleaned.strip(" .,!?\"'")
        if len(cleaned) >= 2:
            title = cleaned

    if title:
        return DetectedMusicIntent(
            "PLAY_SONG",
            MusicActionParameters(song_title=title, language=lang_pref),
            text,
        )

    return DetectedMusicIntent(
        "UNKNOWN_MUSIC_REQUEST",
        MusicActionParameters(language=lang_pref),
        text,
    )


def build_music_reply(intent: DetectedMusicIntent, language_code: str) -> str:
    """Short, warm announcement BEFORE Android reports actual playback start."""
    it = intent.intent
    if it in ("PLAY_SONG", "PLAY_MUSIC_CATEGORY", "PLAY_ARTIST"):
        if language_code == "kn-IN":
            return "ಅಮ್ಮಾ, ನಿಮಗಾಗಿ ಹಾಡನ್ನು ಹುಡುಕಿ ಹಾಕುತ್ತಿದ್ದೇನೆ."
        if language_code == "hi-IN":
            return "अम्मा, मैं आपके लिए गाना ढूँढकर चला रही हूँ।"
        return "Sure Amma, looking for that music on your phone now."
    if it == "PAUSE_MUSIC":
        if language_code == "kn-IN":
            return "ಸರಿ ಅಮ್ಮಾ, ಹಾಡನ್ನು ನಿಲ್ಲಿಸುತ್ತಿದ್ದೇನೆ."
        if language_code == "hi-IN":
            return "ठीक है अम्मा, गाना रोक रही हूँ।"
        return "Pausing the music now, Amma."
    if it == "RESUME_MUSIC":
        if language_code == "kn-IN":
            return "ಸರಿ ಅಮ್ಮಾ, ಮತ್ತೆ ಹಾಡನ್ನು ಮುಂದುವರಿಸುತ್ತೇನೆ."
        if language_code == "hi-IN":
            return "ठीक है अम्मा, गाना फिर से चला रही हूँ।"
        return "Resuming your music now, Amma."
    if it == "STOP_MUSIC":
        if language_code == "kn-IN":
            return "ಸರಿ ಅಮ್ಮಾ, ಹಾಡನ್ನು ಬಂದ್ ಮಾಡುತ್ತಿದ್ದೇನೆ."
        if language_code == "hi-IN":
            return "ठीक है अम्मा, गाना बंद कर रही हूँ।"
        return "Stopping the music now, Amma."
    if it == "NEXT_TRACK":
        if language_code == "kn-IN":
            return "ಸರಿ ಅಮ್ಮಾ, ಮುಂದಿನ ಹಾಡು ಹಾಕುತ್ತಿದ್ದೇನೆ."
        if language_code == "hi-IN":
            return "ठीक है अम्मा, अगला गाना चला रही हूँ।"
        return "Skipping to the next song, Amma."
    if it == "PREVIOUS_TRACK":
        if language_code == "kn-IN":
            return "ಸರಿ ಅಮ್ಮಾ, ಹಿಂದಿನ ಹಾಡು ಹಾಕುತ್ತಿದ್ದೇನೆ."
        if language_code == "hi-IN":
            return "ठीक है अम्मा, पिछला गाना चला रही हूँ।"
        return "Going back to the previous song, Amma."
    if it == "ADJUST_VOLUME":
        up = intent.parameters.volume_direction == "up"
        if language_code == "kn-IN":
            return "ವಾಲ್ಯೂಮ್ ಸ್ವಲ್ಪ ಜಾಸ್ತಿ ಮಾಡುತ್ತಿದ್ದೇನೆ." if up else "ವಾಲ್ಯೂಮ್ ಸ್ವಲ್ಪ ಕಡಿಮೆ ಮಾಡುತ್ತಿದ್ದೇನೆ."
        if language_code == "hi-IN":
            return "आवाज़ थोड़ी बढ़ा रही हूँ।" if up else "आवाज़ थोड़ी कम कर रही हूँ।"
        return "Turning the volume up slightly, Amma." if up else "Turning the volume down slightly, Amma."

    if language_code == "kn-IN":
        return "ಅಮ್ಮಾ, ಯಾವ ಹಾಡು ಕೇಳಬೇಕು ಎಂದು ಮತ್ತೊಮ್ಮೆ ಹೇಳುತ್ತೀರಾ?"
    if language_code == "hi-IN":
        return "अम्मा, आप कौन सा गाना सुनना चाहती हैं? एक बार फिर बताइए।"
    return "Which song would you like me to play, Amma? Please tell me the name once more."
