import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

def get_llm(cls: type[any]):
    """
    Returns a configured ChatOpenAI instance for OpenRouter.
    """

    llm = ChatOpenAI(
        model=os.getenv("OPENROUTER_MODEL"),
        openai_api_key=os.getenv("OPENROUTER_API_KEY"),
        openai_api_base=os.getenv("OPENROUTER_BASE_URL"),
        temperature=0.0,)
    
    # LLM сама структурирует свой ответ под тип
    return llm.with_structured_output(cls)
