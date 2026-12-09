"""24 independently authored Python file-fix tasks.

Twelve implementation tasks (stub -> working function) and twelve repair tasks
(buggy function -> fixed). Tests are pytest functions. The set is authored for
this repo and does not reuse HumanEval or MBPP tasks.
"""
from __future__ import annotations

TASKS = [
    {
        "name": "count_vowels", "kind": "implement",
        "starter": '''def count_vowels(s):
    """Return the number of vowels (a,e,i,o,u) in s, case-insensitive."""
    raise NotImplementedError
''',
        "solution": '''def count_vowels(s):
    return sum(ch.lower() in "aeiou" for ch in s)
''',
        "tests": '''def test_count_vowels():
    assert count_vowels("Hello") == 2
    assert count_vowels("XYZ") == 0
    assert count_vowels("AEIOU") == 5
''',
        "failure": "NotImplementedError",
    },
    {
        "name": "reverse_words", "kind": "repair",
        "starter": '''def reverse_words(s):
    return s[::-1]
''',
        "solution": '''def reverse_words(s):
    return " ".join(reversed(s.split()))
''',
        "tests": '''def test_reverse_words():
    assert reverse_words("hello world") == "world hello"
    assert reverse_words("a b c") == "c b a"
    assert reverse_words("") == ""
''',
        "failure": "AssertionError: reverse_words('hello world') != 'world hello'",
    },
    {
        "name": "is_palindrome", "kind": "implement",
        "starter": '''def is_palindrome(s):
    """Return True if s reads the same forwards and backwards, ignoring
    spaces, punctuation and case."""
    raise NotImplementedError
''',
        "solution": '''def is_palindrome(s):
    clean = "".join(ch.lower() for ch in s if ch.isalnum())
    return clean == clean[::-1]
''',
        "tests": '''def test_is_palindrome():
    assert is_palindrome("A man a plan a canal Panama") is True
    assert is_palindrome("hello") is False
    assert is_palindrome("") is True
''',
        "failure": "NotImplementedError",
    },
    {
        "name": "clamp", "kind": "repair",
        "starter": '''def clamp(x, lo, hi):
    return max(lo, min(lo, x))
''',
        "solution": '''def clamp(x, lo, hi):
    return max(lo, min(hi, x))
''',
        "tests": '''def test_clamp():
    assert clamp(5, 0, 10) == 5
    assert clamp(-1, 0, 10) == 0
    assert clamp(11, 0, 10) == 10
''',
        "failure": "AssertionError: clamp(11, 0, 10) != 10",
    },
    {
        "name": "mean", "kind": "repair",
        "starter": '''def mean(values):
    return sum(values) / (len(values) + 1)
''',
        "solution": '''def mean(values):
    if not values:
        return 0.0
    return sum(values) / len(values)
''',
        "tests": '''def test_mean():
    assert mean([1, 2, 3]) == 2.0
    assert mean([]) == 0.0
    assert mean([5]) == 5.0
''',
        "failure": "AssertionError: mean([1, 2, 3]) != 2.0",
    },
    {
        "name": "median", "kind": "implement",
        "starter": '''def median(values):
    """Return the median of a list of numbers, or 0 for an empty list."""
    raise NotImplementedError
''',
        "solution": '''def median(values):
    if not values:
        return 0
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2
''',
        "tests": '''def test_median():
    assert median([3, 1, 2]) == 2
    assert median([1, 2, 3, 4]) == 2.5
    assert median([]) == 0
''',
        "failure": "NotImplementedError",
    },
    {
        "name": "dedupe", "kind": "repair",
        "starter": '''def dedupe(values):
    return list(set(values))
''',
        "solution": '''def dedupe(values):
    seen = set()
    out = []
    for value in values:
        if value not in seen:
            seen.add(value)
            out.append(value)
    return out
''',
        "tests": '''def test_dedupe():
    assert dedupe([3, 1, 3, 2, 1]) == [3, 1, 2]
    assert dedupe([]) == []
''',
        "failure": "AssertionError: dedupe([3, 1, 3, 2, 1]) != [3, 1, 2]",
    },
    {
        "name": "chunk", "kind": "repair",
        "starter": '''def chunk(items, size):
    return [items[i:i + size] for i in range(0, len(items), size + 1)]
''',
        "solution": '''def chunk(items, size):
    return [items[i:i + size] for i in range(0, len(items), size)]
''',
        "tests": '''def test_chunk():
    assert chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]
    assert chunk([], 2) == []
    assert chunk([1], 2) == [[1]]
''',
        "failure": "AssertionError: chunk([1, 2, 3, 4, 5], 2) != [[1, 2], [3, 4], [5]]",
    },
    {
        "name": "flatten_once", "kind": "implement",
        "starter": '''def flatten_once(nested):
    """Flatten one level of a list of lists."""
    raise NotImplementedError
''',
        "solution": '''def flatten_once(nested):
    return [item for sub in nested for item in sub]
''',
        "tests": '''def test_flatten_once():
    assert flatten_once([[1, 2], [3], []]) == [1, 2, 3]
    assert flatten_once([]) == []
''',
        "failure": "NotImplementedError",
    },
    {
        "name": "word_freq", "kind": "repair",
        "starter": '''def word_freq(text):
    counts = {}
    for ch in text.lower():
        counts[ch] = counts.get(ch, 0) + 1
    return counts
''',
        "solution": '''def word_freq(text):
    counts = {}
    for word in text.lower().split():
        counts[word] = counts.get(word, 0) + 1
    return counts
''',
        "tests": '''def test_word_freq():
    assert word_freq("a b a") == {"a": 2, "b": 1}
    assert word_freq("") == {}
''',
        "failure": "AssertionError: word_freq('a b a') != {'a': 2, 'b': 1}",
    },
    {
        "name": "parse_kv", "kind": "repair",
        "starter": '''def parse_kv(line):
    return dict(part.split("=") for part in line.split(","))
''',
        "solution": '''def parse_kv(line):
    if not line.strip():
        return {}
    out = {}
    for part in line.split(";"):
        key, value = part.split("=", 1)
        out[key.strip()] = value.strip()
    return out
''',
        "tests": '''def test_parse_kv():
    assert parse_kv("a=1; b=2") == {"a": "1", "b": "2"}
    assert parse_kv("") == {}
''',
        "failure": "AssertionError: parse_kv('a=1; b=2') != {'a': '1', 'b': '2'}",
    },
    {
        "name": "to_seconds", "kind": "repair",
        "starter": '''def to_seconds(text):
    hours, minutes, seconds = map(int, text.split(":"))
    return hours * 60 + minutes * 60 + seconds
''',
        "solution": '''def to_seconds(text):
    hours, minutes, seconds = map(int, text.split(":"))
    return hours * 3600 + minutes * 60 + seconds
''',
        "tests": '''def test_to_seconds():
    assert to_seconds("01:02:03") == 3723
    assert to_seconds("00:00:10") == 10
''',
        "failure": "AssertionError: to_seconds('01:02:03') != 3723",
    },
    {
        "name": "is_leap", "kind": "repair",
        "starter": '''def is_leap(year):
    return year % 4 == 0
''',
        "solution": '''def is_leap(year):
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
''',
        "tests": '''def test_is_leap():
    assert is_leap(2024) is True
    assert is_leap(1900) is False
    assert is_leap(2000) is True
    assert is_leap(2023) is False
''',
        "failure": "AssertionError: is_leap(1900) is not False",
    },
    {
        "name": "days_in_month", "kind": "implement",
        "starter": '''def days_in_month(year, month):
    """Return the number of days in a month, accounting for leap years."""
    raise NotImplementedError
''',
        "solution": '''def days_in_month(year, month):
    lengths = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    if month == 2 and year % 4 == 0 and (year % 100 != 0 or year % 400 == 0):
        return 29
    return lengths[month - 1]
''',
        "tests": '''def test_days_in_month():
    assert days_in_month(2024, 2) == 29
    assert days_in_month(2023, 2) == 28
    assert days_in_month(2024, 4) == 30
    assert days_in_month(2024, 12) == 31
''',
        "failure": "NotImplementedError",
    },
    {
        "name": "binary_search", "kind": "repair",
        "starter": '''def binary_search(values, target):
    lo, hi = 0, len(values) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if values[mid] == target:
            return mid
        if values[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
''',
        "solution": '''def binary_search(values, target):
    lo, hi = 0, len(values) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if values[mid] == target:
            return mid
        if values[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
''',
        "tests": '''def test_binary_search():
    assert binary_search([1, 3, 5, 7], 5) == 2
    assert binary_search([1], 1) == 0
    assert binary_search([1, 3], 3) == 1
    assert binary_search([1, 3], 2) == -1
''',
        "failure": "AssertionError: binary_search([1], 1) != 0",
    },
    {
        "name": "merge_sorted", "kind": "implement",
        "starter": '''def merge_sorted(a, b):
    """Merge two sorted lists into one sorted list."""
    raise NotImplementedError
''',
        "solution": '''def merge_sorted(a, b):
    out = []
    i = j = 0
    while i < len(a) and j < len(b):
        if a[i] <= b[j]:
            out.append(a[i])
            i += 1
        else:
            out.append(b[j])
            j += 1
    out.extend(a[i:])
    out.extend(b[j:])
    return out
''',
        "tests": '''def test_merge_sorted():
    assert merge_sorted([1, 3], [2, 4]) == [1, 2, 3, 4]
    assert merge_sorted([], [1]) == [1]
    assert merge_sorted([1, 1], [1]) == [1, 1, 1]
''',
        "failure": "NotImplementedError",
    },
    {
        "name": "run_length_encode", "kind": "repair",
        "starter": '''def run_length_encode(s):
    if not s:
        return ""
    out = []
    count = 1
    for i in range(1, len(s)):
        if s[i] == s[i - 1]:
            count += 1
        else:
            out.append(s[i - 1] + str(count))
            count = 1
    out.append(s[-1] + str(count))
    return "".join(out)
''',
        "solution": '''def run_length_encode(s):
    if not s:
        return ""
    out = []
    count = 1
    for i in range(1, len(s)):
        if s[i] == s[i - 1]:
            count += 1
        else:
            out.append(str(count) + s[i - 1])
            count = 1
    out.append(str(count) + s[-1])
    return "".join(out)
''',
        "tests": '''def test_run_length_encode():
    assert run_length_encode("aaabbc") == "3a2b1c"
    assert run_length_encode("") == ""
    assert run_length_encode("a") == "1a"
''',
        "failure": "AssertionError: run_length_encode('aaabbc') != '3a2b1c'",
    },
    {
        "name": "run_length_decode", "kind": "implement",
        "starter": '''def run_length_decode(s):
    """Decode strings such as '3a2b1c' into 'aaabbc'."""
    raise NotImplementedError
''',
        "solution": '''def run_length_decode(s):
    out = []
    count = ""
    for ch in s:
        if ch.isdigit():
            count += ch
        else:
            out.append(ch * int(count))
            count = ""
    return "".join(out)
''',
        "tests": '''def test_run_length_decode():
    assert run_length_decode("3a2b1c") == "aaabbc"
    assert run_length_decode("") == ""
    assert run_length_decode("10a") == "aaaaaaaaaa"
''',
        "failure": "NotImplementedError",
    },
    {
        "name": "safe_div", "kind": "repair",
        "starter": '''def safe_div(a, b):
    return a / b
''',
        "solution": '''def safe_div(a, b):
    if b == 0:
        return 0.0
    return a / b
''',
        "tests": '''def test_safe_div():
    assert safe_div(6, 3) == 2
    assert safe_div(1, 0) == 0
    assert safe_div(-4, 2) == -2
''',
        "failure": "ZeroDivisionError: division by zero",
    },
    {
        "name": "slugify", "kind": "repair",
        "starter": '''def slugify(text):
    return text.lower().replace(" ", "-")
''',
        "solution": '''import re


def slugify(text):
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")
''',
        "tests": '''def test_slugify():
    assert slugify("Hello, World!") == "hello-world"
    assert slugify("  A  B  ") == "a-b"
    assert slugify("C++") == "c"
''',
        "failure": "AssertionError: slugify('Hello, World!') != 'hello-world'",
    },
    {
        "name": "top_k", "kind": "implement",
        "starter": '''def top_k(values, k):
    """Return the k largest values in descending order."""
    raise NotImplementedError
''',
        "solution": '''def top_k(values, k):
    return sorted(values, reverse=True)[:k]
''',
        "tests": '''def test_top_k():
    assert top_k([3, 1, 2], 2) == [3, 2]
    assert top_k([], 3) == []
    assert top_k([1], 0) == []
''',
        "failure": "NotImplementedError",
    },
    {
        "name": "validate_email", "kind": "repair",
        "starter": '''def validate_email(text):
    return "@" in text
''',
        "solution": '''import re


def validate_email(text):
    return bool(re.fullmatch(r"[^@\\s]+@[^@\\s]+\\.[^@\\s]+", text))
''',
        "tests": '''def test_validate_email():
    assert validate_email("a@b.com") is True
    assert validate_email("a@b") is False
    assert validate_email("a b@c.com") is False
    assert validate_email("a@@b.com") is False
''',
        "failure": "AssertionError: validate_email('a@b') is not False",
    },
    {
        "name": "fib", "kind": "repair",
        "starter": '''def fib(n):
    if n <= 1:
        return n
    return fib(n - 1)
''',
        "solution": '''def fib(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a
''',
        "tests": '''def test_fib():
    assert fib(0) == 0
    assert fib(1) == 1
    assert fib(5) == 5
    assert fib(10) == 55
''',
        "failure": "AssertionError: fib(5) != 5",
    },
    {
        "name": "normalize_scores", "kind": "repair",
        "starter": '''def normalize_scores(values):
    low, high = min(values), max(values)
    return [(value - low) / (high - low) for value in values]
''',
        "solution": '''def normalize_scores(values):
    if not values:
        return []
    low, high = min(values), max(values)
    if high == low:
        return [0.0 for _ in values]
    return [(value - low) / (high - low) for value in values]
''',
        "tests": '''def test_normalize_scores():
    assert normalize_scores([1, 2, 3]) == [0.0, 0.5, 1.0]
    assert normalize_scores([5, 5]) == [0.0, 0.0]
    assert normalize_scores([]) == []
''',
        "failure": "ZeroDivisionError: division by zero",
    },
]
