"""Coder task specs, part 1 (25 verified Python functions).

Tuple layout:
  (fn, hi_desc, hing_desc, en_desc, code, tests, exp_hi, exp_hing, exp_en)
"""

PY_TASKS_1 = [
    (
        "add_numbers",
        "दो संख्याओं को जोड़कर परिणाम लौटाए",
        "do numbers ko add karke result return kare",
        "returns the sum of two numbers",
        """def add_numbers(a, b):
    return a + b""",
        "assert add_numbers(2, 3) == 5\nassert add_numbers(-1, 1) == 0",
        "यह फ़ंक्शन दोनों arguments को जोड़कर नया मान लौटाता है।",
        "Ye function dono arguments ko add karke result return karta hai.",
        "The function adds both arguments and returns the result.",
    ),
    (
        "subtract_numbers",
        "पहली संख्या में से दूसरी संख्या घटाकर अंतर लौटाए",
        "pehle number se dusra number subtract karke difference return kare",
        "returns the difference between the first and second number",
        """def subtract_numbers(a, b):
    return a - b""",
        "assert subtract_numbers(10, 4) == 6\nassert subtract_numbers(3, 8) == -5",
        "यह `a - b` लौटाता है, यानी पहले argument में से दूसरा घटाता है।",
        "Ye `a - b` return karta hai, matlab pehle argument se dusra subtract karta hai.",
        "It returns `a - b`, subtracting the second argument from the first.",
    ),
    (
        "safe_divide",
        "दो संख्याओं को सुरक्षित रूप से भाग दे और भाजक शून्य हो तो `None` लौटाए",
        "do numbers ko safely divide kare aur denominator zero ho to `None` return kare",
        "divides a by b and returns `None` when b is zero",
        """def safe_divide(a, b):
    if b == 0:
        return None
    return a / b""",
        "assert safe_divide(10, 2) == 5\nassert safe_divide(1, 0) is None",
        "शून्य से भाग देने पर ZeroDivisionError से बचने के लिए पहले `b == 0` जाँचा जाता है।",
        "Zero se divide karne par ZeroDivisionError se bachne ke liye pehle `b == 0` check hota hai.",
        "It checks `b == 0` first so division by zero returns `None` instead of raising an error.",
    ),
    (
        "reverse_list",
        "किसी list को उल्टे क्रम में लौटाए बिना मूल list बदले",
        "kisi list ko reversed order me return kare bina original list badle",
        "returns a reversed copy of a list without modifying the original",
        """def reverse_list(items):
    return list(reversed(items))""",
        "original = [1, 2, 3]\nassert reverse_list(original) == [3, 2, 1]\nassert original == [1, 2, 3]",
        "`reversed(items)` एक iterator देता है और `list(...)` उससे नई list बनाता है, इसलिए मूल list सुरक्षित रहती है।",
        "`reversed(items)` ek iterator deta hai aur `list(...)` usse nayi list banata hai, isliye original list safe rehti hai.",
        "`reversed(items)` returns an iterator and `list(...)` materializes a new list, leaving the original unchanged.",
    ),
    (
        "remove_duplicates",
        "list से duplicate items हटाकर पहली बार आने का order बनाए रखे",
        "list se duplicate items hata ke pehli baar aane ka order preserve kare",
        "removes duplicates from a list while preserving first-seen order",
        """def remove_duplicates(items):
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result""",
        "assert remove_duplicates([1, 2, 1, 3, 2]) == [1, 2, 3]\nassert remove_duplicates(['a', 'a']) == ['a']",
        "`seen` set से देखा जाता है कि item पहले आया या नहीं; नया item ही `result` में जोड़ा जाता है।",
        "`seen` set se check hota hai ki item pehle aaya ya nahi; sirf naya item hi `result` me add hota hai.",
        "A `seen` set tracks values already visited, so only the first occurrence of each item is appended to `result`.",
    ),
    (
        "is_palindrome",
        "बताए कि कोई string (case और spaces अनदेखा करके) palindrome है या नहीं",
        "bataye ki koi string (case aur spaces ignore karke) palindrome hai ya nahi",
        "returns True if a string is a palindrome ignoring case and spaces",
        """def is_palindrome(text):
    cleaned = text.lower().replace(" ", "")
    return cleaned == cleaned[::-1]""",
        "assert is_palindrome('Madam') is True\nassert is_palindrome('nurses run') is True\nassert is_palindrome('hello') is False",
        "पहले string को lowercase किया जाता है और spaces हटाए जाते हैं, फिर `[::-1]` से उल्टे से तुलना होती है।",
        "Pehle string ko lowercase kiya jata hai aur spaces hatae jate hain, phir `[::-1]` se reversed copy se compare hota hai.",
        "It lowercases the text, removes spaces, and compares it with its `[::-1]` reverse.",
    ),
    (
        "factorial",
        "किसी non-negative integer n का factorial लौटाए (0! = 1)",
        "kisi non-negative integer n ka factorial return kare (0! = 1)",
        "returns the factorial of a non-negative integer n, with 0! equal to 1",
        """def factorial(n):
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result""",
        "assert factorial(0) == 1\nassert factorial(5) == 120\nassert factorial(1) == 1",
        "लूप 2 से n तक हर संख्या से `result` को गुणा करता है; n = 0 या 1 पर लूप नहीं चलता और 1 लौटता है।",
        "Loop 2 se n tak har number se `result` ko multiply karta hai; n = 0 ya 1 par loop nahi chalta aur 1 return hota hai.",
        "A loop multiplies `result` by every integer from 2 to n, so n = 0 or 1 naturally returns 1.",
    ),
    (
        "count_words",
        "किसी string में words की संख्या लौटाए (multiple spaces सही से संभाले)",
        "kisi string me words ki ginti return kare (multiple spaces sahi handle kare)",
        "counts whitespace-separated words in a string, handling extra spaces",
        """def count_words(text):
    return len(text.split())""",
        "assert count_words('hello world') == 2\nassert count_words('  ek   do teen ') == 3\nassert count_words('') == 0",
        "बिना argument वाला `split()` किसी भी whitespace पर बाँटता है और खाली हिस्से नहीं गिनता।",
        "Bina argument wala `split()` kisi bhi whitespace par split karta hai aur empty parts count nahi karta.",
        "`split()` without arguments splits on any whitespace run and ignores leading or trailing spaces.",
    ),
    (
        "find_max",
        "किसी list में सबसे बड़ा number लौटाए और खाली list पर `None` दे",
        "kisi list me sabse bada number return kare aur empty list par `None` de",
        "returns the largest number in a list, or `None` for an empty list",
        """def find_max(numbers):
    if not numbers:
        return None
    best = numbers[0]
    for value in numbers[1:]:
        if value > best:
            best = value
    return best""",
        "assert find_max([3, 9, 2]) == 9\nassert find_max([-5, -2, -8]) == -2\nassert find_max([]) is None",
        "खाली list के लिए `None` लौटाया जाता है; वरना पहले element से शुरू करके हर बड़े मान पर `best` अपडेट होता है।",
        "Empty list ke liye `None` return hota hai; warna pehle element se shuru karke har bade value par `best` update hota hai.",
        "It returns `None` for an empty list; otherwise it scans the values and keeps the largest seen so far.",
    ),
    (
        "sum_even",
        "किसी list के सभी even numbers का योग लौटाए",
        "kisi list ke saare even numbers ka sum return kare",
        "returns the sum of all even numbers in a list",
        """def sum_even(numbers):
    return sum(n for n in numbers if n % 2 == 0)""",
        "assert sum_even([1, 2, 3, 4]) == 6\nassert sum_even([1, 3, 5]) == 0\nassert sum_even([]) == 0",
        "Generator expression `n % 2 == 0` वाले numbers चुनता है और `sum` उन्हें जोड़ता है।",
        "Generator expression `n % 2 == 0` wale numbers filter karta hai aur `sum` unko add karta hai.",
        "A generator expression filters values where `n % 2 == 0` and `sum` adds them up.",
    ),
    (
        "fizzbuzz",
        "1 से n तक की list लौटाए जिसमें 3 के गुणज पर 'Fizz', 5 के गुणज पर 'Buzz', दोनों पर 'FizzBuzz' हो",
        "1 se n tak ki list return kare jisme 3 ke multiple par 'Fizz', 5 ke multiple par 'Buzz', dono par 'FizzBuzz' ho",
        "returns a list from 1 to n with 'Fizz' for multiples of 3, 'Buzz' for multiples of 5 and 'FizzBuzz' for both",
        """def fizzbuzz(n):
    result = []
    for i in range(1, n + 1):
        if i % 15 == 0:
            result.append("FizzBuzz")
        elif i % 3 == 0:
            result.append("Fizz")
        elif i % 5 == 0:
            result.append("Buzz")
        else:
            result.append(str(i))
    return result""",
        "assert fizzbuzz(5) == ['1', '2', 'Fizz', '4', 'Buzz']\nassert fizzbuzz(15)[-1] == 'FizzBuzz'",
        "पहले 15 के गुणज की जाँच होती है ताकि 15 पर 'FizzBuzz' मिले, फिर 3 और 5 की; बाकी numbers string बनकर list में जाते हैं।",
        "Pehle 15 ke multiple ki check hoti hai taaki 15 par 'FizzBuzz' mile, phir 3 aur 5 ki; baaki numbers string ban ke list me jate hain.",
        "It checks multiples of 15 first so 15 becomes 'FizzBuzz', then 3 and 5; other numbers are appended as strings.",
    ),
    (
        "is_prime",
        "बताए कि कोई integer prime है या नहीं",
        "bataye ki koi integer prime hai ya nahi",
        "returns True if an integer is prime and False otherwise",
        """def is_prime(n):
    if n < 2:
        return False
    i = 2
    while i * i <= n:
        if n % i == 0:
            return False
        i += 1
    return True""",
        "assert is_prime(2) is True\nassert is_prime(17) is True\nassert is_prime(1) is False\nassert is_prime(18) is False",
        "2 से कम संख्याएँ prime नहीं हैं; लूप केवल √n तक divisors जाँचता है, इसलिए समय बचता है।",
        "2 se kam numbers prime nahi hain; loop sirf √n tak divisors check karta hai, isliye time bachta hai.",
        "Values below 2 return False, and the loop only tests divisors up to the square root of n.",
    ),
    (
        "binary_search",
        "किसी sorted list में target खोजकर उसका index लौटाए और न मिले तो -1",
        "kisi sorted list me target dhoondh kar uska index return kare aur na mile to -1",
        "searches a sorted list for a target and returns its index, or -1 if not found",
        """def binary_search(items, target):
    low, high = 0, len(items) - 1
    while low <= high:
        mid = (low + high) // 2
        if items[mid] == target:
            return mid
        if items[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1""",
        "assert binary_search([1, 3, 5, 7], 5) == 2\nassert binary_search([1, 3, 5, 7], 4) == -1\nassert binary_search([], 1) == -1",
        "`low` और `high` search range बनाए रखते हैं; हर बार `mid` से तुलना करके आधी range हटा दी जाती है।",
        "`low` aur `high` search range banaye rakhte hain; har baar `mid` se compare karke aadhi range hata di jati hai.",
        "`low` and `high` bound the active range; comparing with `mid` discards half of it on each iteration.",
    ),
    (
        "read_csv_rows",
        "CSV फ़ाइल पढ़कर हर पंक्ति को dictionary की list में लौटाए",
        "CSV file padh kar har row ko dictionary ki list me return kare",
        "reads a CSV file into a list of dictionaries keyed by the header row",
        """import csv


def read_csv_rows(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))""",
        """import os
import tempfile
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "people.csv")
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write("name,age\\nAsha,30\\nRavi,25\\n")
    assert read_csv_rows(p) == [{"name": "Asha", "age": "30"}, {"name": "Ravi", "age": "25"}]""",
        "`csv.DictReader` पहली पंक्ति को header मानकर हर अगली पंक्ति को column name वाली dictionary बनाता है।",
        "`csv.DictReader` pehli row ko header maan kar har agli row ko column name wali dictionary banata hai.",
        "`csv.DictReader` treats the first row as headers and yields each following row as a dictionary.",
    ),
    (
        "read_json",
        "JSON फ़ाइल पढ़कर Python object में लौटाए",
        "JSON file padh kar Python object me return kare",
        "reads a JSON file and returns the parsed Python object",
        """import json


def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)""",
        """import os
import tempfile
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "data.json")
    with open(p, "w", encoding="utf-8") as f:
        f.write('{"a": 1, "b": [2, 3]}')
    assert read_json(p) == {"a": 1, "b": [2, 3]}""",
        "`json.load` फ़ाइल के contents को parse करके सीधे Python dict/list देता है; encoding utf-8 रखी गई है।",
        "`json.load` file ke contents ko parse karke seedha Python dict/list deta hai; encoding utf-8 rakhi gayi hai.",
        "`json.load` parses the file contents directly into Python objects, with UTF-8 encoding.",
    ),
    (
        "write_json",
        "किसी object को JSON फ़ाइल में सुंदर formatting के साथ लिखे",
        "kisi object ko JSON file me readable formatting ke saath likhe",
        "writes a Python object to a JSON file with readable indentation",
        """import json


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)""",
        """import json
import os
import tempfile
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "out.json")
    write_json(p, {"naam": "अंश", "score": 5})
    with open(p, encoding="utf-8") as f:
        assert json.load(f) == {"naam": "अंश", "score": 5}""",
        "`json.dump` object को file में लिखता है; `ensure_ascii=False` हिंदी text को सुरक्षित रखता है और `indent=2` पढ़ने योग्य बनाता है।",
        "`json.dump` object ko file me likhta hai; `ensure_ascii=False` Hindi text ko readable rakhta hai aur `indent=2` formatting deta hai.",
        "`json.dump` serializes the object; `ensure_ascii=False` keeps Unicode text readable and `indent=2` formats it.",
    ),
    (
        "merge_sorted",
        "दो sorted lists को मिलाकर एक नई sorted list लौटाए",
        "do sorted lists ko merge karke ek nayi sorted list return kare",
        "merges two sorted lists into a single new sorted list",
        """def merge_sorted(a, b):
    return sorted(a + b)""",
        "assert merge_sorted([1, 3, 5], [2, 4]) == [1, 2, 3, 4, 5]\nassert merge_sorted([], [1]) == [1]",
        "दोनों lists को `+` से जोड़कर `sorted` नई sorted list लौटाता है; original lists नहीं बदलतीं।",
        "Dono lists ko `+` se jod kar `sorted` nayi sorted list return karta hai; original lists nahi badalti.",
        "It concatenates both lists and returns a new sorted list, leaving the inputs untouched.",
    ),
    (
        "second_largest",
        "किसी list में दूसरा सबसे बड़ा अलग (distinct) number लौटाए या `None`",
        "kisi list me dusra sabse bada distinct number return kare ya `None`",
        "returns the second largest distinct number in a list, or `None` if it does not exist",
        """def second_largest(numbers):
    unique = sorted(set(numbers))
    if len(unique) < 2:
        return None
    return unique[-2]""",
        "assert second_largest([3, 1, 4, 4, 2]) == 3\nassert second_largest([5, 5]) is None\nassert second_largest([]) is None",
        "`set` duplicates हटाता है और `sorted` order लगाता है; दूसरा आखिरी element ही second largest है, और कम से कम 2 अलग मान चाहिए।",
        "`set` duplicates hata deta hai aur `sorted` order lagata hai; second last element hi second largest hai, aur kam se kam 2 unique values chahiye.",
        "`set` removes duplicates and `sorted` orders them; the second-to-last element is the second largest, or `None` if fewer than two distinct values exist.",
    ),
    (
        "flatten_once",
        "nested list की एक level flatten करके नई list लौटाए",
        "nested list ki ek level flatten karke nayi list return kare",
        "flattens one level of nesting in a list and returns a new list",
        """def flatten_once(nested):
    result = []
    for item in nested:
        if isinstance(item, list):
            result.extend(item)
        else:
            result.append(item)
    return result""",
        "assert flatten_once([[1, 2], [3], 4]) == [1, 2, 3, 4]\nassert flatten_once([[], [1]]) == [1]",
        "हर item के लिए जाँचा जाता है कि वह list है या नहीं; list हो तो `extend` से elements जुड़ते हैं, वरना item सीधे append होता है।",
        "Har item ke liye check hota hai ki wo list hai ya nahi; list ho to `extend` se elements judte hain, warna item seedha append hota hai.",
        "It checks each item: nested lists are spread with `extend`, while other items are appended directly.",
    ),
    (
        "char_frequency",
        "किसी string में हर character की frequency वाली dictionary लौटाए",
        "kisi string me har character ki frequency wali dictionary return kare",
        "returns a dictionary mapping each character in a string to its frequency",
        """def char_frequency(text):
    counts = {}
    for ch in text:
        counts[ch] = counts.get(ch, 0) + 1
    return counts""",
        "assert char_frequency('aab') == {'a': 2, 'b': 1}\nassert char_frequency('') == {}",
        "हर character के लिए dictionary में पुरानी गिनती `get(ch, 0)` से ली जाती है और एक बढ़ा दी जाती है।",
        "Har character ke liye dictionary me purani count `get(ch, 0)` se li jati hai aur ek badha di jati hai.",
        "For each character it reads the current count with `get(ch, 0)` and increments it by one.",
    ),
    (
        "title_case_words",
        "हर word के पहले अक्षर को capital और बाकी small करके string लौटाए",
        "har word ke pehle letter ko capital aur baaki small karke string return kare",
        "capitalizes the first letter of each word and lowercases the rest",
        """def title_case_words(text):
    return " ".join(word.capitalize() for word in text.split())""",
        "assert title_case_words('hello WORLD') == 'Hello World'\nassert title_case_words('  python  hai ') == 'Python Hai'",
        "`split()` words निकालता है, `capitalize()` हर word का पहला अक्षर बड़ा और बाकी छोटे करता है, फिर `join` जोड़ देता है।",
        "`split()` words nikalta hai, `capitalize()` har word ka pehla letter bada aur baaki chhote karta hai, phir `join` jod deta hai.",
        "`split()` extracts words, `capitalize()` uppercases the first letter and lowercases the rest, and `join` reassembles them.",
    ),
    (
        "fibonacci_list",
        "पहली n Fibonacci संख्याओं की list लौटाए (0 और 1 से शुरू)",
        "pehli n Fibonacci numbers ki list return kare (0 aur 1 se shuru)",
        "returns the first n Fibonacci numbers starting with 0 and 1",
        """def fibonacci_list(n):
    result = []
    a, b = 0, 1
    for _ in range(n):
        result.append(a)
        a, b = b, a + b
    return result""",
        "assert fibonacci_list(6) == [0, 1, 1, 2, 3, 5]\nassert fibonacci_list(0) == []",
        "हर बार `a` list में जोड़ा जाता है और `a, b = b, a + b` से अगली दो संख्याएँ तैयार होती हैं; n = 0 पर खाली list मिलती है।",
        "Har baar `a` list me add hota hai aur `a, b = b, a + b` se agli do values ban jaati hain; n = 0 par empty list milti hai.",
        "Each iteration appends `a` and advances the pair with `a, b = b, a + b`; n = 0 returns an empty list.",
    ),
    (
        "linear_search",
        "किसी list में target का पहला index ढूँढे और न मिले तो -1",
        "kisi list me target ka pehla index dhoonde aur na mile to -1",
        "returns the first index of a target in a list, or -1 if absent",
        """def linear_search(items, target):
    for index, value in enumerate(items):
        if value == target:
            return index
    return -1""",
        "assert linear_search([4, 2, 4], 4) == 0\nassert linear_search([4, 2, 4], 9) == -1\nassert linear_search([], 1) == -1",
        "`enumerate` index और value दोनों देता है; पहला match मिलते ही index लौटा दिया जाता है, वरना लूप के बाद -1।",
        "`enumerate` index aur value dono deta hai; pehla match milte hi index return ho jata hai, warna loop ke baad -1.",
        "`enumerate` provides index and value together; the first match returns immediately, otherwise the function returns -1.",
    ),
    (
        "are_anagrams",
        "बताए कि दो strings anagram हैं या नहीं (case और spaces अनदेखा करके)",
        "bataye ki do strings anagram hain ya nahi (case aur spaces ignore karke)",
        "returns True when two strings are anagrams ignoring case and spaces",
        """def are_anagrams(a, b):
    clean = lambda s: sorted(s.lower().replace(" ", ""))
    return clean(a) == clean(b)""",
        "assert are_anagrams('Listen', 'Silent') is True\nassert are_anagrams('a b', 'ba') is True\nassert are_anagrams('abc', 'abd') is False",
        "दोनों strings को lowercase करके spaces हटाए जाते हैं और sorted characters की list की तुलना होती है; बराबर sorted अक्षर होने का मतलब anagram है।",
        "Dono strings ko lowercase karke spaces hatae jate hain aur sorted characters ki list compare hoti hai; barabar sorted letters ka matlab anagram hai.",
        "Both strings are normalized to lowercase without spaces and compared as sorted character lists; equal multisets mean anagrams.",
    ),
    (
        "slugify",
        "किसी title को lowercase hyphen वाले URL slug में बदले",
        "kisi title ko lowercase hyphen wale URL slug me badle",
        "converts a title into a lowercase hyphen-separated URL slug",
        """import re


def slugify(text):
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower())
    return slug.strip("-")""",
        "assert slugify('Hello World!') == 'hello-world'\nassert slugify('  REX   Tri_Model ') == 'rex-tri-model'",
        "पहले text lowercase होता है, फिर अक्षर-संख्या के अलावा हर sequence `-` बन जाता है और शुरू/आखिर के hyphens हटाए जाते हैं।",
        "Pehle text lowercase hota hai, phir letters-digits ke alawa har sequence `-` ban jata hai aur shuru/ant ke hyphens hatae jate hain.",
        "It lowercases the text, replaces every run of non-alphanumeric characters with `-`, and trims leading or trailing hyphens.",
    ),
]
