import string

CHARS = string.ascii_letters + string.digits  # 62 characters: a-z, A-Z, 0-9


def encode(num: int) -> str:
    """
    Convert a number to Base62 string.
    Example: 12345 → "aB3xKz"

    Why Base62?
    - URL-safe (no special characters)
    - Compact (62^6 = 56 billion combinations in just 6 chars)
    - Human-readable (letters and numbers)
    """
    if num == 0:
        return CHARS[0]

    result = []
    while num > 0:
        result.append(CHARS[num % 62])
        num //= 62

    return "".join(reversed(result))


def decode(code: str) -> int:
    """
    Convert a Base62 string back to a number.
    Example: "aB3xKz" → 12345
    """
    result = 0
    for char in code:
        result = result * 62 + CHARS.index(char)
    return result
