import json
import re
import ollama
from knowledge import SERVICES

SCHEMA = {
    "type": "object",
    "properties": {"intent": {"type": "string", "enum": ["price", "info", "contact", "human"]}},
    "required": ["intent"],
}

RULES = """Classify the customer message.
price: asks about cost
info: asks a question, describes their business, or makes small talk
contact: clearly asks to start, buy or be contacted
human: complaint, refund or asks for a person"""

HUMAN_WORDS = r"\b(refund|money back|complaint|manager|human|real person|talk to a person|included?|includes|discount|bullshit|useless|angry)\b"
CONTACT_WORDS = r"\b(contact|call me|email me|start|buy|hire|order|enrol|enroll|book)\b"
PRICE_WORDS = r"\b(price|prices|cost|costs|charges?|rate|fees?|how much|budget|expensive|cheap|quote)\b"
GREETING = r"(hi|hello|hey|salam|assalam o alaikum|how are you|good morning|good evening)( there)?[\s!.?]*"
THANKS = r"(ok |okay )?(thanks|thank you|shukriya|bye|goodbye)( so much)?[\s!.?]*"


def find_service(text):
    for key, (words, _, _) in SERVICES.items():
        if re.search(rf"\b({words})\b", text):
            return key
    return "other"


def understand(message):
    text = message.lower().strip()

    if re.fullmatch(GREETING, text):
        return {"intent": "greet", "service": "other"}
    if re.fullmatch(THANKS, text):
        return {"intent": "thanks", "service": "other"}

    service = find_service(text)

    # Code decides the clear cases; the AI is asked only for the rest
    if re.search(HUMAN_WORDS, text):
        intent = "human"
    elif re.search(PRICE_WORDS, text):
        intent = "price"
    elif re.search(CONTACT_WORDS, text):
        intent = "contact"
    else:
        reply = ollama.chat(
            model="llama3.2:3b",
            messages=[{"role": "system", "content": RULES},
                      {"role": "user", "content": message}],
            format=SCHEMA,
            options={"temperature": 0},
        )
        intent = json.loads(reply["message"]["content"])["intent"]
        if intent in ("price", "contact"):
            intent = "info"

    return {"intent": intent, "service": service}
