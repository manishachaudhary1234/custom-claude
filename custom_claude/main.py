import os
from pathlib import Path
from dotenv import load_dotenv
from rich.console import Console
from rich.prompt import Prompt
import chromadb

from custom_claude.observability.logger import get_logger
from custom_claude.config import config
from custom_claude.context.indexers.semantic_chroma import index_codebase
from custom_claude.llm.factory import get_embedder, get_llm
from custom_claude.agent.orchestrator import handle_query

load_dotenv()
console = Console()
logger = get_logger(__name__)

def get_or_create_index() -> chromadb.Collection:
    """ Load existing index ot create a new one by indexing current directory"""
    chroma_client = chromadb.PersistentClient(path=config["chromadb"]["persist_dir"])
    collection = chroma_client.get_or_create_collection(name=config["chromadb"]["collection_name"])

    if collection.count() > 0:
        logger.info(f"Loaded existing index with {collection.count()} chunks")
        console.print(f"[dim] Loaded existing index - {collection.count()} chunks [/dim]")
        return collection
    
    # Auto index the current working directory
    repo_path = str(Path.cwd())
    logger.info(f"Indexing repo: {repo_path}")
    console.print(f"[dim] Indexing {repo_path}... [/dim]")
    return index_codebase(repo_path)

def show_semantic_index(collection: chromadb.Collection) -> None:
    """ Display all documents stored in the ChromaDB collection. """
    results = collection.get(include=["documents", "metadatas", "embeddings"])
    console.print(f"\n[bold] Semantic Index = {collection.count()} chunks [/bold] \n")

    for i,(doc, meta, emb) in enumerate(zip(
        results["documets"],
        results["metadatas"],
        results["embeddings"]
    )):
        
        console.print(f"[bold cyan] --- Chunk {i+1} ---------- [/bod cyan]")
        console.print(f" File  : {meta['source']}")
        console.print(f" Name : {meta['name']} ({meta['type']})")
        console.print(f" Lines : {meta['start_line']} - {meta['end_line']}")
        console.print(f" Embedding: [{', '.join(f'{v:.4f}' for v in emb[:5])}...] ({len(emb)} dims)")
        console.print(f"  Code     :\n[dim]{doc[:300]}[/dim]\n")

def initialize():
    """ Bootstrap LLM,embedder, and index before the REP starts """
    llm = get_llm()
    embedder = get_embedder()
    console.print(f"[dim]LLM: {config['llm']['provider']} / {config['llm']['model']}[/dim]")
    console.print(f"[dim]Embedder: {config['embeddings']['provider']} / {config['embeddings']['model']}[/dim]")


    collection = get_or_create_index()
    console.print(f"[green]✓ Ready — {collection.count()} chunks indexed[/green]\n")
    return llm, embedder, collection





def run():
    logger.info("Starting custom claude")
    console.print("\n[bold blue] Custom Claude [/bold blue] - RAG-Powered code assistant!")
    console.print("Type [bold]'/exit'[/bold] to quit\n")
    llm, embedder, collection = initialize()
    console.print("Type [bold] '/exit' [/bold] to quit\n")

    while True:
        user_input = Prompt.ask("[bold green]>[/bold green]")
        console.print('--user input', user_input)
        if not user_input.strip():
            continue
        if user_input.lower() in ("/exit","/quit"):
            logger.info("shutting down")
            console.print("[dim]GoodBye![dim]")
            break
        elif user_input.startswith("/ask "):
            question = user_input.removeprefix("/ask ").strip()
            logger.info(f"ask command received: (question)")
            console.print(f"[dim] Searching for: (questoin)...[/dim]")
            response = handle_query(question)
            console.print(response)
        elif user_input == '/show_semantic_index':
            logger.info("Showing semantic index")
            show_semantic_index(collection)
        else:
            logger.warning(f"Unknown command received:{user_input}")
            console.print("[yellow] Unknown commad. Try:[/yellow]")
            console.print("[bold] index<path> [/bold] - index a codebase")
            console.print(" [bold] ask <question> [/bold] - ask a question")

if __name__ == "__main__":
    run()
