
from langchain_ollama import ChatOllama


def get_llm():
    """
    Creates and returns the local Qwen2.5 language model.
    """

    llm = ChatOllama(
        model="qwen2.5:7b",
        temperature=0,
        base_url="http://localhost:11434",
    )

    return llm
