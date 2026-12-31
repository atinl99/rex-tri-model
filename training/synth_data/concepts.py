"""Curated concise concept explanations and direct-answer rows (synthetic)."""
from __future__ import annotations

from .common import tri

CONCEPTS = [
    {
        "id": "http_https",
        "prompt": tri(
            "HTTP और HTTPS में क्या अंतर है?",
            "HTTP aur HTTPS me kya difference hai?",
            "What is the difference between HTTP and HTTPS?",
        ),
        "output": tri(
            "HTTP डेटा को बिना एन्क्रिप्शन के plain text में भेजता है, इसलिए बीच में कोई भी उसे पढ़ या बदल सकता है। HTTPS में HTTP के ऊपर TLS एन्क्रिप्शन होता है और सर्वर का certificate verify होता है, इसलिए login, payment और निजी जानकारी के लिए हमेशा HTTPS इस्तेमाल करें।",
            "HTTP data ko bina encryption ke plain text me bhejta hai, isliye beech me koi bhi use padh ya badal sakta hai. HTTPS me HTTP ke upar TLS encryption hota hai aur server ka certificate verify hota hai, isliye login, payment aur private data ke liye hamesha HTTPS use karo.",
            "HTTP sends data in plain text without encryption, so anyone in the middle can read or modify it. HTTPS adds TLS encryption on top of HTTP and verifies the server certificate, so use HTTPS for logins, payments and private data.",
        ),
        "keywords": tri(["TLS", "एन्क्रिप्शन"], ["TLS", "encryption"], ["TLS", "encryption"]),
    },
    {
        "id": "recursion",
        "prompt": tri(
            "Recursion को आसान शब्दों में समझाइए।",
            "Recursion ko simple words me explain karo.",
            "Explain recursion in simple words.",
        ),
        "output": tri(
            "Recursion का मतलब है कोई function अपने आप को छोटे input के साथ call करता है। हर recursive function में एक base case होता है जो बिना और call किए रुक जाता है, और हर call input को base case की तरफ छोटा करती है।",
            "Recursion ka matlab hai koi function apne aap ko chhote input ke saath call karta hai. Har recursive function me ek base case hota hai jo bina aur call kiye ruk jata hai, aur har call input ko base case ki taraf chhota karti hai.",
            "Recursion means a function calls itself with a smaller input. Every recursive function needs a base case that stops without another call, and each call must move the input closer to that base case.",
        ),
        "keywords": tri(["base case"], ["base case"], ["base case"]),
    },
    {
        "id": "moon_atmosphere",
        "prompt": tri(
            "चाँद की सतह पर वायुमंडल क्यों नहीं है?",
            "Chand ki surface par atmosphere kyun nahi hai?",
            "Why does the Moon have no atmosphere?",
        ),
        "output": tri(
            "चाँद का गुरुत्वाकर्षण पृथ्वी से बहुत कमज़ोर है (लगभग छठा हिस्सा), इसलिए गैस के अणु पकड़े नहीं रह पाते और अंतरिक्ष में चले जाते हैं। चाँद का मजबूत चुंबकीय क्षेत्र भी नहीं है जो सौर हवा के कणों को रोक सके।",
            "Chand ka gravity Earth se bahut kamzor hai (lagbhag chhatha hissa), isliye gas ke molecules pakde nahi reh paate aur space me chale jaate hain. Chand ka strong magnetic field bhi nahi hai jo solar wind ke particles ko rok sake.",
            "The Moon's gravity is much weaker than Earth's (about one-sixth), so gas molecules escape into space instead of being held. The Moon also lacks a strong magnetic field to shield gas from the solar wind.",
        ),
        "keywords": tri(["गुरुत्वाकर्षण"], ["gravity"], ["gravity"]),
    },
    {
        "id": "photosynthesis",
        "prompt": tri(
            "प्रकाश संश्लेषण (photosynthesis) क्या है?",
            "Photosynthesis kya hai?",
            "What is photosynthesis?",
        ),
        "output": tri(
            "प्रकाश संश्लेषण में हरे पौधे सूर्य के प्रकाश की ऊर्जा से कार्बन डाइऑक्साइड और पानी को ग्लूकोज़ और ऑक्सीजन में बदलते हैं। यह प्रक्रिया पत्तियों के क्लोरोफिल में होती है और पृथ्वी की अधिकांश ऑक्सीजन और भोजन श्रृंखला इसी पर निर्भर है।",
            "Photosynthesis me hare paudhe sunlight ki energy se carbon dioxide aur paani ko glucose aur oxygen me badalte hain. Ye process pattiyon ke chlorophyll me hota hai aur Earth ki zyada tar oxygen aur food chain isi par depend karti hai.",
            "In photosynthesis, green plants use sunlight energy to turn carbon dioxide and water into glucose and oxygen. It happens in chlorophyll and underpins most food chains and oxygen on Earth.",
        ),
        "keywords": tri(["ऑक्सीजन"], ["oxygen"], ["oxygen"]),
    },
    {
        "id": "gravity",
        "prompt": tri(
            "गुरुत्वाकर्षण क्या है और इसे कौन नियंत्रित करता है?",
            "Gravity kya hai aur ise kaun control karta hai?",
            "What is gravity and what governs it?",
        ),
        "output": tri(
            "गुरुत्वाकर्षण वह बल है जिससे द्रव्यमान वाली वस्तुएँ एक-दूसरे की ओर आकर्षित होती हैं। न्यूटन के सार्वत्रिक गुरुत्वाकर्षण के नियम के अनुसार यह बल दोनों द्रव्यमानों के गुणनफल के समानुपाती और उनके बीच की दूरी के वर्ग के व्युत्क्रमानुपाती होता है: F = G·m1·m2/r²।",
            "Gravity wo force hai jisse mass wali cheezein ek dusre ki taraf attract hoti hain. Newton ke law of universal gravitation ke hisaab se ye force dono masses ke product ke proportional aur distance ke square ke inverse proportional hoti hai: F = G·m1·m2/r².",
            "Gravity is the force by which objects with mass attract each other. By Newton's law of universal gravitation it is proportional to the product of the masses and inversely proportional to the square of their distance: F = G·m1·m2/r².",
        ),
        "keywords": tri(["द्रव्यमान"], ["mass"], ["mass"]),
    },
    {
        "id": "ohm_law",
        "prompt": tri(
            "ओम का नियम (Ohm's law) क्या कहता है?",
            "Ohm's law kya kehta hai?",
            "What does Ohm's law state?",
        ),
        "output": tri(
            "ओम का नियम कहता है कि स्थिर तापमान पर किसी चालक में बहने वाली धारा (I) उसके सिरों के बीच के वोल्टेज (V) के समानुपाती होती है: V = I × R, जहाँ R प्रतिरोध है।",
            "Ohm's law kehta hai ki constant temperature par kisi conductor me behti current (I) uske voltage (V) ke proportional hoti hai: V = I × R, jahan R resistance hai.",
            "Ohm's law states that at constant temperature the current (I) through a conductor is proportional to the voltage (V) across it: V = I × R, where R is resistance.",
        ),
        "keywords": tri(["V = I"], ["V = I"], ["V = I"]),
    },
    {
        "id": "ram_rom",
        "prompt": tri(
            "RAM और ROM में क्या अंतर है?",
            "RAM aur ROM me kya difference hai?",
            "What is the difference between RAM and ROM?",
        ),
        "output": tri(
            "RAM अस्थिर (volatile) memory है: बिजली बंद होने पर इसका डेटा मिट जाता है और computer इसे चल रहे programs के लिए अस्थायी रूप से इस्तेमाल करता है। ROM गैर-अस्थिर (non-volatile) है, बिजली बंद होने पर भी डेटा रहता है और इसमें मुख्य रूप से start-up firmware जैसी स्थायी जानकारी रहती है।",
            "RAM volatile memory hai: power band hone par iska data mit jata hai aur computer ise chal rahe programs ke liye temporarily use karta hai. ROM non-volatile hai, power band hone par bhi data rehta hai aur isme mainly startup firmware jaisi permanent information hoti hai.",
            "RAM is volatile memory: it loses its data when power is off and is used for running programs. ROM is non-volatile: it keeps its data without power and typically stores permanent start-up firmware.",
        ),
        "keywords": tri(["अस्थिर"], ["volatile"], ["volatile"]),
    },
    {
        "id": "api",
        "prompt": tri(
            "API क्या होता है? उदाहरण के साथ बताएँ।",
            "API kya hota hai? Example ke saath batao.",
            "What is an API? Explain with an example.",
        ),
        "output": tri(
            "API (Application Programming Interface) दो software systems के बीच बातचीत का तय किया हुआ तरीका है: एक side request भेजती है और दूसरी side निर्धारित format में response देती है। जैसे मौसम ऐप किसी weather service की API से HTTPS request करके JSON में तापमान और बारिश की जानकारी लेता है, बिना service का अंदरूनी कोड जाने।",
            "API (Application Programming Interface) do software systems ke beech baat-cheet ka fixed tarika hai: ek side request bhejti hai aur dusri side fixed format me response deti hai. Jaise weather app kisi weather service ki API se HTTPS request karke JSON me temperature aur rain ki information leta hai, bina service ka internal code jaane.",
            "An API (Application Programming Interface) is a defined contract for two software systems to talk: one side sends a request and the other returns a response in an agreed format. For example, a weather app calls a weather service's API over HTTPS and receives temperature and rain data as JSON without knowing the service's internal code.",
        ),
        "keywords": tri(["Interface"], ["Interface"], ["Interface"]),
    },
    {
        "id": "dns",
        "prompt": tri(
            "DNS क्या काम करता है?",
            "DNS kya kaam karta hai?",
            "What does DNS do?",
        ),
        "output": tri(
            "DNS (Domain Name System) इंसानों के लिए पढ़ने योग्य domain names जैसे example.com को IP addresses में बदलता है जिनसे computers एक-दूसरे से कनेक्ट होते हैं। जब आप कोई website खोलते हैं तो browser पहले DNS server से उस domain का IP address पूछता है, फिर उस IP पर request भेजता है।",
            "DNS (Domain Name System) humans ke liye readable domain names jaise example.com ko IP addresses me badalta hai jisse computers ek dusre se connect hote hain. Jab aap koi website kholte ho to browser pehle DNS server se us domain ka IP address poochta hai, phir us IP par request bhejta hai.",
            "DNS (Domain Name System) translates human-readable domain names like example.com into the IP addresses computers use to connect. When you open a website, the browser first asks a DNS server for the domain's IP address and then sends the request to that IP.",
        ),
        "keywords": tri(["IP address"], ["IP address"], ["IP address"]),
    },
    {
        "id": "tcp_udp",
        "prompt": tri(
            "TCP और UDP में मुख्य अंतर क्या है?",
            "TCP aur UDP me main difference kya hai?",
            "What is the main difference between TCP and UDP?",
        ),
        "output": tri(
            "TCP connection-oriented है: data packets क्रम से पहुँचें और खोए हुए packets दोबारा भेजे जाएँ, इसकी गारंटी देता है, इसलिए web, email और file transfer में उपयोग होता है। UDP connectionless है: यह तेज़ है लेकिन delivery या ordering की गारंटी नहीं देता, इसलिए live video, gaming और DNS जैसे कामों में पसंद किया जाता है जहाँ थोड़ी देरी से नुकसान होता है।",
            "TCP connection-oriented hai: data packets order me pahunchein aur lost packets dobara bheje jayein, iski guarantee deta hai, isliye web, email aur file transfer me use hota hai. UDP connectionless hai: ye fast hai lekin delivery ya ordering ki guarantee nahi deta, isliye live video, gaming aur DNS jaise kaam me pasand kiya jata hai jahan thodi latency se nuksan hota hai.",
            "TCP is connection-oriented and guarantees ordered delivery with retransmission of lost packets, which suits web, email and file transfer. UDP is connectionless and faster but does not guarantee delivery or ordering, which suits live video, gaming and DNS where low latency matters more.",
        ),
        "keywords": tri(["TCP"], ["TCP"], ["TCP"]),
    },
    {
        "id": "git",
        "prompt": tri(
            "Git क्या है और यह किस काम आता है?",
            "Git kya hai aur ye kis kaam aata hai?",
            "What is Git and what is it used for?",
        ),
        "output": tri(
            "Git एक distributed version control system है जो code में हुए बदलावों का इतिहास (commits) सुरक्षित रखता है। इससे कई लोग अलग-अलग branches पर काम कर सकते हैं, बदलाव merge कर सकते हैं और ज़रूरत पड़ने पर पुराने version पर वापस जा सकते हैं।",
            "Git ek distributed version control system hai jo code me hue changes ka history (commits) save rakhta hai. Isse kai log alag-alag branches par kaam kar sakte hain, changes merge kar sakte hain aur zaroorat padne par purane version par wapas ja sakte hain.",
            "Git is a distributed version control system that records the history of code changes as commits. It lets multiple people work on separate branches, merge their changes, and return to an earlier version when needed.",
        ),
        "keywords": tri(["version control"], ["version control"], ["version control"]),
    },
    {
        "id": "cloud_computing",
        "prompt": tri(
            "क्लाउड कंप्यूटिंग क्या है?",
            "Cloud computing kya hai?",
            "What is cloud computing?",
        ),
        "output": tri(
            "क्लाउड कंप्यूटिंग का मतलब है internet के ज़रिए किराए पर compute, storage और software services लेना, बजाय अपने hardware पर सब कुछ चलाने के। इसमें उपयोग के अनुसार scale किया जा सकता है और कंपनियों को servers खरीदने व maintain करने की ज़रूरत कम होती है; data residency और security की ज़रूरतें अलग से तय करनी पड़ती हैं।",
            "Cloud computing ka matlab hai internet ke zariye rent par compute, storage aur software services lena, bajaye apne hardware par sab kuch chalane ke. Isme usage ke hisaab se scale kiya ja sakta hai aur companies ko servers kharidne aur maintain karne ki zaroorat kam hoti hai; data residency aur security ki requirements alag se decide karni padti hain.",
            "Cloud computing means renting compute, storage and software services over the internet instead of running everything on your own hardware. It scales with usage and reduces the need to buy and maintain servers, while data residency and security requirements still need explicit planning.",
        ),
        "keywords": tri(["internet"], ["internet"], ["internet"]),
    },
    {
        "id": "gst",
        "prompt": tri(
            "GST क्या है? संक्षेप में बताएँ।",
            "GST kya hai? Short me batao.",
            "What is GST? Briefly explain.",
        ),
        "output": tri(
            "GST (Goods and Services Tax) भारत में वस्तुओं और सेवाओं पर लगने वाला अप्रत्यक्ष कर है जिसने पहले के कई अलग-अलग करों और cess को एक कर व्यवस्था में बदला। यह मूल्य वर्धित कर (value-added) के रूप में हर चरण पर जुड़ता है और अंतिम उपभोक्ता द्वारा वहन किया जाता है, जबकि व्यवसायों को input tax credit मिलता है।",
            "GST (Goods and Services Tax) India me goods aur services par lagne wala indirect tax hai jisne pehle ke kai alag taxes aur cess ko ek tax system me badla. Ye value-added tax ki tarah har stage par judta hai aur final consumer dwara bear kiya jata hai, jabki businesses ko input tax credit milta hai.",
            "GST (Goods and Services Tax) is India's indirect tax on goods and services that replaced many earlier separate taxes and cesses with one system. It is applied at each stage as a value-added tax and borne by the final consumer, while businesses can claim input tax credit.",
        ),
        "keywords": tri(["अप्रत्यक्ष कर"], ["indirect"], ["indirect"]),
    },
    {
        "id": "inflation",
        "prompt": tri(
            "मुद्रास्फीति (inflation) क्या है?",
            "Inflation kya hai?",
            "What is inflation?",
        ),
        "output": tri(
            "मुद्रास्फीति का मतलब है समय के साथ वस्तुओं और सेवाओं की सामान्य कीमतों में लगातार वृद्धि, जिससे पैसे की क्रय शक्ति कम हो जाती है। इसे अक्सर consumer price index (CPI) जैसे सूचकांक से मापा जाता है; मामूली inflation अर्थव्यवस्था में सामान्य मानी जाती है, लेकिन बहुत ज़्यादा हो तो बचत और रोज़मर्रा के खर्च पर असर पड़ता है।",
            "Inflation ka matlab hai time ke saath goods aur services ki general prices me lagatar badhotri, jisse paise ki purchasing power kam ho jati hai. Ise aksar consumer price index (CPI) jaise index se measure kiya jata hai; thodi inflation economy me normal maani jati hai, lekin bahut zyada ho to savings aur daily kharch par asar padta hai.",
            "Inflation is a sustained rise in the general price level of goods and services over time, which reduces the purchasing power of money. It is usually measured with an index such as the consumer price index (CPI); moderate inflation is normal, but high inflation erodes savings and raises day-to-day costs.",
        ),
        "keywords": tri(["कीमत"], ["price"], ["price"]),
    },
    {
        "id": "water_cycle",
        "prompt": tri(
            "जल चक्र (water cycle) क्या है?",
            "Water cycle kya hai?",
            "What is the water cycle?",
        ),
        "output": tri(
            "जल चक्र में पानी पृथ्वी की सतह से वाष्प बनकर वायुमंडल में जाता है, बादलों में संघनित होता है और वर्षा या बर्फ के रूप में वापस आता है। फिर वह नदियों, झीलों और भूजल से होकर समुद्र तक पहुँचता है और यही चक्र दोहराता है; सूर्य की ऊर्जा इस चक्र को चलाती है।",
            "Water cycle me paani Earth ki surface se vapour ban kar atmosphere me jata hai, baadalon me condense hota hai aur rain ya snow ke roop me wapas aata hai. Phir wo rivers, lakes aur groundwater se hokar ocean tak pahunchta hai aur yahi cycle repeat hota hai; Sun ki energy is cycle ko chalati hai.",
            "In the water cycle, water evaporates from Earth's surface into the atmosphere, condenses into clouds and returns as rain or snow. It then flows through rivers, lakes and groundwater back to the oceans and repeats; the Sun's energy drives the cycle.",
        ),
        "keywords": tri(["वाष्प"], ["vapour"], ["evapor"]),
    },
    {
        "id": "cpu_gpu",
        "prompt": tri(
            "CPU और GPU में क्या अंतर है?",
            "CPU aur GPU me kya difference hai?",
            "What is the difference between a CPU and a GPU?",
        ),
        "output": tri(
            "CPU में कम लेकिन शक्तिशाली cores होते हैं जो अलग-अलग तरह के sequential काम जल्दी करते हैं और ऑपरेटिंग सिस्टम व applications को चलाते हैं। GPU में हज़ारों छोटे cores होते हैं जो एक ही तरह की गणनाएँ parallel में करते हैं, इसलिए graphics, matrix operations और machine learning training GPU पर तेज़ होते हैं।",
            "CPU me kam lekin powerful cores hote hain jo alag-alag tarah ke sequential kaam jaldi karte hain aur operating system aur applications ko chalate hain. GPU me hazaaron chhote cores hote hain jo ek hi tarah ki calculations parallel me karte hain, isliye graphics, matrix operations aur machine learning training GPU par fast hote hain.",
            "A CPU has fewer, powerful cores optimized for varied sequential work and runs the operating system and applications. A GPU has thousands of smaller cores that perform the same operation in parallel, which speeds up graphics, matrix math and machine learning training.",
        ),
        "keywords": tri(["cores"], ["cores"], ["cores"]),
    },
]

DIRECT_QA = [
    {
        "id": "hindi_vs_hinglish",
        "prompt": tri(
            "हिंदी और Hinglish में क्या फ़र्क है?",
            "Hindi aur Hinglish me kya farq hai?",
            "What is the difference between Hindi and Hinglish?",
        ),
        "output": tri(
            "हिंदी एक मानकीकृत भाषा है जो देवनागरी लिपि में लिखी जाती है, जैसे: \"आप कैसे हैं?\" Hinglish में हिंदी के शब्द अंग्रेज़ी अक्षरों में लिखे जाते हैं और अंग्रेज़ी शब्द भी मिलाए जाते हैं, जैसे: \"Aap kaise ho?\" दोनों बोलचाल में समझ आते हैं, लेकिन लिखने की लिपि अलग है।",
            "Hindi ek standard language hai jo Devanagari script me likhi jati hai, jaise \"aap kaise hain\" ko Devanagari me likha jata hai. Hinglish me Hindi ke shabd English letters me likhe jate hain aur English words bhi mix kiye jate hain, jaise: \"Aap kaise ho?\" Dono bolchaal me samajh aate hain, lekin likhne ki script alag hai.",
            "Hindi is a standardized language written in the Devanagari script, for example the phrase \"aap kaise hain\" written in Devanagari. Hinglish writes Hindi words in Latin letters and freely mixes English, for example \"Aap kaise ho?\". Both are understood in speech, but the written script is different.",
        ),
    },
    {
        "id": "good_sleep",
        "prompt": tri(
            "अच्छी नींद के लिए क्या करें?",
            "Achhi neend ke liye kya karein?",
            "What helps you get better sleep?",
        ),
        "output": tri(
            "अच्छी नींद के लिए ये आदतें मदद करती हैं:\n\n1. रोज़ एक ही समय पर सोएँ और उठें, वीकेंड में भी।\n2. सोने से एक घंटा पहले मोबाइल की तेज़ रोशनी कम करें।\n3. कमरे को अंधेरा, शांत और ठंडा रखें; शाम को चाय-कॉफ़ी कम लें।\n\nअगर नींद की समस्या लंबे समय तक रहे तो डॉक्टर से सलाह लें।",
            "Achhi neend ke liye ye aadatein madad karti hain:\n\n1. Roz ek hi time par soyein aur uthein, weekend me bhi.\n2. Sone se ek ghanta pehle mobile ki tez roshni kam karein.\n3. Kamre ko andhera, shaant aur thanda rakhein; shaam ko chai-coffee kam lein.\n\nAgar neend ki problem lambe samay tak rahe to doctor se salah lein.",
            "Habits that help sleep:\n\n1. Go to bed and wake up at the same time every day, including weekends.\n2. Dim screens at least an hour before bedtime.\n3. Keep the room dark, quiet and cool, and limit tea or coffee in the evening.\n\nIf sleep problems persist, talk to a doctor.",
        ),
    },
    {
        "id": "leave_email",
        "prompt": tri(
            "मैनेजर को 2 दिन की छुट्टी के लिए छोटा प्रोफेशनल ईमेल लिखो।",
            "Manager ko 2 din ki chhutti ke liye chhota professional email likho.",
            "Write a short professional email to a manager requesting two days of leave.",
        ),
        "output": tri(
            "विषय: 2 दिन की छुट्टी के लिए अनुरोध\n\nप्रिय [मैनेजर का नाम],\n\nमैं [तारीख] और [तारीख] को निजी कारणों से छुट्टी लेना चाहता/चाहती हूँ। इस दौरान [सहकर्मी का नाम] मेरे ज़रूरी काम संभाल लेंगे और मैं वापस आकर pending काम पूरा कर दूँगा/दूँगी।\n\nकृपया स्वीकृति दें।\n\nधन्यवाद,\n[आपका नाम]",
            "Subject: 2 din ki chhutti ke liye request\n\nDear [Manager ka naam],\n\nMain [date] aur [date] ko personal kaaran se chhutti lena chahta/chahti hoon. Is dauran [colleague ka naam] mere zaroori kaam sambhal lenge aur main wapas aakar pending kaam poora kar dunga/kar dungi.\n\nKripya approve karein.\n\nThanks,\n[Aapka naam]",
            "Subject: Request for two days of leave\n\nDear [Manager's name],\n\nI would like to request leave on [date] and [date] for personal reasons. [Colleague's name] will cover my urgent work during this time, and I will complete any pending items when I return.\n\nPlease approve the request.\n\nThank you,\n[Your name]",
        ),
    },
    {
        "id": "password_safety",
        "prompt": tri(
            "ऑनलाइन अकाउंट सुरक्षित रखने के लिए क्या करें?",
            "Online accounts secure rakhne ke liye kya karein?",
            "How can I keep my online accounts secure?",
        ),
        "output": tri(
            "ऑनलाइन अकाउंट सुरक्षित रखने के लिए:\n\n- हर अकाउंट के लिए अलग, लंबा password रखें और password manager इस्तेमाल करें।\n- जहाँ उपलब्ध हो, two-factor authentication (2FA) चालू करें।\n- किसी से OTP या password साझा न करें और suspicious links पर login न करें।",
            "Online accounts secure rakhne ke liye:\n\n- Har account ke liye alag, lamba password rakhein aur password manager use karein.\n- Jahan available ho, two-factor authentication (2FA) on karein.\n- Kisi se OTP ya password share na karein aur suspicious links par login na karein.",
            "To keep online accounts secure:\n\n- Use a unique, long password per account and a password manager.\n- Turn on two-factor authentication (2FA) wherever it is available.\n- Never share OTPs or passwords, and do not log in through suspicious links.",
        ),
    },
    {
        "id": "big_task",
        "prompt": tri(
            "बड़े प्रोजेक्ट को छोटे हिस्सों में कैसे बाँटें?",
            "Bade project ko chhote hisson me kaise baantein?",
            "How do you break a big project into smaller parts?",
        ),
        "output": tri(
            "बड़े प्रोजेक्ट को छोटे हिस्सों में बाँटने का तरीका:\n\n1. अंत में क्या result चाहिए, उसे साफ़-साफ़ लिखें।\n2. काम को ऐसे milestones में तोड़ें जिनमें हर milestone अकेले test हो सके।\n3. हर milestone को 1-2 दिन के छोटे tasks में बाँटें और पहले सबसे ज़रूरी risk वाला काम करें।",
            "Bade project ko chhote hisson me baantne ka tarika:\n\n1. End me kya result chahiye, use clearly likho.\n2. Kaam ko aise milestones me todo jinme har milestone alag se test ho sake.\n3. Har milestone ko 1-2 din ke chhote tasks me baanto aur pehle sabse zaroori risk wala kaam karo.",
            "How to break down a big project:\n\n1. Write down clearly what the final result should be.\n2. Split the work into milestones that can each be tested on their own.\n3. Break each milestone into one- or two-day tasks and tackle the riskiest part first.",
        ),
    },
    {
        "id": "interview_prep",
        "prompt": tri(
            "इंटरव्यू की तैयारी कैसे करें?",
            "Interview ki preparation kaise karein?",
            "How should I prepare for a job interview?",
        ),
        "output": tri(
            "इंटरव्यू की तैयारी के लिए:\n\n- कंपनी और role के बारे में 30 मिनट पढ़ें और 2-3 सोचे हुए सवाल तैयार रखें।\n- अपने 3-4 projects को STAR (Situation, Task, Action, Result) के रूप में समझाएँ।\n- आखिर में मॉक इंटरव्यू करें और अपनी बातचीत को साफ़, संक्षिप्त रखें।",
            "Interview ki preparation ke liye:\n\n- Company aur role ke baare me 30 minute padho aur 2-3 soch ke rakhe sawaal ready rakho.\n- Apne 3-4 projects ko STAR (Situation, Task, Action, Result) ke roop me explain karo.\n- Aakhir me mock interview karo aur apni baat clear, short rakho.",
            "To prepare for an interview:\n\n- Spend 30 minutes researching the company and role, and prepare 2-3 thoughtful questions to ask.\n- Describe 3-4 of your projects in STAR form: Situation, Task, Action, Result.\n- Run a mock interview and practise clear, concise answers.",
        ),
    },
    {
        "id": "budgeting",
        "prompt": tri(
            "मासिक बजट कैसे बनाएँ?",
            "Monthly budget kaise banayein?",
            "How do I make a monthly budget?",
        ),
        "output": tri(
            "मासिक बजट बनाने के लिए:\n\n1. पहले पिछले महीने के सभी खर्च categories में लिखें।\n2. आय में से ज़रूरी खर्च (किराया, बिल, कर्ज़) और बचत पहले अलग रखें।\n3. बची राशि को categories में बाँटें और महीने के आखिर में वास्तविक खर्च से तुलना करें।",
            "Monthly budget banane ke liye:\n\n1. Pehle pichhle mahine ke saare kharch categories me likho.\n2. Income me se zaroori kharch (rent, bills, EMI) aur savings pehle alag rakho.\n3. Bachi hui amount ko categories me baanto aur month ke end me actual kharch se compare karo.",
            "To make a monthly budget:\n\n1. First list last month's spending by category.\n2. Set aside essential expenses (rent, bills, loan payments) and savings from your income first.\n3. Split what remains across categories and compare it with actual spending at month end.",
        ),
    },
]
