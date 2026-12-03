"""Turkish-aware text folding for name matching."""
_ASCII = str.maketrans("ışğüöç", "isguoc")


def fold(text: str) -> str:
    """'Kadıköy İskelesi' -> 'kadikoy iskelesi'. Python's lower() mangles 'İ', so map it first."""
    return text.replace("İ", "i").replace("I", "ı").lower().translate(_ASCII).strip()
