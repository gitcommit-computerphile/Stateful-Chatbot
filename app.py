import os
import streamlit as st
from dotenv import load_dotenv
from langchain_community.chat_message_histories import SQLChatMessageHistory
from langchain_core.messages import HumanMessage, AIMessage
import database
import chatbot

load_dotenv()

DB_PATH = os.getenv("DB_PATH", "chat_history.db")


def initialize_app() -> None:
    if st.session_state.get("db_initialized"):
        return

    database.initialize_db(DB_PATH)

    sessions = database.get_all_sessions(DB_PATH)
    if not sessions:
        first_id = database.create_session(DB_PATH, "Conversation 1")
        st.session_state["current_session_id"] = first_id
    else:
        st.session_state["current_session_id"] = sessions[0]["session_id"]

    st.session_state["chain_with_history"] = chatbot.get_chain_with_history(DB_PATH)
    st.session_state["db_initialized"] = True


def load_chat_history(session_id: str) -> list[dict]:
    history = SQLChatMessageHistory(
        session_id=session_id,
        connection_string=f"sqlite:///{DB_PATH}"
    )
    messages = history.messages
    result = []
    for msg in messages:
        if isinstance(msg, HumanMessage):
            result.append({"role": "user", "content": msg.content})
        elif isinstance(msg, AIMessage):
            result.append({"role": "assistant", "content": msg.content})
    return result


def render_sidebar() -> None:
    with st.sidebar:
        st.title("Grok Chatbot")

        if st.button("➕ New Conversation", use_container_width=True):
            sessions = database.get_all_sessions(DB_PATH)
            num = len(sessions) + 1
            new_id = database.create_session(DB_PATH, f"Conversation {num}")
            st.session_state["current_session_id"] = new_id
            st.rerun()

        st.divider()
        st.subheader("Sessions")

        sessions = database.get_all_sessions(DB_PATH)
        if sessions:
            for session in sessions:
                col1, col2, col3 = st.columns([3, 1, 1])

                with col1:
                    if st.button(
                        session["session_name"],
                        use_container_width=True,
                        key=f"btn_{session['session_id']}"
                    ):
                        st.session_state["current_session_id"] = session["session_id"]
                        st.rerun()

                with col2:
                    if st.button("✏️", key=f"rename_{session['session_id']}", help="Rename"):
                        st.session_state[f"renaming_{session['session_id']}"] = True
                        st.rerun()

                with col3:
                    if st.button("🗑️", key=f"delete_{session['session_id']}", help="Delete"):
                        database.delete_session(DB_PATH, session["session_id"])
                        if st.session_state.get("current_session_id") == session["session_id"]:
                            remaining = database.get_all_sessions(DB_PATH)
                            if remaining:
                                st.session_state["current_session_id"] = remaining[0]["session_id"]
                        st.rerun()

                if st.session_state.get(f"renaming_{session['session_id']}"):
                    new_name = st.text_input(
                        "New name:",
                        value=session["session_name"],
                        key=f"input_{session['session_id']}"
                    )
                    if st.button("Save", key=f"save_{session['session_id']}"):
                        database.rename_session(DB_PATH, session["session_id"], new_name)
                        st.session_state[f"renaming_{session['session_id']}"] = False
                        st.rerun()


def render_chat_messages(session_id: str) -> None:
    history = load_chat_history(session_id)
    for msg in history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])


def handle_user_input() -> None:
    if prompt := st.chat_input("Type your message..."):
        session_id = st.session_state.get("current_session_id")

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            chain = st.session_state.get("chain_with_history")
            if chain:
                response_placeholder = st.empty()
                response_text = ""
                for chunk in chatbot.chat(chain, session_id, prompt):
                    response_text += chunk
                    response_placeholder.markdown(response_text)

                database.update_session_timestamp(DB_PATH, session_id)


def main() -> None:
    st.set_page_config(
        page_title="Grok Chatbot",
        layout="wide"
    )

    initialize_app()
    render_sidebar()

    st.title("Chat with Grok AI")

    session_id = st.session_state.get("current_session_id")
    if session_id:
        render_chat_messages(session_id)
        handle_user_input()
    else:
        st.warning("No session selected")


if __name__ == "__main__":
    main()
