import requests
import streamlit as st
from agent import agent
from db import save_lead

ALERT_URL = "http://localhost:5678/webhook/agent-lead"
AVATARS = {"user": "🧑", "assistant": "🤖"}
IDEAS = ["What services do you offer?", "I need an online store", "Tell me about your courses"]

st.set_page_config(page_title="Nova | Software Tech", page_icon="🤖")
st.title("🤖 Nova")
st.caption("AI assistant of Software Tech Company · Demo")

if "chat" not in st.session_state:
    st.session_state.chat = []
    st.session_state.need = None
    st.session_state.last = "other"


def show(role, message):
    with st.chat_message(role, avatar=AVATARS[role]):
        st.write(message.replace("$", "\\$"))


def send_alert(name, email, need):
    try:
        reply = requests.post(ALERT_URL, json={"name": name, "email": email, "need": need}, timeout=10)
        return reply.ok
    except requests.RequestException:
        return False


with st.sidebar:
    st.subheader("Software Tech Company")
    st.write("Websites · Apps · AI · Marketing · Courses")
    if st.button("🧑‍💼 Talk to our team", use_container_width=True):
        st.session_state.need = "Asked to talk to the team"
    if st.button("🔄 New chat", use_container_width=True):
        st.session_state.clear()
        st.rerun()

show("assistant", "Hi! I'm Nova. Tell me about your business or what you want to build.")
for role, message in st.session_state.chat:
    show(role, message)

text = st.chat_input("Type your message")

# Quick buttons at the start of a chat
if not st.session_state.chat:
    for column, idea in zip(st.columns(len(IDEAS)), IDEAS):
        if column.button(idea, use_container_width=True):
            text = idea

if text:
    show("user", text)
    history = [{"role": r, "content": m} for r, m in st.session_state.chat]
    with st.spinner("Nova is typing..."):
        result = agent.invoke({"message": text, "history": history,
                               "last_service": st.session_state.last})
    show("assistant", result["answer"])
    st.session_state.chat += [("user", text), ("assistant", result["answer"])]
    if result["service"] != "other":
        st.session_state.last = result["service"]
    if result["intent"] in ("contact", "human"):
        st.session_state.need = text

if st.session_state.need:
    with st.form("lead"):
        name = st.text_input("Name")
        email = st.text_input("Email")
        if st.form_submit_button("Send"):
            if name and "@" in email:
                save_lead(name, email, st.session_state.need)
                if send_alert(name, email, st.session_state.need):
                    note = f"Thank you, {name}. Our team has been alerted."
                else:
                    note = f"Thank you, {name}. Your details are saved."
                st.session_state.chat.append(("assistant", note))
                st.session_state.need = None
                st.rerun()
            else:
                st.error("Please enter your name and a valid email.")
