import os
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_community.chat_message_histories import SQLChatMessageHistory


def get_llm() -> ChatOpenAI:
    return ChatOpenAI(
        model="llama-3.3-70b-versatile",
        api_key=os.getenv("GROQ_API_KEY"),
        base_url=os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1"),
        temperature=0.7,
        streaming=True
    )


def get_prompt() -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages([
        ("system", "You are a helpful AI assistant. Answer questions clearly and concisely."),
        MessagesPlaceholder(variable_name="history"),
        ("human", "{input}")
    ])


def get_chain():
    prompt = get_prompt()
    llm = get_llm()
    return prompt | llm


def get_history(session_id: str, db_path: str) -> SQLChatMessageHistory:
    return SQLChatMessageHistory(
        session_id=session_id,
        connection_string=f"sqlite:///{db_path}"
    )


def get_chain_with_history(db_path: str) -> RunnableWithMessageHistory:
    return RunnableWithMessageHistory(
        runnable=get_chain(),
        get_session_history=lambda sid: get_history(sid, db_path),
        input_messages_key="input",
        history_messages_key="history"
    )


def chat(chain_with_history: RunnableWithMessageHistory, session_id: str, user_message: str):
    for chunk in chain_with_history.stream(
        {"input": user_message},
        config={"configurable": {"session_id": session_id}}
    ):
        if hasattr(chunk, 'content'):
            yield chunk.content
