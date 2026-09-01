"""Small shared text helpers used by both OCR line assembly and Excel export."""


def is_arabic_char(ch: str) -> bool:
    return "؀" <= ch <= "ۿ"
