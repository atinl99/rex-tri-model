"""Reasoner template generators with Python-computed answers.

Each generator takes ``rng`` and returns:
  {"prompt": tri(...), "steps": tri(...), "answer": "<number string>"}
The same numbers are used in the prompt and every step language, and the answer
is always computed in Python instead of being written by hand.
"""
from __future__ import annotations

import math
import random

from .common import fmt_num, tri


def unit_price(rng: random.Random) -> dict:
    n1 = rng.choice([2, 4, 5, 8, 10])
    unit = rng.randint(5, 60)
    cost = n1 * unit
    n2 = rng.choice([x for x in range(3, 13) if x != n1])
    ans = n2 * unit
    return {
        "prompt": tri(
            f"यदि {n1} वस्तुओं की कीमत {cost} रुपये है, तो {n2} वस्तुओं की कीमत कितनी होगी? चरणबद्ध हल दें।",
            f"Agar {n1} items ki keemat {cost} rupaye hai, to {n2} items ki keemat kitni hogi? Step by step samjhao.",
            f"If {n1} items cost {cost} rupees, what will {n2} items cost? Show the steps.",
        ),
        "steps": tri(
            f"1. एक वस्तु की कीमत = {cost} ÷ {n1} = {unit} रुपये\n2. {n2} वस्तुओं की कीमत = {n2} × {unit} = {ans} रुपये\n\nउत्तर: {ans} रुपये।",
            f"1. Ek item ki keemat = {cost} ÷ {n1} = {unit} rupaye\n2. {n2} items ki keemat = {n2} × {unit} = {ans} rupaye\n\nJawab: {ans} rupaye.",
            f"1. Cost of one item = {cost} ÷ {n1} = {unit} rupees\n2. Cost of {n2} items = {n2} × {unit} = {ans} rupees\n\nAnswer: {ans} rupees.",
        ),
        "answer": str(ans),
    }


def discount(rng: random.Random) -> dict:
    price = rng.randrange(500, 5001, 100)
    pct = rng.choice([10, 20, 25, 50])
    cut = price * pct // 100
    ans = price - cut
    return {
        "prompt": tri(
            f"एक वस्तु का अंकित मूल्य {price} रुपये है और उस पर {pct}% छूट है। छूट के बाद विक्रय मूल्य क्या होगा?",
            f"Ek item ka marked price {price} rupaye hai aur us par {pct}% discount hai. Discount ke baad selling price kya hogi?",
            f"An item has a marked price of {price} rupees with a {pct}% discount. What is the selling price after the discount?",
        ),
        "steps": tri(
            f"1. छूट = {price} × {pct} ÷ 100 = {cut} रुपये\n2. विक्रय मूल्य = {price} − {cut} = {ans} रुपये\n\nउत्तर: {ans} रुपये।",
            f"1. Discount = {price} × {pct} ÷ 100 = {cut} rupaye\n2. Selling price = {price} − {cut} = {ans} rupaye\n\nJawab: {ans} rupaye.",
            f"1. Discount = {price} × {pct} ÷ 100 = {cut} rupees\n2. Selling price = {price} − {cut} = {ans} rupees\n\nAnswer: {ans} rupees.",
        ),
        "answer": str(ans),
    }


def profit_selling(rng: random.Random) -> dict:
    cost = rng.randrange(200, 3001, 100)
    pct = rng.choice([10, 20, 25, 50])
    profit = cost * pct // 100
    ans = cost + profit
    return {
        "prompt": tri(
            f"एक वस्तु की क्रय मूल्य {cost} रुपये है। उसे {pct}% लाभ पर बेचने पर विक्रय मूल्य क्या होगा?",
            f"Ek item ka cost price {cost} rupaye hai. Use {pct}% profit par bechne par selling price kya hogi?",
            f"An item costs {cost} rupees. At a {pct}% profit, what is its selling price?",
        ),
        "steps": tri(
            f"1. लाभ = {cost} × {pct} ÷ 100 = {profit} रुपये\n2. विक्रय मूल्य = {cost} + {profit} = {ans} रुपये\n\nउत्तर: {ans} रुपये।",
            f"1. Profit = {cost} × {pct} ÷ 100 = {profit} rupaye\n2. Selling price = {cost} + {profit} = {ans} rupaye\n\nJawab: {ans} rupaye.",
            f"1. Profit = {cost} × {pct} ÷ 100 = {profit} rupees\n2. Selling price = {cost} + {profit} = {ans} rupees\n\nAnswer: {ans} rupees.",
        ),
        "answer": str(ans),
    }


def profit_percent(rng: random.Random) -> dict:
    cost = rng.choice([200, 400, 500, 800, 1000])
    pct = rng.choice([10, 20, 25, 50])
    selling = cost + cost * pct // 100
    return {
        "prompt": tri(
            f"एक वस्तु को {cost} रुपये में खरीदकर {selling} रुपये में बेचा गया। लाभ प्रतिशत कितना है?",
            f"Ek item {cost} rupaye me kharida aur {selling} rupaye me becha gaya. Profit percentage kitna hai?",
            f"An item was bought for {cost} rupees and sold for {selling} rupees. What is the profit percentage?",
        ),
        "steps": tri(
            f"1. लाभ = {selling} − {cost} = {selling - cost} रुपये\n2. लाभ प्रतिशत = ({selling - cost} ÷ {cost}) × 100 = {pct}%\n\nउत्तर: {pct}%।",
            f"1. Profit = {selling} − {cost} = {selling - cost} rupaye\n2. Profit percentage = ({selling - cost} ÷ {cost}) × 100 = {pct}%\n\nJawab: {pct}%.",
            f"1. Profit = {selling} − {cost} = {selling - cost} rupees\n2. Profit percentage = ({selling - cost} ÷ {cost}) × 100 = {pct}%\n\nAnswer: {pct}%.",
        ),
        "answer": str(pct),
    }


def speed_distance(rng: random.Random) -> dict:
    speed = rng.choice([40, 50, 60, 70, 80])
    time = rng.choice([1.5, 2, 2.5, 3, 4])
    ans = fmt_num(speed * time)
    tstr = fmt_num(time)
    return {
        "prompt": tri(
            f"एक बस {speed} किमी/घंटा की चाल से {tstr} घंटे चलती है। वह कितनी दूरी तय करेगी?",
            f"Ek bus {speed} km/h ki speed se {tstr} ghante chalti hai. Wo kitni distance cover karegi?",
            f"A bus travels at {speed} km/h for {tstr} hours. How much distance does it cover?",
        ),
        "steps": tri(
            f"1. दूरी = चाल × समय\n2. दूरी = {speed} × {tstr} = {ans} किमी\n\nउत्तर: {ans} किमी।",
            f"1. Distance = speed × time\n2. Distance = {speed} × {tstr} = {ans} km\n\nJawab: {ans} km.",
            f"1. Distance = speed × time\n2. Distance = {speed} × {tstr} = {ans} km\n\nAnswer: {ans} km.",
        ),
        "answer": ans,
    }


def speed_from(rng: random.Random) -> dict:
    speed = rng.choice([30, 40, 45, 50, 60, 75])
    time = rng.choice([2, 3, 4, 5])
    dist = speed * time
    return {
        "prompt": tri(
            f"एक कार {dist} किमी की दूरी {time} घंटे में तय करती है। उसकी चाल किमी/घंटा में क्या है?",
            f"Ek car {dist} km ki distance {time} ghante me cover karti hai. Uski speed km/h me kya hai?",
            f"A car covers {dist} km in {time} hours. What is its speed in km/h?",
        ),
        "steps": tri(
            f"1. चाल = दूरी ÷ समय\n2. चाल = {dist} ÷ {time} = {speed} किमी/घंटा\n\nउत्तर: {speed} किमी/घंटा।",
            f"1. Speed = distance ÷ time\n2. Speed = {dist} ÷ {time} = {speed} km/h\n\nJawab: {speed} km/h.",
            f"1. Speed = distance ÷ time\n2. Speed = {dist} ÷ {time} = {speed} km/h\n\nAnswer: {speed} km/h.",
        ),
        "answer": str(speed),
    }


def simple_interest(rng: random.Random) -> dict:
    principal = rng.choice([1000, 2000, 4000, 5000, 8000, 10000])
    rate = rng.choice([5, 8, 10, 12])
    years = rng.choice([2, 3, 4])
    ans = principal * rate * years // 100
    return {
        "prompt": tri(
            f"{principal} रुपये पर {rate}% वार्षिक साधारण ब्याज दर से {years} वर्ष का साधारण ब्याज कितना होगा?",
            f"{principal} rupaye par {rate}% annual simple interest rate se {years} saal ka simple interest kitna hoga?",
            f"What is the simple interest on {principal} rupees at {rate}% per year for {years} years?",
        ),
        "steps": tri(
            f"1. साधारण ब्याज = (मूलधन × दर × समय) ÷ 100\n2. = ({principal} × {rate} × {years}) ÷ 100 = {ans} रुपये\n\nउत्तर: {ans} रुपये।",
            f"1. Simple interest = (principal × rate × time) ÷ 100\n2. = ({principal} × {rate} × {years}) ÷ 100 = {ans} rupaye\n\nJawab: {ans} rupaye.",
            f"1. Simple interest = (principal × rate × time) ÷ 100\n2. = ({principal} × {rate} × {years}) ÷ 100 = {ans} rupees\n\nAnswer: {ans} rupees.",
        ),
        "answer": str(ans),
    }


def average_numbers(rng: random.Random) -> dict:
    avg = rng.randint(20, 80)
    offsets = [-9, -3, 5, 7]
    nums = [avg + o for o in offsets]
    rng.shuffle(nums)
    listed = ", ".join(str(n) for n in nums)
    total = sum(nums)
    return {
        "prompt": tri(
            f"{listed} का औसत निकालें।",
            f"{listed} ka average nikalo.",
            f"Find the average of {listed}.",
        ),
        "steps": tri(
            f"1. योग = {listed.replace(', ', ' + ')} = {total}\n2. संख्याओं की गिनती = 4\n3. औसत = {total} ÷ 4 = {avg}\n\nउत्तर: {avg}।",
            f"1. Sum = {listed.replace(', ', ' + ')} = {total}\n2. Numbers ki ginti = 4\n3. Average = {total} ÷ 4 = {avg}\n\nJawab: {avg}.",
            f"1. Sum = {listed.replace(', ', ' + ')} = {total}\n2. Count of numbers = 4\n3. Average = {total} ÷ 4 = {avg}\n\nAnswer: {avg}.",
        ),
        "answer": str(avg),
    }


def rectangle_area(rng: random.Random) -> dict:
    length = rng.randint(4, 20)
    width = rng.randint(3, 15)
    ans = length * width
    return {
        "prompt": tri(
            f"एक आयत की लंबाई {length} सेमी और चौड़ाई {width} सेमी है। उसका क्षेत्रफल कितना है?",
            f"Ek rectangle ki length {length} cm aur width {width} cm hai. Uski area kitni hai?",
            f"A rectangle has length {length} cm and width {width} cm. What is its area?",
        ),
        "steps": tri(
            f"1. आयत का क्षेत्रफल = लंबाई × चौड़ाई\n2. = {length} × {width} = {ans} वर्ग सेमी\n\nउत्तर: {ans} वर्ग सेमी।",
            f"1. Rectangle ka area = length × width\n2. = {length} × {width} = {ans} sq cm\n\nJawab: {ans} sq cm.",
            f"1. Area of a rectangle = length × width\n2. = {length} × {width} = {ans} cm²\n\nAnswer: {ans} cm².",
        ),
        "answer": str(ans),
    }


def ratio_share(rng: random.Random) -> dict:
    a, b = rng.choice([(2, 3), (3, 5), (1, 4), (4, 5), (2, 5), (3, 7)])
    k = rng.randint(20, 90)
    total = (a + b) * k
    larger = max(a, b)
    small, large = min(a, b), max(a, b)
    ans = total * large // (a + b)
    return {
        "prompt": tri(
            f"{total} रुपये को {small}:{large} के अनुपात में बाँटा गया। बड़े हिस्से को कितने रुपये मिलेंगे?",
            f"{total} rupaye ko {small}:{large} ke ratio me baanta gaya. Bade hisse ko kitne rupaye milenge?",
            f"{total} rupees are divided in the ratio {small}:{large}. How much does the larger share get?",
        ),
        "steps": tri(
            f"1. कुल भाग = {small} + {large} = {small + large}\n2. एक भाग = {total} ÷ {small + large} = {k} रुपये\n3. बड़ा हिस्सा = {large} × {k} = {ans} रुपये\n\nउत्तर: {ans} रुपये।",
            f"1. Total parts = {small} + {large} = {small + large}\n2. Ek part = {total} ÷ {small + large} = {k} rupaye\n3. Bada hissa = {large} × {k} = {ans} rupaye\n\nJawab: {ans} rupaye.",
            f"1. Total parts = {small} + {large} = {small + large}\n2. One part = {total} ÷ {small + large} = {k} rupees\n3. Larger share = {large} × {k} = {ans} rupees\n\nAnswer: {ans} rupees.",
        ),
        "answer": str(ans),
    }


def percent_of(rng: random.Random) -> dict:
    pct = rng.choice([10, 20, 25, 50, 75])
    number = rng.randrange(100, 2001, 20)
    ans = number * pct // 100
    return {
        "prompt": tri(
            f"{number} का {pct}% कितना होगा?",
            f"{number} ka {pct}% kitna hoga?",
            f"What is {pct}% of {number}?",
        ),
        "steps": tri(
            f"1. {pct}% का मतलब {pct} ÷ 100\n2. = {number} × {pct} ÷ 100 = {ans}\n\nउत्तर: {ans}।",
            f"1. {pct}% ka matlab {pct} ÷ 100\n2. = {number} × {pct} ÷ 100 = {ans}\n\nJawab: {ans}.",
            f"1. {pct}% means {pct} ÷ 100\n2. = {number} × {pct} ÷ 100 = {ans}\n\nAnswer: {ans}.",
        ),
        "answer": str(ans),
    }


def linear_equation(rng: random.Random) -> dict:
    a = rng.choice([2, 3, 4, 5, 6])
    x = rng.randint(3, 12)
    b = rng.randint(2, 20)
    c = a * x + b
    return {
        "prompt": tri(
            f"समीकरण {a}x + {b} = {c} में x का मान निकालें।",
            f"Equation {a}x + {b} = {c} me x ka value nikalo.",
            f"Solve for x: {a}x + {b} = {c}.",
        ),
        "steps": tri(
            f"1. {a}x = {c} − {b} = {c - b}\n2. x = {c - b} ÷ {a} = {x}\n\nउत्तर: x = {x}।",
            f"1. {a}x = {c} − {b} = {c - b}\n2. x = {c - b} ÷ {a} = {x}\n\nJawab: x = {x}.",
            f"1. {a}x = {c} − {b} = {c - b}\n2. x = {c - b} ÷ {a} = {x}\n\nAnswer: x = {x}.",
        ),
        "answer": str(x),
    }


def work_days(rng: random.Random) -> dict:
    x, d, y = rng.choice(
        [(2, 6, 3), (3, 6, 2), (4, 10, 5), (3, 12, 4), (5, 12, 3), (2, 8, 4), (6, 10, 4)]
    )
    ans = x * d // y
    return {
        "prompt": tri(
            f"{x} मज़दूर एक काम {d} दिनों में पूरा करते हैं। वही काम {y} मज़दूर कितने दिनों में पूरा करेंगे?",
            f"{x} workers ek kaam {d} din me poora karte hain. Wahi kaam {y} workers kitne din me poora karenge?",
            f"{x} workers finish a job in {d} days. How many days will {y} workers take for the same job?",
        ),
        "steps": tri(
            f"1. कुल काम = {x} × {d} = {x * d} मज़दूर-दिन\n2. दिन = {x * d} ÷ {y} = {ans} दिन\n\nउत्तर: {ans} दिन।",
            f"1. Total work = {x} × {d} = {x * d} worker-days\n2. Days = {x * d} ÷ {y} = {ans} din\n\nJawab: {ans} din.",
            f"1. Total work = {x} × {d} = {x * d} worker-days\n2. Days = {x * d} ÷ {y} = {ans} days\n\nAnswer: {ans} days.",
        ),
        "answer": str(ans),
    }


def spend_fraction(rng: random.Random) -> dict:
    salary = rng.choice(
        [2000, 2400, 2800, 3200, 3600, 4000, 4800, 5600, 6000, 6400, 7200, 8000, 9600, 12000]
    )
    spent = salary // 4
    ans = salary - spent
    return {
        "prompt": tri(
            f"एक व्यक्ति की मासिक आय {salary} रुपये है। वह 1/4 हिस्सा खर्च करता है। बचत कितनी है?",
            f"Ek person ki monthly income {salary} rupaye hai. Wo 1/4 hissa kharch karta hai. Bachat kitni hai?",
            f"A person earns {salary} rupees per month and spends 1/4 of it. How much is saved?",
        ),
        "steps": tri(
            f"1. खर्च = {salary} ÷ 4 = {spent} रुपये\n2. बचत = {salary} − {spent} = {ans} रुपये\n\nउत्तर: {ans} रुपये।",
            f"1. Kharch = {salary} ÷ 4 = {spent} rupaye\n2. Bachat = {salary} − {spent} = {ans} rupaye\n\nJawab: {ans} rupaye.",
            f"1. Spending = {salary} ÷ 4 = {spent} rupees\n2. Savings = {salary} − {spent} = {ans} rupees\n\nAnswer: {ans} rupees.",
        ),
        "answer": str(ans),
    }


def consecutive_sum(rng: random.Random) -> dict:
    middle = rng.randint(15, 40)
    total = 3 * middle
    ans = middle - 1
    return {
        "prompt": tri(
            f"तीन क्रमागत पूर्णांकों का योग {total} है। सबसे छोटा पूर्णांक कौन सा है?",
            f"Teen consecutive integers ka sum {total} hai. Sabse chhota integer kaunsa hai?",
            f"The sum of three consecutive integers is {total}. What is the smallest integer?",
        ),
        "steps": tri(
            f"1. मान लो तीनों = x, x+1, x+2; योग = 3x + 3 = {total}\n2. 3x = {total - 3}, इसलिए x = {ans}\n3. सबसे छोटा पूर्णांक = {ans}\n\nउत्तर: {ans}।",
            f"1. Maan lo teen integers = x, x+1, x+2; sum = 3x + 3 = {total}\n2. 3x = {total - 3}, isliye x = {ans}\n3. Sabse chhota integer = {ans}\n\nJawab: {ans}.",
            f"1. Let the integers be x, x+1, x+2, so 3x + 3 = {total}\n2. 3x = {total - 3}, so x = {ans}\n3. The smallest integer is {ans}\n\nAnswer: {ans}.",
        ),
        "answer": str(ans),
    }


def age_ratio(rng: random.Random) -> dict:
    k = rng.choice([2, 3, 4])
    son = rng.randint(8, 16)
    father = k * son
    total = father + son
    return {
        "prompt": tri(
            f"पिता की उम्र बेटे की उम्र की {k} गुनी है और दोनों की उम्र का योग {total} वर्ष है। बेटे की उम्र कितनी है?",
            f"Father ki age bete ki age ki {k} guna hai aur dono ki age ka sum {total} saal hai. Bete ki age kitni hai?",
            f"A father is {k} times as old as his son and their ages add up to {total} years. How old is the son?",
        ),
        "steps": tri(
            f"1. मान लो बेटे की उम्र = x, तो पिता = {k}x\n2. {k}x + x = {total}, यानी {k + 1}x = {total}\n3. x = {total} ÷ {k + 1} = {son} वर्ष\n\nउत्तर: {son} वर्ष।",
            f"1. Maan lo bete ki age = x, to father = {k}x\n2. {k}x + x = {total}, yani {k + 1}x = {total}\n3. x = {total} ÷ {k + 1} = {son} saal\n\nJawab: {son} saal.",
            f"1. Let the son's age be x, so the father's age is {k}x\n2. {k}x + x = {total}, i.e. {k + 1}x = {total}\n3. x = {total} ÷ {k + 1} = {son} years\n\nAnswer: {son} years.",
        ),
        "answer": str(son),
    }


def change(rng: random.Random) -> dict:
    qty = rng.randint(2, 9)
    price = rng.choice([15, 20, 25, 30, 40, 50])
    extra = rng.choice([10, 20, 30, 50, 100])
    total = qty * price
    paid = total + extra
    return {
        "prompt": tri(
            f"एक व्यक्ति {price} रुपये की {qty} वस्तुएँ खरीदता है और {paid} रुपये का नोट देता है। कितने रुपये वापस मिलेंगे?",
            f"Ek person {price} rupaye ki {qty} items kharidta hai aur {paid} rupaye ka note deta hai. Kitne rupaye wapas milenge?",
            f"A person buys {qty} items at {price} rupees each and pays with a {paid}-rupee note. How much change is returned?",
        ),
        "steps": tri(
            f"1. कुल कीमत = {qty} × {price} = {total} रुपये\n2. वापसी = {paid} − {total} = {extra} रुपये\n\nउत्तर: {extra} रुपये।",
            f"1. Total cost = {qty} × {price} = {total} rupaye\n2. Change = {paid} − {total} = {extra} rupaye\n\nJawab: {extra} rupaye.",
            f"1. Total cost = {qty} × {price} = {total} rupees\n2. Change = {paid} − {total} = {extra} rupees\n\nAnswer: {extra} rupees.",
        ),
        "answer": str(extra),
    }


def triangle_area(rng: random.Random) -> dict:
    base = rng.randrange(4, 21, 2)
    height = rng.randint(4, 18)
    ans = base * height // 2
    return {
        "prompt": tri(
            f"एक त्रिभुज का आधार {base} सेमी और ऊँचाई {height} सेमी है। उसका क्षेत्रफल कितना है?",
            f"Ek triangle ka base {base} cm aur height {height} cm hai. Uski area kitni hai?",
            f"A triangle has a base of {base} cm and a height of {height} cm. What is its area?",
        ),
        "steps": tri(
            f"1. त्रिभुज का क्षेत्रफल = (1/2) × आधार × ऊँचाई\n2. = (1/2) × {base} × {height} = {ans} वर्ग सेमी\n\nउत्तर: {ans} वर्ग सेमी।",
            f"1. Triangle ka area = (1/2) × base × height\n2. = (1/2) × {base} × {height} = {ans} sq cm\n\nJawab: {ans} sq cm.",
            f"1. Area of a triangle = (1/2) × base × height\n2. = (1/2) × {base} × {height} = {ans} cm²\n\nAnswer: {ans} cm².",
        ),
        "answer": str(ans),
    }


def lcm_two(rng: random.Random) -> dict:
    a, b = rng.sample(range(4, 19), 2)
    g = math.gcd(a, b)
    ans = a * b // g
    return {
        "prompt": tri(
            f"{a} और {b} का LCM निकालें।",
            f"{a} aur {b} ka LCM nikalo.",
            f"Find the LCM of {a} and {b}.",
        ),
        "steps": tri(
            f"1. {a} और {b} का HCF = {g}\n2. LCM = ({a} × {b}) ÷ HCF = ({a} × {b}) ÷ {g} = {ans}\n\nउत्तर: {ans}।",
            f"1. {a} aur {b} ka HCF = {g}\n2. LCM = ({a} × {b}) ÷ HCF = ({a} × {b}) ÷ {g} = {ans}\n\nJawab: {ans}.",
            f"1. HCF of {a} and {b} is {g}\n2. LCM = ({a} × {b}) ÷ HCF = ({a} × {b}) ÷ {g} = {ans}\n\nAnswer: {ans}.",
        ),
        "answer": str(ans),
    }


def compound_interest(rng: random.Random) -> dict:
    principal = rng.choice([1000, 1500, 2000, 3000, 5000, 10000, 20000])
    rate = 10
    years = 2
    amount = principal * 121 // 100
    ans = amount - principal
    return {
        "prompt": tri(
            f"{principal} रुपये पर {rate}% वार्षिक चक्रवृद्धि ब्याज दर से {years} वर्ष का चक्रवृद्धि ब्याज कितना होगा?",
            f"{principal} rupaye par {rate}% annual compound interest rate se {years} saal ka compound interest kitna hoga?",
            f"What is the compound interest on {principal} rupees at {rate}% per year for {years} years?",
        ),
        "steps": tri(
            f"1. राशि = {principal} × (1 + {rate}/100)^{years} = {principal} × 1.21 = {amount} रुपये\n2. चक्रवृद्धि ब्याज = {amount} − {principal} = {ans} रुपये\n\nउत्तर: {ans} रुपये।",
            f"1. Amount = {principal} × (1 + {rate}/100)^{years} = {principal} × 1.21 = {amount} rupaye\n2. Compound interest = {amount} − {principal} = {ans} rupaye\n\nJawab: {ans} rupaye.",
            f"1. Amount = {principal} × (1 + {rate}/100)^{years} = {principal} × 1.21 = {amount} rupees\n2. Compound interest = {amount} − {principal} = {ans} rupees\n\nAnswer: {ans} rupees.",
        ),
        "answer": str(ans),
    }


REASONER_TEMPLATES = [
    ("unit_price", unit_price),
    ("discount", discount),
    ("profit_selling", profit_selling),
    ("profit_percent", profit_percent),
    ("speed_distance", speed_distance),
    ("speed_from", speed_from),
    ("simple_interest", simple_interest),
    ("average_numbers", average_numbers),
    ("rectangle_area", rectangle_area),
    ("ratio_share", ratio_share),
    ("percent_of", percent_of),
    ("linear_equation", linear_equation),
    ("work_days", work_days),
    ("spend_fraction", spend_fraction),
    ("consecutive_sum", consecutive_sum),
    ("age_ratio", age_ratio),
    ("change", change),
    ("triangle_area", triangle_area),
    ("lcm_two", lcm_two),
    ("compound_interest", compound_interest),
]
