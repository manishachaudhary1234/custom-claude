from custom_claude.config import config
from custom_claude.observability.logger import get_logger

logger = get_logger(__name__)

def get_llm():
    """ Return the right langchain llm based on config """
    provider = config["llm"]["provider"]
    model = config["llm"]["model"]

    logger.info(f"Using LLM Provider: {provider}, model: {model}")

    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(model=model)
    
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(model=model)

def get_embedder():
    """ Return the right lanchain embedder based on config """
    provider = config["embeddings"]["provider"]
    model = config["embeddings"]["model"]

    logger.info(f"Using embedding provider :{provider}, model: {model}")
    if provider == "huggingface":
        from langchain_huggingface import HuggingFaceEmbeddings
        return HuggingFaceEmbeddings(model=model)
    from langchain_openai import OpenAIEmbeddings
    return OpenAIEmbeddings(model=model)