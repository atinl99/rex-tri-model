"""Coder task specs, part 2 (25 verified Python functions)."""

PY_TASKS_2 = [
    (
        "chunk_list",
        "किसी list को दिए गए size के छोटे chunks में बाँटे (आखिरी chunk छोटा हो सकता है)",
        "kisi list ko diye gaye size ke chhote chunks me baante (last chunk chhota ho sakta hai)",
        "splits a list into chunks of the given size, with a possibly shorter final chunk",
        """def chunk_list(items, size):
    if size <= 0:
        raise ValueError("size must be positive")
    return [items[i:i + size] for i in range(0, len(items), size)]""",
        "assert chunk_list([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]\nassert chunk_list([], 3) == []\nassert chunk_list([1, 2], 5) == [[1, 2]]",
        "`range(0, len(items), size)` से हर chunk का start index मिलता है और slicing उस हिस्से को काट लेती है; `size <= 0` पर स्पष्ट error है।",
        "`range(0, len(items), size)` se har chunk ka start index milta hai aur slicing us hisse ko kaat leti hai; `size <= 0` par clear error hai.",
        "`range(0, len(items), size)` yields each chunk's start index and slicing extracts it; non-positive sizes raise `ValueError`.",
    ),
    (
        "filter_positive",
        "किसी list में से केवल positive numbers की नई list लौटाए",
        "kisi list me se sirf positive numbers ki nayi list return kare",
        "returns a new list containing only the positive numbers from a list",
        """def filter_positive(numbers):
    return [n for n in numbers if n > 0]""",
        "assert filter_positive([-2, 0, 3, 5]) == [3, 5]\nassert filter_positive([]) == []",
        "List comprehension हर number को जाँचती है और केवल `n > 0` वाले मान नई list में डालती है; शून्य positive नहीं गिना जाता।",
        "List comprehension har number ko check karti hai aur sirf `n > 0` wale values nayi list me daalti hai; zero positive nahi gina jata.",
        "A list comprehension keeps values where `n > 0`; zero is excluded because it is not positive.",
    ),
    (
        "mean",
        "किसी non-empty list का average (mean) लौटाए और खाली list पर `None`",
        "kisi non-empty list ka average (mean) return kare aur empty list par `None`",
        "returns the arithmetic mean of a non-empty list, or `None` for an empty list",
        """def mean(numbers):
    if not numbers:
        return None
    return sum(numbers) / len(numbers)""",
        "assert mean([2, 4, 6]) == 4\nassert mean([1, 2]) == 1.5\nassert mean([]) is None",
        "खाली list पर `None` लौटता है; वरना `sum(numbers)` को `len(numbers)` से भाग देकर float average मिलता है।",
        "Empty list par `None` return hota hai; warna `sum(numbers)` ko `len(numbers)` se divide karke float average milta hai.",
        "It returns `None` for an empty list; otherwise it divides `sum(numbers)` by `len(numbers)`.",
    ),
    (
        "median",
        "किसी non-empty list का median लौटाए और खाली list पर `None`",
        "kisi non-empty list ka median return kare aur empty list par `None`",
        "returns the median of a non-empty list, or `None` for an empty list",
        """def median(numbers):
    if not numbers:
        return None
    ordered = sorted(numbers)
    mid = len(ordered) // 2
    if len(ordered) % 2 == 0:
        return (ordered[mid - 1] + ordered[mid]) / 2
    return ordered[mid]""",
        "assert median([3, 1, 2]) == 2\nassert median([1, 2, 3, 4]) == 2.5\nassert median([]) is None",
        "List को sort करके बीच का index निकाला जाता है; odd length पर बीच वाला मान और even length पर बीच के दोनों का average लौटता है।",
        "List ko sort karke beech ka index nikala jata hai; odd length par beech wala value aur even length par beech ke dono ka average return hota hai.",
        "After sorting, an odd-length list returns its middle element and an even-length list returns the average of the two middle elements.",
    ),
    (
        "vowel_count",
        "किसी string में vowels (a, e, i, o, u) की संख्या लौटाए",
        "kisi string me vowels (a, e, i, o, u) ki ginti return kare",
        "counts the vowels (a, e, i, o, u) in a string, ignoring case",
        """def vowel_count(text):
    return sum(1 for ch in text.lower() if ch in "aeiou")""",
        "assert vowel_count('Hello World') == 3\nassert vowel_count('AEIOU') == 5\nassert vowel_count('xyz') == 0",
        "Text lowercase होता है और हर character जाँचा जाता है कि वह `aeiou` में है या नहीं; generator expression की गिनती `sum` करता है।",
        "Text lowercase hota hai aur har character check hota hai ki wo `aeiou` me hai ya nahi; generator expression ki ginti `sum` karta hai.",
        "It lowercases the text and sums one for every character found in `aeiou`.",
    ),
    (
        "extract_emails",
        "किसी text से सभी email addresses regex से निकालकर list लौटाए",
        "kisi text se saare email addresses regex se nikaal kar list return kare",
        "extracts all email addresses from a text with a regular expression and returns a list",
        """import re


def extract_emails(text):
    return re.findall(r"[\\w.+-]+@[\\w-]+\\.[\\w.-]+", text)""",
        "assert extract_emails('mail a@b.com or c.d@x.co') == ['a@b.com', 'c.d@x.co']\nassert extract_emails('no email here') == []",
        "`re.findall` दिए गए pattern से local part, `@`, domain और उसके बाद dot वाला हिस्सा ढूँढता है और सभी matches की list देता है।",
        "`re.findall` diye gaye pattern se local part, `@`, domain aur uske baad dot wala hissa dhoondhta hai aur saare matches ki list deta hai.",
        "`re.findall` finds every match of the local-part, `@`, and domain pattern and returns them as a list.",
    ),
    (
        "initials",
        "किसी पूरे नाम के हर word का पहला अक्षर uppercase में जोड़कर initials लौटाए",
        "kisi poore naam ke har word ka pehla letter uppercase me jod kar initials return kare",
        "returns the uppercase initials of every word in a full name",
        """def initials(full_name):
    return "".join(word[0].upper() for word in full_name.split())""",
        "assert initials('asha kumar rao') == 'AKR'\nassert initials('Ravi') == 'R'\nassert initials('  ') == ''",
        "`split()` से words निकलते हैं और हर word का पहला अक्षर uppercase करके बिना space जोड़ दिया जाता है।",
        "`split()` se words nikalte hain aur har word ka pehla letter uppercase karke bina space jod diya jata hai.",
        "`split()` yields the words and the first letter of each is uppercased and joined without spaces.",
    ),
    (
        "parse_query_string",
        "URL query string (जैसे 'a=1&b=2') को dictionary में बदले (हर key की पहली value ले)",
        "URL query string (jaise 'a=1&b=2') ko dictionary me badle (har key ki pehli value le)",
        "parses a URL query string like 'a=1&b=2' into a dictionary using each key's first value",
        """from urllib.parse import parse_qs


def parse_query_string(qs):
    parsed = parse_qs(qs, keep_blank_values=True)
    return {key: values[0] for key, values in parsed.items()}""",
        "assert parse_query_string('a=1&b=2') == {'a': '1', 'b': '2'}\nassert parse_query_string('a=1&a=2&b=') == {'a': '1', 'b': ''}",
        "`parse_qs` query string को key से list of values में बदलता है; खाली values बनाए रखने के लिए `keep_blank_values=True` है और हर key की पहली value उठाई जाती है।",
        "`parse_qs` query string ko key se list of values me badalta hai; blank values rakhne ke liye `keep_blank_values=True` hai aur har key ki pehli value li jati hai.",
        "`parse_qs` maps keys to lists of values; `keep_blank_values=True` preserves empty values and the first value of each key is kept.",
    ),
    (
        "sum_digits",
        "किसी integer के सभी digits का योग लौटाए (negative number पर भी positive digits का योग)",
        "kisi integer ke saare digits ka sum return kare (negative number par bhi digits ka positive sum)",
        "returns the sum of the digits of an integer, ignoring the minus sign",
        """def sum_digits(n):
    n = abs(n)
    total = 0
    while n > 0:
        total += n % 10
        n //= 10
    return total""",
        "assert sum_digits(123) == 6\nassert sum_digits(-905) == 14\nassert sum_digits(0) == 0",
        "`abs(n)` से sign हटता है; लूप `n % 10` से आखिरी digit जोड़ता है और `n //= 10` से वह digit हटाता है।",
        "`abs(n)` se sign hat jata hai; loop `n % 10` se last digit jodta hai aur `n //= 10` se wo digit hata deta hai.",
        "`abs(n)` drops the sign; the loop adds the last digit with `n % 10` and removes it with `n //= 10`.",
    ),
    (
        "gcd",
        "दो integers का greatest common divisor (GCD) लौटाए",
        "do integers ka greatest common divisor (GCD) return kare",
        "returns the greatest common divisor of two integers",
        """import math


def gcd(a, b):
    return math.gcd(a, b)""",
        "assert gcd(24, 36) == 12\nassert gcd(7, 13) == 1\nassert gcd(0, 5) == 5",
        "`math.gcd` दोनों संख्याओं का सबसे बड़ा सामान्य भाजक सीधे निकालता है; नकारात्मक संख्याओं पर भी result positive आता है।",
        "`math.gcd` dono numbers ka sabse bada common divisor seedha nikalta hai; negative numbers par bhi result positive aata hai.",
        "`math.gcd` computes the largest common divisor directly and returns a non-negative result.",
    ),
    (
        "lcm",
        "दो positive integers का least common multiple (LCM) लौटाए",
        "do positive integers ka least common multiple (LCM) return kare",
        "returns the least common multiple of two positive integers",
        """import math


def lcm(a, b):
    return abs(a * b) // math.gcd(a, b)""",
        "assert lcm(4, 6) == 12\nassert lcm(5, 7) == 35\nassert lcm(12, 18) == 36",
        "सूत्र `LCM = |a × b| ÷ GCD(a, b)` इस्तेमाल होता है, इसलिए पहले `gcd` निकालकर गुणनफल को उससे भाग दिया जाता है।",
        "Formula `LCM = |a × b| ÷ GCD(a, b)` use hota hai, isliye pehle `gcd` nikal kar product ko usse divide kiya jata hai.",
        "It uses the identity `lcm(a, b) = abs(a * b) // gcd(a, b)`.",
    ),
    (
        "transpose",
        "किसी matrix (list of lists) का transpose लौटाए",
        "kisi matrix (list of lists) ka transpose return kare",
        "returns the transpose of a matrix given as a list of row lists",
        """def transpose(matrix):
    if not matrix:
        return []
    return [list(row) for row in zip(*matrix)]""",
        "assert transpose([[1, 2, 3], [4, 5, 6]]) == [[1, 4], [2, 5], [3, 6]]\nassert transpose([]) == []",
        "`zip(*matrix)` पंक्तियों को column-वार समूहित करता है और हर tuple को list में बदल देता है; खाली matrix पर खाली list लौटती है।",
        "`zip(*matrix)` rows ko column-wise group karta hai aur har tuple ko list me badal deta hai; empty matrix par empty list return hoti hai.",
        "`zip(*matrix)` groups entries column-wise and each tuple is converted back to a list; an empty matrix returns an empty list.",
    ),
    (
        "running_total",
        "किसी list के cumulative (running) sums की नई list लौटाए",
        "kisi list ke cumulative (running) sums ki nayi list return kare",
        "returns a new list of cumulative running sums",
        """def running_total(numbers):
    result = []
    total = 0
    for n in numbers:
        total += n
        result.append(total)
    return result""",
        "assert running_total([1, 2, 3]) == [1, 3, 6]\nassert running_total([5, -2, 4]) == [5, 3, 7]\nassert running_total([]) == []",
        "`total` में हर number जोड़ा जाता है और उसी step का total नई list में append होता है, इसलिए हर element पहले elements का योग है।",
        "`total` me har number add hota hai aur usi step ka total nayi list me append hota hai, isliye har element pehle elements ka sum hai.",
        "It accumulates each number into `total` and appends the running value after every element.",
    ),
    (
        "count_occurrences",
        "किसी list में target कितनी बार आया है, वह संख्या लौटाए",
        "kisi list me target kitni baar aaya hai, wo ginti return kare",
        "returns how many times a target value appears in a list",
        """def count_occurrences(items, target):
    return sum(1 for item in items if item == target)""",
        "assert count_occurrences([1, 2, 1, 1], 1) == 3\nassert count_occurrences(['a', 'b'], 'c') == 0",
        "Generator expression हर matching item के लिए 1 देता है और `sum` उन्हें जोड़कर कुल गिनती लौटाता है; खाली list पर 0 मिलता है।",
        "Generator expression har matching item ke liye 1 deta hai aur `sum` unko jod kar total ginti return karta hai; empty list par 0 milta hai.",
        "A generator yields 1 for each match and `sum` counts them, returning 0 when there are none.",
    ),
    (
        "int_to_binary",
        "किसी non-negative integer को बिना '0b' prefix के binary string में बदले",
        "kisi non-negative integer ko bina '0b' prefix ke binary string me badle",
        "converts a non-negative integer to a binary string without the '0b' prefix",
        """def int_to_binary(n):
    if n < 0:
        raise ValueError("n must be non-negative")
    return bin(n)[2:]""",
        "assert int_to_binary(10) == '1010'\nassert int_to_binary(0) == '0'\nassert int_to_binary(7) == '111'",
        "`bin(n)` '0b' prefix के साथ string देता है, इसलिए `[2:]` से पहले दो characters हटाकर केवल binary digits लौटाए जाते हैं।",
        "`bin(n)` '0b' prefix ke saath string deta hai, isliye `[2:]` se pehle do characters hata kar sirf binary digits return hote hain.",
        "`bin(n)` includes a '0b' prefix, so `[2:]` strips those two characters and returns only the binary digits.",
    ),
    (
        "is_leap_year",
        "बताए कि कोई Gregorian year leap year है या नहीं",
        "bataye ki koi Gregorian year leap year hai ya nahi",
        "returns True if a Gregorian year is a leap year",
        """def is_leap_year(year):
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)""",
        "assert is_leap_year(2024) is True\nassert is_leap_year(1900) is False\nassert is_leap_year(2000) is True",
        "Leap year 4 से भाज्य होता है, लेकिन 100 से भाज्य हो तो 400 से भी भाज्य होना चाहिए; इसलिए 1900 नहीं और 2000 हाँ है।",
        "Leap year 4 se divisible hota hai, lekin 100 se divisible ho to 400 se bhi hona chahiye; isliye 1900 nahi aur 2000 haan hai.",
        "A year is a leap year when divisible by 4, except century years must also be divisible by 400.",
    ),
    (
        "celsius_to_fahrenheit",
        "Celsius तापमान को Fahrenheit में बदले और 1 दशमलव तक round करे",
        "Celsius temperature ko Fahrenheit me badle aur 1 decimal tak round kare",
        "converts Celsius to Fahrenheit and rounds the result to one decimal place",
        """def celsius_to_fahrenheit(c):
    return round(c * 9 / 5 + 32, 1)""",
        "assert celsius_to_fahrenheit(0) == 32.0\nassert celsius_to_fahrenheit(100) == 212.0\nassert celsius_to_fahrenheit(37) == 98.6",
        "सूत्र `F = C × 9/5 + 32` लगाकर result को `round(..., 1)` से एक दशमलव तक round किया जाता है।",
        "Formula `F = C × 9/5 + 32` lagakar result ko `round(..., 1)` se ek decimal tak round kiya jata hai.",
        "It applies `F = C * 9 / 5 + 32` and rounds the result to one decimal place.",
    ),
    (
        "fahrenheit_to_celsius",
        "Fahrenheit तापमान को Celsius में बदले और 1 दशमलव तक round करे",
        "Fahrenheit temperature ko Celsius me badle aur 1 decimal tak round kare",
        "converts Fahrenheit to Celsius and rounds the result to one decimal place",
        """def fahrenheit_to_celsius(f):
    return round((f - 32) * 5 / 9, 1)""",
        "assert fahrenheit_to_celsius(32) == 0.0\nassert fahrenheit_to_celsius(212) == 100.0\nassert fahrenheit_to_celsius(98.6) == 37.0",
        "पहले 32 घटाया जाता है, फिर `× 5/9` से Celsius मिलता है और `round(..., 1)` से एक दशमलव तक round होता है।",
        "Pehle 32 ghata ya jata hai, phir `× 5/9` se Celsius milta hai aur `round(..., 1)` se ek decimal tak round hota hai.",
        "It subtracts 32, multiplies by `5 / 9`, and rounds to one decimal place.",
    ),
    (
        "clamp",
        "किसी value को low और high की सीमा के अंदर रखे",
        "kisi value ko low aur high ki range ke andar rakhe",
        "clamps a value to the inclusive range between low and high",
        """def clamp(value, low, high):
    if value < low:
        return low
    if value > high:
        return high
    return value""",
        "assert clamp(5, 1, 10) == 5\nassert clamp(-3, 1, 10) == 1\nassert clamp(15, 1, 10) == 10",
        "अगर value `low` से छोटी है तो `low` और `high` से बड़ी है तो `high` लौटता है; बीच में हो तो value जैसी है वैसी ही लौटती है।",
        "Agar value `low` se chhoti hai to `low` aur `high` se badi hai to `high` return hota hai; beech me ho to value waise hi return hoti hai.",
        "If the value is below `low` it returns `low`, above `high` it returns `high`, otherwise it returns the value unchanged.",
    ),
    (
        "truncate_text",
        "किसी string को max_len से लंबी होने पर काटकर '...' जोड़े",
        "kisi string ko max_len se lambi hone par kaat kar '...' jode",
        "truncates a string longer than max_len to fit and appends three dots",
        """def truncate_text(text, max_len):
    if len(text) <= max_len:
        return text
    if max_len <= 3:
        return text[:max_len]
    return text[:max_len - 3] + "..." """,
        "assert truncate_text('hello', 10) == 'hello'\nassert truncate_text('hello world', 8) == 'hello...'\nassert truncate_text('hello', 3) == 'hel'",
        "अगर text पहले से छोटा है तो वही लौटता है; वरना आखिरी 3 जगह '...' के लिए रखकर पहले `max_len - 3` अक्षर लिए जाते हैं।",
        "Agar text pehle se chhota hai to wahi return hota hai; warna last 3 jagah '...' ke liye rakh kar pehle `max_len - 3` letters liye jate hain.",
        "Short strings are returned unchanged; otherwise the first `max_len - 3` characters are kept and '...' is appended.",
    ),
    (
        "top_k_frequent",
        "किसी list में सबसे ज़्यादा बार आने वाले k elements की list लौटाए",
        "kisi list me sabse zyada baar aane wale k elements ki list return kare",
        "returns the k most frequent elements in a list",
        """from collections import Counter


def top_k_frequent(words, k):
    counts = Counter(words)
    return [item for item, _count in counts.most_common(k)]""",
        "assert top_k_frequent(['a', 'b', 'a', 'c', 'a', 'b'], 2) == ['a', 'b']\nassert top_k_frequent([], 3) == []",
        "`Counter` हर element की गिनती रखता है और `most_common(k)` सबसे ज़्यादा बार आने वाले k items गिनती के घटते क्रम में देता है।",
        "`Counter` har element ki ginti rakhta hai aur `most_common(k)` sabse zyada baar aane wale k items ginti ke ghatte kram me deta hai.",
        "`Counter` counts occurrences and `most_common(k)` returns the k highest-frequency items.",
    ),
    (
        "prime_factors",
        "किसी integer n के prime factors की sorted list लौटाए (repetition के साथ)",
        "kisi integer n ke prime factors ki sorted list return kare (repetition ke saath)",
        "returns a sorted list of the prime factors of an integer n, including repeats",
        """def prime_factors(n):
    factors = []
    d = 2
    while d * d <= n:
        while n % d == 0:
            factors.append(d)
            n //= d
        d += 1
    if n > 1:
        factors.append(n)
    return factors""",
        "assert prime_factors(12) == [2, 2, 3]\nassert prime_factors(13) == [13]\nassert prime_factors(1) == []",
        "छोटे divisor `d` से बार-बार भाग देकर हर prime factor इकट्ठा किया जाता है; जब `d*d > n` हो जाए तो बचा हुआ `n` खुद prime होता है।",
        "Chhote divisor `d` se baar-baar divide karke har prime factor collect kiya jata hai; jab `d*d > n` ho jaye to bacha hua `n` khud prime hota hai.",
        "It repeatedly divides by the smallest divisor and appends each factor; when `d * d > n`, any remaining `n > 1` is prime.",
    ),
    (
        "simple_interest",
        "principal, rate और time से simple interest लौटाए (formula P × R × T / 100)",
        "principal, rate aur time se simple interest return kare (formula P × R × T / 100)",
        "computes simple interest from principal, annual rate percent, and time in years",
        """def simple_interest(principal, rate, years):
    return principal * rate * years / 100""",
        "assert simple_interest(1000, 10, 2) == 200.0\nassert simple_interest(500, 5, 1) == 25.0\nassert simple_interest(0, 8, 3) == 0.0",
        "Simple interest का सूत्र `P × R × T / 100` है, जहाँ rate प्रतिशत में और time सालों में है; भाग देने से float result मिलता है।",
        "Simple interest ka formula `P × R × T / 100` hai, jahan rate percent me aur time saalon me hai; divide karne se float result milta hai.",
        "It applies the formula `principal * rate * years / 100`.",
    ),
    (
        "days_in_month",
        "दिए गए year और month (1-12) के दिनों की संख्या लौटाए (leap year का ध्यान रखे)",
        "diye gaye year aur month (1-12) ke dinon ki sankhya return kare (leap year ka dhyan rakhe)",
        "returns the number of days in a month for a given year, handling leap years",
        """def days_in_month(year, month):
    if month < 1 or month > 12:
        raise ValueError("month must be 1-12")
    if month == 2:
        leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
        return 29 if leap else 28
    if month in (4, 6, 9, 11):
        return 30
    return 31""",
        "assert days_in_month(2024, 2) == 29\nassert days_in_month(2023, 2) == 28\nassert days_in_month(2024, 4) == 30\nassert days_in_month(2024, 1) == 31",
        "Feb के लिए leap-year नियम से 28 या 29 तय होता है; अप्रैल, जून, सितंबर और नवंबर में 30 दिन और बाकी महीनों में 31 दिन होते हैं।",
        "Feb ke liye leap-year rule se 28 ya 29 tay hota hai; April, June, September aur November me 30 din aur baaki months me 31 din hote hain.",
        "February uses the leap-year rule for 28 or 29 days; April, June, September and November have 30 days and the rest have 31.",
    ),
    (
        "is_armstrong",
        "बताए कि कोई non-negative integer Armstrong number है या नहीं (जैसे 153, 370)",
        "bataye ki koi non-negative integer Armstrong number hai ya nahi (jaise 153, 370)",
        "returns True if a non-negative integer is an Armstrong number (for example 153 or 370)",
        """def is_armstrong(n):
    if n < 0:
        return False
    digits = [int(ch) for ch in str(n)]
    power = len(digits)
    return sum(d ** power for d in digits) == n""",
        "assert is_armstrong(153) is True\nassert is_armstrong(370) is True\nassert is_armstrong(123) is False\nassert is_armstrong(0) is True",
        "हर digit को string से निकालकर digits की संख्या की घात तक बढ़ाया जाता है और योग मूल संख्या से तुलना होती है; 0 के लिए भी शर्त सही है।",
        "Har digit ko string se nikal kar digits ki sankhya ki power tak raise kiya jata hai aur sum original number se compare hota hai; 0 ke liye bhi condition sahi hai.",
        "Each digit is raised to the power of the digit count and the sum is compared with the original number.",
    ),
]
