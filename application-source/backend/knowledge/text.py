"""Tokenisation, light stemming and plain-language -> legal-term expansion."""

from __future__ import annotations

import re

_TOKEN = re.compile(r"[a-z0-9]+|[ऀ-ॿ]+", re.I)

STOPWORDS = frozenset(
    """a an and are as at be been being but by can could did do does doing done for from had has have
    having he her here hers him his how i if in into is it its itself just me my myself no nor not of off
    on once only or other our ours out over own same she should so some such than that the their them
    then there these they this those through to too under until up very was we were what when where which
    while who whom why will with would you your yours shall may any such said thereof therein whereof
    whereas also upon within without per etc mr mrs ms sir madam please tell know want need get got
    happened happen someone something anything one also""".split()
)

# Plain-language and Hinglish / Hindi words -> legal vocabulary used in statutes.
SYNONYMS: dict[str, str] = {
    "cheat": "cheating dishonestly deceive", "cheated": "cheating dishonestly deceive",
    "fraud": "cheating fraudulently dishonestly", "scam": "cheating fraudulently", "scammed": "cheating fraudulently",
    "dhokha": "cheating", "dhoka": "cheating", "धोखा": "cheating", "धोखाधड़ी": "cheating fraud",
    "beat": "hurt assault criminal force", "beaten": "hurt assault", "slap": "hurt assault criminal force",
    "slapped": "hurt assault criminal force", "hit": "hurt assault", "attack": "assault hurt", "attacked": "assault hurt",
    "maarpeet": "hurt assault", "marpeet": "hurt assault", "मारपीट": "hurt assault",
    "steal": "theft", "stole": "theft", "stolen": "theft stolen property", "robbed": "robbery theft",
    "snatch": "snatching theft", "snatched": "snatching theft", "chori": "theft", "चोरी": "theft",
    "kill": "murder culpable homicide death", "killed": "murder culpable homicide death", "murdered": "murder",
    "हत्या": "murder", "qatl": "murder",
    "rape": "rape sexual assault", "बलात्कार": "rape", "molest": "outraging modesty sexual harassment",
    "molested": "outraging modesty sexual harassment", "eveteasing": "sexual harassment insult modesty",
    "stalking": "stalking", "stalk": "stalking",
    "dowry": "dowry cruelty", "dahej": "dowry", "दहेज": "dowry",
    "divorce": "divorce dissolution marriage", "talaq": "divorce", "तलाक": "divorce",
    "alimony": "maintenance permanent alimony", "kharcha": "maintenance", "guzara": "maintenance",
    "bail": "bail bond", "zamanat": "bail", "जमानत": "bail",
    "arrest": "arrest", "arrested": "arrest custody", "custody": "custody",
    "fir": "information cognizable police first information report",
    "complaint": "complaint", "police": "police officer station",
    "landlord": "lessor lease rent", "tenant": "lessee lease rent", "rent": "rent lease", "kiraya": "rent lease",
    "किराया": "rent lease", "deposit": "deposit refund",
    "cheque": "cheque dishonour insufficiency funds", "check": "cheque", "bounce": "dishonour cheque",
    "bounced": "dishonour cheque",
    "online": "computer electronic", "cyber": "computer resource electronic", "hack": "hacking computer",
    "hacked": "computer resource unauthorised access", "otp": "cheating personation computer",
    "upi": "electronic fund transfer cheating", "phishing": "cheating personation computer",
    "salary": "wages payment", "wages": "wages", "tankhwah": "wages", "pf": "provident fund",
    "harass": "harassment", "harassed": "harassment cruelty", "harassment": "harassment",
    "threat": "criminal intimidation", "threatened": "criminal intimidation", "dhamki": "criminal intimidation",
    "abuse": "insult abuse", "abused": "insult abuse",
    "defame": "defamation", "defamed": "defamation", "badnaam": "defamation",
    "accident": "accident motor vehicle negligence compensation", "hitandrun": "hit and run accident",
    "drunk": "drunken driving alcohol", "challan": "penalty fine",
    "property": "property", "land": "immovable property land", "zameen": "land property",
    "inheritance": "succession heir", "will": "will testament", "wasiyat": "will",
    "daughter": "daughter coparcener", "ancestral": "coparcenary joint family",
    "child": "child", "minor": "minor child", "kidnap": "kidnapping abduction", "kidnapped": "kidnapping abduction",
    "consumer": "consumer complaint deficiency", "defective": "defect deficiency product",
    "refund": "refund deficiency service", "warranty": "defect product",
    "rti": "information public authority", "information": "information",
    "bribe": "bribery gratification", "rishwat": "bribery",
    "suicide": "abetment suicide", "missing": "missing person",
    "neighbour": "nuisance trespass", "trespass": "trespass", "encroachment": "encroachment trespass",
    "privacy": "privacy", "photos": "images", "morphed": "obscene electronic", "blackmail": "extortion",
    "sextortion": "extortion obscene", "nude": "obscene sexually explicit",
    "job": "employment", "fired": "termination dismissal", "terminated": "termination",
    "maternity": "maternity benefit", "pregnant": "maternity",
    "lawyer": "advocate legal aid", "vakil": "advocate", "free": "free legal aid",
}

_SUFFIXES = ("ations", "ation", "ments", "ment", "ings", "ing", "ness", "ies", "ied", "ed", "es", "ly", "s")


def stem(token: str) -> str:
    if not token.isascii() or len(token) <= 4 or token.isdigit():
        return token
    for suffix in _SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= 4:
            if suffix in ("ies", "ied"):
                return token[: -len(suffix)] + "y"
            return token[: -len(suffix)]
    return token


def tokenize(text: str, keep_stopwords: bool = False) -> list[str]:
    tokens = [t.lower() for t in _TOKEN.findall(text or "")]
    if not keep_stopwords:
        tokens = [t for t in tokens if t not in STOPWORDS]
    return [stem(t) for t in tokens]


def expand_query(text: str) -> str:
    """Append legal vocabulary for colloquial / Hindi words found in the query."""
    words = [w.lower() for w in _TOKEN.findall(text or "")]
    joined = " ".join(words)
    extra = []
    for phrase, expansion in (("hit and run", "hitandrun"), ("check bounce", "bounce"), ("eve teasing", "eveteasing"),
                              ("maar peet", "maarpeet"), ("mar peet", "marpeet")):
        if phrase in joined:
            extra.append(SYNONYMS[expansion])
    for word in words:
        if word in SYNONYMS:
            extra.append(SYNONYMS[word])
    return f"{text} {' '.join(extra)}".strip() if extra else text
