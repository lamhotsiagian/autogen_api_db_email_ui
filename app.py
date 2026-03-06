import asyncio
import streamlit as st
from agent_backend import ask_agent

st.set_page_config(page_title="AutoGen Ops Chat", page_icon="🤖", layout="centered")

st.title("🤖 AutoGen Ops Chat")
st.caption("Chat UI for API lookup, SQLite notes, email actions, and weather")

with st.sidebar:
    st.subheader("Examples")
    st.markdown(
        """
- Get user 1 from API
- Save note for cust-001 saying customer needs onboarding
- Show notes for cust-001
- Send email to demo@example.com with a follow-up summary
- What's the weather in Austin?
- Get user 2 and email a short summary to demo@example.com
        """
    )

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "Hi! I can call an API, store/retrieve SQLite notes, send email, and check weather."
            ),
        }
    ]

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Ask the agent to call API, use DB, send email, or check weather...")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                response = asyncio.run(ask_agent(prompt))
            except Exception as e:
                response = f"Error: {e}"
        st.markdown(response)

    st.session_state.messages.append({"role": "assistant", "content": response})
