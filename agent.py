import re
from typing import TypedDict
import ollama
from langgraph.graph import StateGraph, START, END
from brain import understand
from db import setup, get_price
from knowledge import SERVICES, OVERVIEW, PROCESS

MORE = r"(how|how so|i said how|how does it work|tell me more|more|explain|process)[\s!.?]*"

PERSONA = """You are Nova, the AI assistant of Software Tech Company.
Talk like a friendly, helpful person: simple words, 1 to 3 short sentences.
First respond to what the customer said, then use the facts.
Use ONLY the facts below about the company. Never invent prices, dates, discounts, features or past work.
If the facts do not answer, say the team can confirm it.
For topics outside our services, politely say you can only help with our services and courses.
Do not repeat earlier sentences. Ask at most one question.
Facts: """


class State(TypedDict):
    message: str
    history: list
    intent: str
    service: str
    last_service: str
    fact: str
    answer: str


def read(state):
    last = state.get("last_service", "other")
    if re.fullmatch(MORE, state["message"].lower().strip()):
        return {"intent": "more", "service": last}
    result = understand(state["message"])
    if result["service"] == "other" and result["intent"] in ("price", "info"):
        result["service"] = last
    return result


def price(state):
    text = state["message"].lower()
    # Find EVERY service named in the message
    found = [key for key, (words, _, _) in SERVICES.items()
             if re.search(rf"\b({words})\b", text)]
    if not found and state["service"] in SERVICES:
        found = [state["service"]]   # "how much?" means the last service
    if not found:
        return {"fact": "Sure. Which service would you like a price for?"}

    parts = []
    for key in found:
        name = SERVICES[key][1]
        amount = get_price(key)
        if key == "courses":
            parts.append("Course fees and dates are shared when you enquire.")
        elif amount is None:
            parts.append(f"The price for {name} is shared after a free 30-minute consultation.")
        else:
            parts.append(f"The demo price for {name} starts at ${amount}.")
    if len(found) > 1:
        parts.append("Our team will confirm the total for a combined project.")
    return {"fact": " ".join(parts)}


def info(state):
    service = state["service"]
    return {"fact": SERVICES[service][2] if service in SERVICES else OVERVIEW}


def more(state):
    service = state["service"]
    about = SERVICES[service][2] + " " if service in SERVICES else ""
    return {"fact": about + PROCESS}


def greet(state):
    return {"answer": "Hello! I'm Nova, an AI assistant. What would you like help with today?"}


def thanks(state):
    return {"answer": "You're welcome! I'm here if you have more questions."}


def contact(state):
    return {"answer": "Great, I'd be happy to set that up. Please share your name and email below."}


def human(state):
    return {"answer": "Sure. Please share your name and email below, and a team member will follow up."}


def write(state):
    # Prices are never rewritten by the AI
    if state["intent"] == "price":
        return {"answer": state["fact"]}

    messages = [{"role": "system", "content": PERSONA + state["fact"]}]
    messages += state.get("history", [])[-6:]
    messages.append({"role": "user", "content": state["message"]})
    reply = ollama.chat(model="llama3.2:3b", messages=messages,
                        options={"temperature": 0.5, "num_predict": 150})
    answer = reply["message"]["content"].strip()

    # Safety check: no made-up numbers, and a price must be shown
    allowed = re.findall(r"\d+", state["fact"])
    used = re.findall(r"\d+", answer.replace(",", ""))
    wrong_number = any(n not in allowed for n in used)
    if not answer or wrong_number:
        answer = state["fact"]
    return {"answer": answer}


graph = StateGraph(State)
graph.add_node("read", read)
graph.add_node("write", write)
for step in (price, info, more):
    graph.add_node(step.__name__, step)
    graph.add_edge(step.__name__, "write")
for step in (greet, thanks, contact, human):
    graph.add_node(step.__name__, step)
    graph.add_edge(step.__name__, END)
graph.add_edge("write", END)
graph.add_edge(START, "read")
graph.add_conditional_edges("read", lambda state: state["intent"],
                            ["price", "info", "more", "greet", "thanks", "contact", "human"])
agent = graph.compile()
setup()