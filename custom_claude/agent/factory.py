from langchain.agents import create_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder


from custom_claude.llm.factory import get_llm
from custom_claude.agent.tools import search_codebase
from custom_claude.observability.logger import get_logger
from custom_claude.tools.terminal_tools import run_command, run_in_directory
from custom_claude.tools.filesystem_tools import (
   read_file,
   write_file,
   append_file,
   delete_file,
   list_directory,
   file_exists,
)
from custom_claude.mcp.custom_claude_mcp_client import get_custom_claude_mcp_tools





logger = get_logger(__name__)


SYSTEM_PROMPT = """You are a senior software engineer with deep knowledge of the codebase.
Always use the search_codebase tool before answering codebase questions.
If the user asks you to perform an action (for example git, shell, or file operations), execute the action with available tools instead of only describing steps.
Do not ask for shell access: you already have access via tools.
For local git tasks, prefer run_in_directory in the current repository and run commands directly.
Use MCP GitHub tools for GitHub API tasks (issues, PRs, repository metadata), not as a replacement for local git push.
After actions, summarize what you ran and the result.
Reference specific file names, function names and line numbers when answering code questions.
If you cannot complete a request, explain exactly what is missing."""


async def build_agent(checkpointer):
    """Create and return a LangChain agent with persistent memory."""
    llm = get_llm()
    mcp_tools = await get_custom_claude_mcp_tools()

    tools = [
        search_codebase,
        run_command,
        run_in_directory,
        read_file,
        write_file,
        append_file,
        delete_file,
        list_directory,
        file_exists,
        *mcp_tools,
    ]
   

    return create_agent(
        llm,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
    )