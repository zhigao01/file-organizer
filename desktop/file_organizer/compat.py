from __future__ import annotations

"""可选依赖。缺少时降级，不阻止启动。"""

try:
    from pypinyin import lazy_pinyin as _lazy_pinyin
except ImportError:  # pragma: no cover - optional
    _lazy_pinyin = None

try:
    import xxhash as _xxhash
except ImportError:  # pragma: no cover - optional
    _xxhash = None

try:
    from send2trash import send2trash as _send2trash
except ImportError:  # pragma: no cover - optional
    _send2trash = None
