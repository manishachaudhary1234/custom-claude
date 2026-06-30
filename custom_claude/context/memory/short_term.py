from pathlib import Path




from custom_claude.config import config
from custom_claude.llm.factory import get_llm
from custom_claude.observability.logger import get_logger




logger = get_logger(__name__)




def get_checkpointer_db_path() -> str:
  db_path = config["memory"]["db_path"]
  Path(db_path).parent.mkdir(exist_ok=True)
  logger.info(f"Using SQLite checkpointer at {db_path}")
  return db_path




def get_summarization_middleware() -> SummarizationMiddleware:
  return SummarizationMiddleware(
      model=get_llm(),
      trigger=("tokens", config["memory"]["summarize_at_tokens"]),
      keep=("messages", config["memory"]["keep_last_messages"]),
  )
  
