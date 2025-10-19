"""
MCP工具注册器

统一管理所有MCP工具，提供工具注册和加载功能
"""

from typing import List, Dict, Any, Callable
from fastmcp import FastMCP
import inspect


class ToolRegistry:
    """MCP工具注册器 - 统一管理所有工具"""

    def __init__(self):
        self._tool_modules = []
        self._registered_tools = []

    def register_module(self, module_name: str) -> None:
        """
        注册工具模块

        Args:
            module_name: 模块名称
        """
        self._tool_modules.append(module_name)

    def register_tool(self, tool_func: Callable) -> None:
        """
        注册单个工具函数

        Args:
            tool_func: 工具函数
        """
        self._registered_tools.append(tool_func)

    def load_all_tools(self, mcp: FastMCP) -> None:
        """
        加载所有注册的工具到MCP服务器

        Args:
            mcp: FastMCP实例
        """
        # 加载模块工具
        for module_name in self._tool_modules:
            try:
                module = __import__(f"mcptools.{module_name}", fromlist=["*"])
                if hasattr(module, f"register_{module_name}"):
                    register_func = getattr(module, f"register_{module_name}")
                    register_func(mcp)
                    print(f"[OK] 已加载工具模块: {module_name}")
                else:
                    print(f"[WARN] 模块 {module_name} 没有注册函数")
            except ImportError as e:
                print(f"[ERROR] 无法导入工具模块 {module_name}: {e}")
            except Exception as e:
                print(f"[ERROR] 加载工具模块 {module_name} 失败: {e}")

        # 加载单个工具
        for tool_func in self._registered_tools:
            try:
                # 检查函数是否为异步
                if inspect.iscoroutinefunction(tool_func):
                    # 异步函数直接注册
                    mcp.tool()(tool_func)
                else:
                    # 同步函数包装为异步
                    async def async_wrapper(*args, **kwargs):
                        return tool_func(*args, **kwargs)

                    # 复制原函数的元数据
                    async_wrapper.__name__ = tool_func.__name__
                    async_wrapper.__doc__ = tool_func.__doc__

                    mcp.tool()(async_wrapper)

                print(f"[OK] 已加载工具: {tool_func.__name__}")
            except Exception as e:
                print(f"[ERROR] 加载工具 {tool_func.__name__} 失败: {e}")

    def get_registered_modules(self) -> List[str]:
        """
        获取已注册的模块列表

        Returns:
            List[str]: 模块名称列表
        """
        return self._tool_modules.copy()

    def get_registered_tools(self) -> List[str]:
        """
        获取已注册的工具函数名称列表

        Returns:
            List[str]: 工具函数名称列表
        """
        return [tool.__name__ for tool in self._registered_tools]

    def clear_registry(self) -> None:
        """清空注册器"""
        self._tool_modules.clear()
        self._registered_tools.clear()


# 全局工具注册器实例
_registry = ToolRegistry()


def get_tool_registry() -> ToolRegistry:
    """
    获取全局工具注册器实例

    Returns:
        ToolRegistry: 工具注册器实例
    """
    return _registry


def register_all_tools(mcp: FastMCP) -> None:
    """
    注册所有默认工具到MCP服务器

    Args:
        mcp: FastMCP实例
    """
    # 注册默认工具模块
    _registry.register_module("download_tools")

    # 加载所有工具
    _registry.load_all_tools(mcp)


def create_default_registry() -> ToolRegistry:
    """
    创建包含默认工具的注册器

    Returns:
        ToolRegistry: 配置好的工具注册器
    """
    registry = ToolRegistry()

    # 注册默认工具模块
    registry.register_module("download_tools")

    return registry