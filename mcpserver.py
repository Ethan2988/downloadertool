#!/usr/bin/env python3
"""
优化版MCP服务器 - 使用异步工具和模块化架构

特性：
- 所有工具都改为异步实现
- 工具模块化，独立到mcptools文件夹
- 使用工具注册器统一管理所有工具
- 支持SSE传输协议
"""

import sys
import os
import asyncio
from typing import Optional
from fastmcp import FastMCP
from api.mcp_api_manager import MCPDownloaderAPI
from mcptools.tool_registry import register_all_tools

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():

    # 创建FastMCP实例
    mcp = FastMCP("Downloader Server")

    # 注册所有工具
    print("正在注册工具...")
    register_all_tools(mcp)
    print("工具注册完成")

    # 延迟初始化API
    api = None

    def get_api():
        """延迟获取API实例"""
        nonlocal api
        if api is None:
            api = MCPDownloaderAPI()
        return api

    def run_server():
        """同步运行MCP服务器"""
        try:
            print("正在启动下载器MCP服务器...")

            # 检查API是否正常
            config_result = get_api().get_config()
            if not config_result["success"]:
                print(f"API初始化失败: {config_result.get('message', '未知错误')}")
                return

            print("API初始化成功")
            print(f"下载目录: {config_result['config']['download_dir']}")
            print(f"最大并发数: {config_result['config']['max_concurrent_downloads']}")

            # 运行服务器
            print("MCP服务器正在启动...")
            print("服务器地址: http://127.0.0.1:8001/sse")
            print("按 Ctrl+C 停止服务器")

            # 直接运行MCP服务器
            mcp.run(transport="sse", host="127.0.0.1", port=8001)

        except Exception as e:
            print(f"服务器启动失败: {str(e)}")
            sys.exit(1)

    return run_server


if __name__ == "__main__":
    try:
        # 运行服务器
        run_server_func = main()
        run_server_func()

    except KeyboardInterrupt:
        print("\n服务器已停止")
    except Exception as e:
        print(f"服务器运行异常: {str(e)}")
        sys.exit(1)