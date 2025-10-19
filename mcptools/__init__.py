"""
MCP工具模块

包含所有MCP服务器使用的异步工具函数
"""

__version__ = "1.0.0"
__author__ = "Downloader Team"

# 导入所有工具模块
from .download_tools import register_download_tools
from .tool_registry import ToolRegistry

__all__ = [
    "register_download_tools",
    "ToolRegistry"
]