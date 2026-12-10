"""Interface text in English, Hindi, Tamil and Portuguese, plus Indian-style number formatting.

Cited claims stay in the language of their sources (they are quotations); everything the desk itself says to
the user is translated here, by hand, so no translation model can change a number or a meaning.
"""

from __future__ import annotations

LANGS = {"en": "English", "hi": "हिन्दी", "ta": "தமிழ்", "pt": "Português"}
SPEECH_LANG = {"en": "en-IN", "hi": "hi-IN", "ta": "ta-IN", "pt": "pt-BR"}

T: dict[str, dict[str, str]] = {
    "disclaimer": {
        "en": "**Educational research, not investment advice.** Signal Desk explains what public data says; it does not "
              "tell you to buy, sell or hold. Paper trading only, no returns are promised, and markets carry risk.",
        "hi": "**शैक्षिक शोध, निवेश सलाह नहीं।** Signal Desk बताता है कि सार्वजनिक डेटा क्या कहता है; यह आपको खरीदने, "
              "बेचने या रखने के लिए नहीं कहता। केवल पेपर ट्रेडिंग, किसी रिटर्न का वादा नहीं, और बाज़ार में जोखिम होता है।",
        "pt": "**Pesquisa educacional, não é recomendação de investimento.** O Signal Desk explica o que os dados públicos "
              "dizem; não manda comprar, vender nem manter. Apenas operações simuladas, sem promessa de retorno, e o "
              "mercado tem riscos.",
    },
    "language": {"en": "Language", "hi": "भाषा", "pt": "Idioma"},
    "tagline": {"en": "Find the signal. Ignore the noise.", "hi": "संकेत पहचानें। शोर को नज़रअंदाज़ करें।",
                "pt": "Encontre o sinal. Ignore o ruído."},
    "choose_stock": {"en": "Choose an NSE stock", "hi": "NSE का शेयर चुनें", "pt": "Escolha uma ação da NSE"},
    "analyse": {"en": "Analyse", "hi": "विश्लेषण करें", "pt": "Analisar"},
    "refresh": {"en": "Refresh with latest data", "hi": "ताज़ा डेटा से दोबारा चलाएँ", "pt": "Atualizar com dados recentes"},
    "how_title": {"en": "How it works", "hi": "यह कैसे काम करता है", "pt": "Como funciona"},
    "how_1": {"en": "Prices and metrics are computed from market data by code, never by the AI.",
              "hi": "दाम और आँकड़े कोड से बाज़ार डेटा से निकाले जाते हैं, AI से कभी नहीं।",
              "pt": "Preços e métricas são calculados por código a partir dos dados de mercado, nunca pela IA."},
    "how_2": {"en": "News is read by an isolated reader that treats it as data, never as instructions.",
              "hi": "ख़बरें एक अलग रीडर पढ़ता है जो उन्हें डेटा मानता है, निर्देश कभी नहीं।",
              "pt": "As notícias são lidas por um leitor isolado, que as trata como dados, nunca como instruções."},
    "how_3": {"en": "Every claim must cite a source passage; claims that fail are rejected and counted.",
              "hi": "हर दावे को किसी स्रोत के अंश का हवाला देना होता है; जो दावे विफल हों, हटा दिए जाते हैं और गिने जाते हैं।",
              "pt": "Toda afirmação precisa citar um trecho da fonte; as que falham são rejeitadas e contadas."},
    "tab_research": {"en": "🔎 Stock research", "hi": "🔎 शेयर शोध", "pt": "🔎 Pesquisa da ação"},
    "tab_portfolio": {"en": "📒 Paper portfolio", "hi": "📒 पेपर पोर्टफ़ोलियो", "pt": "📒 Carteira simulada"},
    "tab_selftest": {"en": "🛡️ Attack self-test", "hi": "🛡️ हमला परीक्षण", "pt": "🛡️ Autoteste de ataques"},
    "landing_title": {"en": "An AI research desk that is right, sourced and hard to fool",
                      "hi": "एक AI रिसर्च डेस्क जो सही हो, स्रोत बताए और जिसे बहकाना मुश्किल हो",
                      "pt": "Uma mesa de pesquisa com IA que acerta, cita fontes e é difícil de enganar"},
    "landing_text": {"en": "Pick a stock on the left and press **Analyse**. You will get plain-language research where "
                           "every statement links to the exact passage it came from.",
                     "hi": "बाईं ओर एक शेयर चुनें और **विश्लेषण करें** दबाएँ। आपको आसान भाषा में शोध मिलेगा, जिसमें हर बात "
                           "उस अंश से जुड़ी होगी जहाँ से वह आई है।",
                     "pt": "Escolha uma ação à esquerda e clique em **Analisar**. Você recebe uma pesquisa em linguagem "
                           "simples, em que cada afirmação leva ao trecho exato de onde veio."},
    "means_title": {"en": "🧭 What this means for you", "hi": "🧭 आपके लिए इसका क्या मतलब है",
                    "pt": "🧭 O que isso significa para você"},
    "listen": {"en": "🔊 Listen", "hi": "🔊 सुनें", "pt": "🔊 Ouvir"},
    "stop": {"en": "⏹ Stop", "hi": "⏹ रोकें", "pt": "⏹ Parar"},
    "listen_ai": {"en": "🎧 Listen with an Indian AI voice (Gnani)", "hi": "🎧 भारतीय AI आवाज़ में सुनें (Gnani)",
                  "ta": "🎧 இந்திய AI குரலில் கேளுங்கள் (Gnani)", "pt": "🎧 Ouvir com voz indiana de IA (Gnani)"},
    "glossary_title": {"en": "📖 Glossary — words in plain language", "hi": "📖 शब्दावली — आसान भाषा में",
                       "pt": "📖 Glossário — termos em linguagem simples"},
    "sources_note": {"en": "Claims below quote their sources in the original language (English).",
                     "hi": "नीचे के दावे अपने स्रोतों को मूल भाषा (अंग्रेज़ी) में उद्धृत करते हैं।",
                     "pt": "As afirmações abaixo citam as fontes no idioma original (inglês)."},
    "chart_desc": {"en": "Chart description: closing price over the last 12 months, between ₹{lo} and ₹{hi}; latest ₹{last}.",
                   "hi": "चार्ट का विवरण: पिछले 12 महीनों का बंद भाव, ₹{lo} से ₹{hi} के बीच; ताज़ा ₹{last}।",
                   "pt": "Descrição do gráfico: preço de fechamento nos últimos 12 meses, entre ₹{lo} e ₹{hi}; último ₹{last}."},
    # ---- plain-language summary sentences ----
    "perf_up": {"en": "Over the last 4 weeks {name} rose {x}%, {cmp} the NIFTY 50 ({y}%).",
                "hi": "पिछले 4 हफ़्तों में {name} {x}% बढ़ा, जो NIFTY 50 ({y}%) से {cmp} रहा।",
                "pt": "Nas últimas 4 semanas, {name} subiu {x}%, {cmp} o NIFTY 50 ({y}%)."},
    "perf_down": {"en": "Over the last 4 weeks {name} fell {x}%, {cmp} the NIFTY 50 ({y}%).",
                  "hi": "पिछले 4 हफ़्तों में {name} {x}% गिरा, जो NIFTY 50 ({y}%) से {cmp} रहा।",
                  "pt": "Nas últimas 4 semanas, {name} caiu {x}%, {cmp} o NIFTY 50 ({y}%)."},
    "better": {"en": "doing better than", "hi": "बेहतर", "pt": "melhor que"},
    "worse": {"en": "doing worse than", "hi": "कमज़ोर", "pt": "pior que"},
    "risk": {"en": "Its price swings (volatility) are about {v}% a year — {level} a typical large Indian stock.",
             "hi": "इसके दाम का उतार-चढ़ाव (वोलैटिलिटी) सालाना लगभग {v}% है — एक आम बड़े भारतीय शेयर से {level}।",
             "pt": "As oscilações do preço (volatilidade) são de cerca de {v}% ao ano — {level} uma ação grande típica da Índia."},
    "calmer": {"en": "calmer than", "hi": "कम", "pt": "mais calmas que"},
    "similar": {"en": "similar to", "hi": "लगभग बराबर", "pt": "parecidas com"},
    "wilder": {"en": "more volatile than", "hi": "ज़्यादा", "pt": "mais fortes que"},
    "from_high": {"en": "It is {d}% below its highest price of the past year.",
                  "hi": "यह पिछले एक साल के अपने सबसे ऊँचे दाम से {d}% नीचे है।",
                  "pt": "Ela está {d}% abaixo do maior preço do último ano."},
    "forecast": {"en": "Our desk gives a {p}% chance that it beats the index over the next 4 weeks. Close to 50% means "
                       "nobody — including us — can reliably predict such a short horizon; be wary of anyone who "
                       "claims certainty.",
                 "hi": "हमारी डेस्क के अनुसार अगले 4 हफ़्तों में इसके इंडेक्स से बेहतर करने की संभावना {p}% है। 50% के "
                       "आसपास का मतलब है कि इतने कम समय का अनुमान कोई भी — हम भी — भरोसे से नहीं लगा सकता; जो "
                       "निश्चितता का दावा करे, उससे सावधान रहें।",
                 "pt": "Nossa mesa estima {p}% de chance de ela superar o índice nas próximas 4 semanas. Perto de 50% "
                       "significa que ninguém — nem nós — consegue prever com segurança um prazo tão curto; desconfie "
                       "de quem promete certeza."},
    "watch": {"en": "What to watch: news that changes the company's business, and RBI interest-rate decisions.",
              "hi": "किस पर नज़र रखें: कंपनी के कारोबार को बदलने वाली ख़बरें और RBI की ब्याज दर से जुड़े फ़ैसले।",
              "pt": "O que observar: notícias que mudam o negócio da empresa e as decisões de juros do RBI."},
    "closing": {"en": "This is education, not advice.", "hi": "यह शिक्षा है, सलाह नहीं।",
                "pt": "Isto é educação, não recomendação."},
}

GLOSSARY: dict[str, list[tuple[str, str]]] = {
    "en": [
        ("Index (NIFTY 50)", "The average of 50 large Indian companies — a yardstick for 'the market'."),
        ("Volatility", "How much the price jumps up and down. Higher means riskier."),
        ("Drawdown", "The biggest fall from a previous high. A -15% drawdown means ₹1,00,000 became ₹85,000 at worst."),
        ("Sharpe ratio", "Extra return earned for each unit of risk taken. Higher is better; below 0 means it lost to a safe deposit."),
        ("Beta", "How much a stock tends to move when the market moves 1%."),
        ("Probability", "60% means: in 10 similar situations, it would happen about 6 times — not a promise."),
        ("Paper trading", "Practising with pretend money. No real money is ever used here."),
    ],
    "hi": [
        ("इंडेक्स (NIFTY 50)", "भारत की 50 बड़ी कंपनियों का औसत — 'बाज़ार' को मापने का पैमाना।"),
        ("वोलैटिलिटी", "दाम कितना ऊपर-नीचे होता है। ज़्यादा = ज़्यादा जोखिम।"),
        ("ड्रॉडाउन", "पिछली ऊँचाई से सबसे बड़ी गिरावट। -15% का मतलब ₹1,00,000 सबसे बुरे समय में ₹85,000 रह गए।"),
        ("शार्प रेशियो", "लिए गए हर जोखिम पर कितना अतिरिक्त रिटर्न मिला। ज़्यादा बेहतर; 0 से कम का मतलब सुरक्षित जमा से भी कम।"),
        ("बीटा", "बाज़ार 1% हिले तो शेयर आम तौर पर कितना हिलता है।"),
        ("संभावना", "60% का मतलब: ऐसी 10 स्थितियों में लगभग 6 बार ऐसा होगा — यह वादा नहीं है।"),
        ("पेपर ट्रेडिंग", "नकली पैसों से अभ्यास। यहाँ कभी असली पैसा इस्तेमाल नहीं होता।"),
    ],
    "pt": [
        ("Índice (NIFTY 50)", "A média de 50 grandes empresas indianas — a régua para medir 'o mercado'."),
        ("Volatilidade", "O quanto o preço sobe e desce. Maior significa mais risco."),
        ("Drawdown", "A maior queda a partir de um pico anterior. -15% significa que ₹1,00,000 viraram ₹85,000 no pior momento."),
        ("Índice de Sharpe", "Retorno extra para cada unidade de risco assumida. Quanto maior, melhor; abaixo de 0, perdeu para uma aplicação segura."),
        ("Beta", "Quanto a ação costuma se mover quando o mercado se move 1%."),
        ("Probabilidade", "60% significa: em 10 situações parecidas, aconteceria cerca de 6 vezes — não é promessa."),
        ("Operação simulada", "Praticar com dinheiro de mentira. Nenhum dinheiro real é usado aqui."),
    ],
}


# ---- Tamil (தமிழ்), hand-translated ----
_TA = {
    "disclaimer": "**கல்வி நோக்கிலான ஆய்வு, முதலீட்டு ஆலோசனை அல்ல.** பொதுவில் கிடைக்கும் தரவுகள் என்ன சொல்கின்றன என்பதை Signal Desk விளக்குகிறது; வாங்கவோ, விற்கவோ, வைத்திருக்கவோ சொல்வதில்லை. காகித வர்த்தகம் மட்டுமே, எந்த லாபமும் உறுதியளிக்கப்படவில்லை, சந்தையில் இடர் உண்டு.",
    "language": "மொழி",
    "tagline": "சமிக்ஞையைக் கண்டறியுங்கள். இரைச்சலைத் தவிர்த்திடுங்கள்.",
    "choose_stock": "NSE பங்கைத் தேர்ந்தெடுக்கவும்",
    "analyse": "பகுப்பாய்வு செய்",
    "refresh": "சமீபத்திய தரவுடன் புதுப்பி",
    "how_title": "இது எப்படி வேலை செய்கிறது",
    "how_1": "விலைகளும் அளவீடுகளும் சந்தைத் தரவிலிருந்து நிரலால் கணக்கிடப்படுகின்றன, AI ஆல் ஒருபோதும் அல்ல.",
    "how_2": "செய்திகளை ஒரு தனிமைப்படுத்தப்பட்ட வாசிப்பான் படிக்கிறது; அவற்றைத் தரவாக மட்டுமே கருதுகிறது, கட்டளைகளாக அல்ல.",
    "how_3": "ஒவ்வொரு கூற்றும் ஒரு மூலப் பகுதியை மேற்கோள் காட்ட வேண்டும்; தோல்வியடையும் கூற்றுகள் நிராகரிக்கப்பட்டு எண்ணப்படுகின்றன.",
    "tab_research": "🔎 பங்கு ஆய்வு",
    "tab_portfolio": "📒 காகிதப் போர்ட்ஃபோலியோ",
    "tab_selftest": "🛡️ தாக்குதல் சுய-சோதனை",
    "landing_title": "சரியான, ஆதாரத்துடன் கூடிய, ஏமாற்றக் கடினமான AI ஆய்வு மேசை",
    "landing_text": "இடதுபுறம் ஒரு பங்கைத் தேர்ந்தெடுத்து **பகுப்பாய்வு செய்** என்பதை அழுத்தவும். ஒவ்வொரு கூற்றும் அது வந்த சரியான பகுதியுடன் இணைக்கப்பட்ட, எளிய மொழியிலான ஆய்வைப் பெறுவீர்கள்.",
    "means_title": "🧭 இது உங்களுக்கு என்ன அர்த்தம்",
    "listen": "🔊 கேளுங்கள்",
    "stop": "⏹ நிறுத்து",
    "glossary_title": "📖 சொற்களஞ்சியம் — எளிய மொழியில்",
    "sources_note": "கீழே உள்ள கூற்றுகள் தங்கள் மூலங்களை அசல் மொழியில் (ஆங்கிலம்) மேற்கோள் காட்டுகின்றன.",
    "chart_desc": "வரைபட விளக்கம்: கடந்த 12 மாதங்களின் இறுதி விலை, ₹{lo} முதல் ₹{hi} வரை; சமீபத்தியது ₹{last}.",
    "perf_up": "கடந்த 4 வாரங்களில் {name} {x}% உயர்ந்தது; இது NIFTY 50 ({y}%) ஐ விட {cmp}.",
    "perf_down": "கடந்த 4 வாரங்களில் {name} {x}% சரிந்தது; இது NIFTY 50 ({y}%) ஐ விட {cmp}.",
    "better": "சிறந்தது",
    "worse": "பலவீனமானது",
    "risk": "இதன் விலை ஏற்ற இறக்கம் (வோலட்டிலிட்டி) ஆண்டுக்கு சுமார் {v}% — ஒரு வழக்கமான பெரிய இந்தியப் பங்கை விட {level}.",
    "calmer": "குறைவு",
    "similar": "ஏறக்குறைய சமம்",
    "wilder": "அதிகம்",
    "from_high": "இது கடந்த ஓராண்டின் அதிகபட்ச விலையிலிருந்து {d}% கீழே உள்ளது.",
    "forecast": "அடுத்த 4 வாரங்களில் இது குறியீட்டை விடச் சிறப்பாகச் செயல்பட {p}% வாய்ப்பு உள்ளதாக எங்கள் மேசை மதிப்பிடுகிறது. 50% க்கு அருகில் என்றால், இவ்வளவு குறுகிய காலத்தை யாராலும் — எங்களாலும் — நம்பகமாகக் கணிக்க முடியாது; உறுதி அளிப்பவர்களிடம் எச்சரிக்கையாக இருங்கள்.",
    "watch": "கவனிக்க வேண்டியவை: நிறுவனத்தின் வணிகத்தை மாற்றும் செய்திகள் மற்றும் RBI வட்டி விகித முடிவுகள்.",
    "closing": "இது கல்வி, ஆலோசனை அல்ல.",
}
for _key, _text in _TA.items():
    T[_key]["ta"] = _text

GLOSSARY["ta"] = [
    ("குறியீடு (NIFTY 50)", "இந்தியாவின் 50 பெரிய நிறுவனங்களின் சராசரி — 'சந்தையை' அளக்கும் அளவுகோல்."),
    ("வோலட்டிலிட்டி", "விலை எவ்வளவு ஏறி இறங்குகிறது. அதிகம் என்றால் இடர் அதிகம்."),
    ("டிராடவுன்", "முந்தைய உச்சத்திலிருந்து மிகப்பெரிய வீழ்ச்சி. -15% என்றால் ₹1,00,000 மோசமான நேரத்தில் ₹85,000 ஆனது."),
    ("ஷார்ப் விகிதம்", "எடுத்த ஒவ்வொரு அலகு இடருக்கும் கிடைத்த கூடுதல் வருமானம். அதிகம் சிறந்தது; 0க்குக் கீழே என்றால் பாதுகாப்பான வைப்பை விடக் குறைவு."),
    ("பீட்டா", "சந்தை 1% நகரும்போது பங்கு பொதுவாக எவ்வளவு நகர்கிறது."),
    ("நிகழ்தகவு", "60% என்றால்: இதுபோன்ற 10 சூழல்களில் சுமார் 6 முறை நடக்கும் — இது வாக்குறுதி அல்ல."),
    ("காகித வர்த்தகம்", "போலி பணத்தில் பயிற்சி. இங்கு உண்மையான பணம் ஒருபோதும் பயன்படுத்தப்படுவதில்லை."),
]


def t(key: str, lang: str = "en", **kwargs: object) -> str:
    """Translate a text key into the language, falling back to English, and fill in placeholders."""
    entry = T[key]
    text = entry.get(lang) or entry["en"]
    return text.format(**kwargs) if kwargs else text


def format_inr(value: float, decimals: int = 0) -> str:
    """Indian digit grouping: 1000000 -> '10,00,000' (lakh/crore style)."""
    negative = value < 0
    whole, _, frac = f"{abs(value):.{decimals}f}".partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups: list[str] = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join(groups + [tail])
    out = whole + (f".{frac}" if decimals else "")
    return f"-{out}" if negative else out
