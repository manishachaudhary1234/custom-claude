from langchain_mcp_adapters.client import MultiServerMCPClient
from custom_claude.mcp.custom_claude_mcp_config import load_custom_claude_mcp_configs
from custom_claude.observability.logger import get_logger


logger = get_logger(__name__)


_custom_claude_mcp_tools = None




async def get_custom_claude_mcp_tools() -> list:
   """Connect to all configured MCP servers and return their tools (cached)."""
   global _custom_claude_mcp_tools
   if _custom_claude_mcp_tools is not None:
       return _custom_claude_mcp_tools


   configs = load_custom_claude_mcp_configs()
   if not configs:
       logger.warning("No MCP servers configured in custom_claude_mcp_servers.json")
       return []


   logger.info(f"Connecting to MCP servers: {list(configs.keys())}")
   client = MultiServerMCPClient(configs)
   _custom_claude_mcp_tools = await client.get_tools()
   logger.info(f"Loaded {len(_custom_claude_mcp_tools)} tools from MCP servers")
   return _custom_claude_mcp_tools
