import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from extract import group_characters, order_line, tidy
from normalize import normalize_arabic


def place(items):
    """Lay characters out from right to left. Each item is (text, width)."""
    chars, right = [], 100.0
    for text, width in items:
        chars.append((text, right - width, right, 0.0))
        right -= width
    return chars


def read(items):
    return order_line(group_characters(place(items)))


def test_joined_lam_alef_is_put_back_in_order():
    assert read([("ع", 5), ("ا", 0), ("ل", 6), ("و", 4), ("ة", 4)]) == "علاوة"


def test_repeated_hamza_alef_is_dropped():
    chars = [("ا", 2), ("أ", 0), ("ل", 5), ("أ", 0), ("و", 4), ("س", 5), ("ط", 6)]
    assert read(chars) == "الأوسط"


def test_normal_al_is_left_alone():
    assert read([("ا", 2), ("ل", 3), ("ع", 5), ("ا", 2), ("م", 4)]) == "العام"


def test_numbers_keep_their_order_and_place():
    # On the page "2016" is drawn left to right, so its last digit is furthest right.
    line = [("ع", 5), ("ا", 2), ("م", 4), (" ", 2), ("6", 4), ("1", 4), ("0", 4), ("2", 4)]
    assert read(line) == "عام 2016"


def test_brackets_and_percent():
    line = [("ن", 4), (" ", 2), ("(", 2), ("7", 4), ("3", 4), ("%", 4), (")", 2)]
    assert read(line) == "ن (37%)"


def test_dropped_alef_is_restored():
    # The library removed the first alef of "الاستفادة"; the trace still has it.
    chars = [("ا", 244.1, 244.1, 0), ("ل", 238.3, 244.1, 0), ("س", 232.6, 238.9, 0)]
    assert order_line(group_characters(chars, [(244.1, 246.4, 0)])) == "الاس"
    assert order_line(group_characters(chars, [])) == "لاس"


def test_slanted_lam_alef():
    # In italic headings the boxes are wider, but alef and lam still end together.
    chars = [("ا", 339.1, 346.7, 0), ("أ", 339.1, 343.8, 0), ("ل", 332.0, 343.8, 0), ("أ", 332.4, 337.1, -7), ("و", 326.6, 337.0, 0)]
    assert order_line(group_characters(chars)) == "الأو"


def test_two_numbers_side_by_side_are_not_swapped():
    # "2026" then page number "10", reading from the right.
    line = [("6", 4), ("2", 4), ("0", 4), ("2", 4), (" ", 2), ("0", 4), ("1", 4), (" ", 2), ("م", 4)]
    assert read(line) == "2026 10 م"


def test_ranges_read_from_the_right():
    # In Arabic "2019-2024" is drawn with 2019 on the right.
    line = [(c, 4) for c in "9102-4202"] + [(" ", 2), ("م", 4)]
    assert read(line) == "2019-2024 م"


def test_minus_sign_goes_before_the_number():
    line = [("م", 4), (" ", 2)] + [(c, 4) for c in "5.1-"] + [(" ", 2)] + [(c, 4) for c in "2.3"]
    assert read(line) == "م -1.5 3.2"


def test_english_names_keep_their_order():
    line = [("م", 4), (" ", 2)] + [(c, 4) for c in "91-DIVOC"]
    assert read(line) == "م COVID-19"


def test_number_rows_follow_the_arabic_column_order():
    line = [("9", 4), (".", 2), ("1", 4), (" ", 20), ("4", 4), (".", 2), ("3", 4)]
    assert read(line) == "1.9 3.4"


def test_gap_becomes_a_space():
    chars = [("م", 90, 95, 0), ("3", 20, 24, 0)]
    assert order_line(group_characters(chars)) == "م 3"


def test_tidy_removes_extra_spaces():
    assert tidy("a   b \n\n\n\n c") == "a b\n\nc"


def test_normalize():
    assert normalize_arabic("الأُولـــى") == "الاولي"
    assert normalize_arabic("إلى") == "الي"
    assert normalize_arabic("GDP 2024") == "GDP 2024"
