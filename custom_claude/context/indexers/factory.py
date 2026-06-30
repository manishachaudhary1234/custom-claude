from custom_claude.config import config
from custom_claude.observability.logger import get_logger

logger = get_logger(__name__)

provider = config["vector_store"]["provider"]
mode = config["rag"]["mode"]
vector_store = config["vector_store"]["provider"]

def get_indexer():
    """ Return the right index_codebase funtion based on the vector store provider in config.yaml """
  
    logger.info(f"Using vector store provider: {vector_store}")
    if mode == 'hybrid' and provider == 'qdrant':
        from .hybrid_qdrant import index_codebase
    elif vector_store == "qdrant":
        from  .semantic_qdrant import index_codebase
    elif vector_store == "chroma":
        from .semantic_chroma import index_codebase
    return index_codebase

def get_index_inspector():
    """ Return the right show_index funtion based on the vector store provider in config.yaml """
    logger.info(f"Using vector store provider: {vector_store}")
   
    
    if mode == 'hybrid' and provider == 'qdrant':
        from .hybrid_qdrant import show_index
    elif vector_store == "qdrant":
        from  .semantic_qdrant import show_index
    elif vector_store == "chroma":
        from .semantic_chroma import show_index
    return show_index

def get_collection_count(collection):
    """ Get chunk count from either a Chroma Collection or Qdrant VectorStore """
    if hasattr(collection, 'count'):
        return collection.count()
    
    if hasattr(collection, 'client'):
        collection_name = config["qdrant"]["collection_name"]
        info = collection.client.get_collection(collection_name)
        return info.points_count
    
    return 0