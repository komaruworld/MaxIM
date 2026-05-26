import json
from pathlib import Path


SETTINGS_NS = "settings"
LANG_KEY = "lang"
DEFAULT_LANG = "ru"
FALLBACK_LANG = "en"


class I18n:
    """Loads JSON language packs and formats translated strings."""

    def __init__(self, db, lang_dir=None):
        self.db = db
        self.lang_dir = Path(lang_dir or Path(__file__).resolve().parent / "lang")
        self._packs = {}
        self.reload()

    def reload(self):
        self._packs = {}
        if not self.lang_dir.exists():
            return

        for path in self.lang_dir.glob("*.json"):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                self._packs[path.stem] = data

    def available(self):
        return sorted(self._packs)

    def get_lang(self):
        lang = self.db.get(SETTINGS_NS, LANG_KEY, DEFAULT_LANG)
        return lang if lang in self._packs else DEFAULT_LANG

    def set_lang(self, lang):
        if lang not in self._packs:
            return False
        self.db.set(SETTINGS_NS, LANG_KEY, lang)
        return True

    def t(self, key, **kwargs):
        lang = self.get_lang()
        value = self._packs.get(lang, {}).get(key)
        if value is None:
            value = self._packs.get(FALLBACK_LANG, {}).get(key, key)

        if kwargs:
            try:
                return value.format(**kwargs)
            except Exception:
                return value

        return value
