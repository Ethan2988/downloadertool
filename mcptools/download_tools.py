"""
下载相关的异步MCP工具

包含文件下载、状态查询、列表显示等异步工具函数
"""

import asyncio
from typing import Optional
from fastmcp import FastMCP
from api.mcp_api_manager import MCPDownloaderAPI


class DownloadTools:
    """下载工具类 - 管理所有下载相关的异步工具"""

    def __init__(self):
        self.api = None

    def _ensure_api(self):
        """确保API实例已初始化"""
        if self.api is None:
            self.api = MCPDownloaderAPI()

    async def download_file(
        self,
        url: str,
        output_path: Optional[str] = None,
        timeout: int = 300
    ) -> str:
        """
        异步下载文件到本地系统

        Args:
            url: 要下载的文件URL
            output_path: 输出文件路径，可选
            timeout: 超时时间（秒）

        Returns:
            str: 下载结果信息
        """
        try:
            self._ensure_api()

            # 创建下载任务
            result = self.api.create_download_task(url, output_path)

            if not result["success"]:
                return f"创建下载任务失败: {result.get('message', '未知错误')}"

            record_id = result["record_id"]

            # 异步等待下载完成
            wait_result = await self._async_wait_for_completion(record_id, timeout)

            if wait_result["success"]:
                status = wait_result["status"]
                if status == "completed":
                    return f"下载完成: {wait_result['filename']}\n文件路径: {wait_result['local_path']}"
                else:
                    return f"下载失败，状态: {status}"
            else:
                return f"等待下载完成失败: {wait_result.get('message', '未知错误')}"

        except Exception as e:
            return f"下载过程中发生错误: {str(e)}"

    async def _async_wait_for_completion(self, record_id: int, timeout: int) -> dict:
        """异步等待下载完成"""
        import time

        start_time = time.time()

        while True:
            # 检查超时
            if timeout and (time.time() - start_time) > timeout:
                return {
                    "success": False,
                    "error": "超时",
                    "message": "等待下载完成超时"
                }

            # 获取下载状态
            status_result = self.api.get_download_status(record_id)

            if not status_result["success"]:
                return status_result

            status = status_result["status"]

            # 检查是否完成
            if status in ["completed", "failed", "cancelled"]:
                record = self.api.db_manager.get_record(record_id)
                return {
                    "success": True,
                    "status": status,
                    "filename": status_result["filename"],
                    "local_path": record.local_path if record else None
                }

            # 异步等待一段时间再检查
            await asyncio.sleep(1)

    async def get_download_status(self, record_id: int) -> str:
        """
        异步获取下载任务的状态和进度信息

        Args:
            record_id: 下载记录ID

        Returns:
            str: 状态信息
        """
        try:
            self._ensure_api()
            result = self.api.get_download_status(record_id)

            if not result["success"]:
                return f"获取下载状态失败: {result.get('message', '未知错误')}"

            status_info = (
                f"下载状态:\n"
                f"- 记录ID: {result['record_id']}\n"
                f"- 文件名: {result['filename']}\n"
                f"- 状态: {result['status']}\n"
                f"- 文件大小: {result['file_size']} 字节\n"
                f"- 已下载: {result['downloaded_size']} 字节\n"
                f"- 进度: {result['progress_percent']} ({result['progress']:.2f})"
            )

            return status_info

        except Exception as e:
            return f"获取下载状态时发生错误: {str(e)}"

    async def list_downloads(
        self,
        status: Optional[str] = None,
        limit: int = 100
    ) -> str:
        """
        异步列出所有下载记录，支持按状态过滤

        Args:
            status: 过滤状态 (pending, downloading, completed, failed, paused, cancelled)
            limit: 返回记录数量限制

        Returns:
            str: 下载记录列表
        """
        try:
            self._ensure_api()
            result = self.api.get_all_records(status=status, limit=limit)

            if not result["success"]:
                return f"获取下载记录失败: {result.get('message', '未知错误')}"

            records = result["records"]

            if not records:
                return "没有找到下载记录"

            records_text = f"下载记录 (共 {result['total']} 条):\n"
            for record in records:
                records_text += (
                    f"\nID: {record['id']} | {record['status']} | {record['filename']}\n"
                    f"   URL: {record['url']}\n"
                    f"   大小: {record['file_size']} 字节 | 已下载: {record['downloaded_size']} 字节\n"
                    f"   创建时间: {record['created_at']}\n"
                    f"   更新时间: {record['updated_at']}\n"
                )

            return records_text

        except Exception as e:
            return f"列出下载记录时发生错误: {str(e)}"

    async def pause_download(self, record_id: int) -> str:
        """
        异步暂停下载

        Args:
            record_id: 下载记录ID

        Returns:
            str: 操作结果
        """
        try:
            self._ensure_api()
            result = self.api.pause_download(record_id)

            if result["success"]:
                return "下载已暂停"
            else:
                return f"暂停下载失败: {result.get('message', '未知错误')}"

        except Exception as e:
            return f"暂停下载时发生错误: {str(e)}"

    async def resume_download(self, record_id: int) -> str:
        """
        异步恢复下载

        Args:
            record_id: 下载记录ID

        Returns:
            str: 操作结果
        """
        try:
            self._ensure_api()
            result = self.api.resume_download(record_id)

            if result["success"]:
                return "下载已恢复"
            else:
                return f"恢复下载失败: {result.get('message', '未知错误')}"

        except Exception as e:
            return f"恢复下载时发生错误: {str(e)}"

    async def cancel_download(self, record_id: int) -> str:
        """
        异步取消下载

        Args:
            record_id: 下载记录ID

        Returns:
            str: 操作结果
        """
        try:
            self._ensure_api()
            result = self.api.cancel_download(record_id)

            if result["success"]:
                return "下载已取消"
            else:
                return f"取消下载失败: {result.get('message', '未知错误')}"

        except Exception as e:
            return f"取消下载时发生错误: {str(e)}"

    async def get_active_downloads(self) -> str:
        """
        异步获取活跃下载列表

        Returns:
            str: 活跃下载列表
        """
        try:
            self._ensure_api()
            result = self.api.get_active_downloads()

            if not result["success"]:
                return f"获取活跃下载失败: {result.get('message', '未知错误')}"

            active_downloads = result["active_downloads"]

            if not active_downloads:
                return "当前没有活跃的下载任务"

            active_text = f"活跃下载任务 (共 {result['total']} 个):\n"
            for download in active_downloads:
                active_text += (
                    f"\nID: {download['record_id']} | {download['filename']}\n"
                    f"   进度: {download['progress']:.1%} | 速度: {download.get('speed', 'N/A')}\n"
                )

            return active_text

        except Exception as e:
            return f"获取活跃下载时发生错误: {str(e)}"

    async def get_config(self) -> str:
        """
        异步获取当前配置

        Returns:
            str: 配置信息
        """
        try:
            self._ensure_api()
            result = self.api.get_config()

            if not result["success"]:
                return f"获取配置失败: {result.get('message', '未知错误')}"

            config = result["config"]
            config_text = "当前配置:\n"
            for key, value in config.items():
                config_text += f"- {key}: {value}\n"

            return config_text

        except Exception as e:
            return f"获取配置时发生错误: {str(e)}"

    async def batch_download_files(
        self,
        urls: list,
        output_dir: str = None,
        timeout: int = 600
    ) -> str:
        """
        异步批量下载多个文件

        Args:
            urls: 要下载的文件URL列表
            output_dir: 输出目录路径，可选，默认使用配置的下载目录
            timeout: 超时时间（秒）

        Returns:
            str: 批量下载结果信息
        """
        try:
            self._ensure_api()

            # 创建批量下载任务
            batch_result = self.api.create_batch_download_tasks(urls, output_dir)

            if not batch_result["success"]:
                return f"批量创建下载任务失败: {batch_result.get('message', '未知错误')}"

            record_ids = batch_result["record_ids"]
            errors = batch_result["errors"]

            if not record_ids:
                return f"批量下载失败: 没有成功创建任何下载任务\n错误详情:\n" + "\n".join([f"- {error['url']}: {error['error']}" for error in errors])

            # 显示任务创建结果
            result_text = f"批量下载任务创建完成:\n"
            result_text += f"- 总URL数: {batch_result['total_urls']}\n"
            result_text += f"- 成功创建: {batch_result['successful']}\n"
            result_text += f"- 失败: {batch_result['failed']}\n"

            if errors:
                result_text += f"\n失败详情:\n"
                for error in errors:
                    result_text += f"- {error['url']}: {error['error']}\n"

            result_text += f"\n正在等待下载完成...\n"

            # 异步等待批量下载完成
            wait_result = await self._async_wait_for_batch_completion(record_ids, timeout)

            if wait_result["success"]:
                completed = wait_result["completed"]
                failed = wait_result["failed"]

                result_text += f"\n批量下载完成:\n"
                result_text += f"- 总任务数: {wait_result['total']}\n"
                result_text += f"- 成功: {len(completed)}\n"
                result_text += f"- 失败: {len(failed)}\n"

                if completed:
                    result_text += f"\n成功下载的文件:\n"
                    for item in completed:
                        result_text += f"- {item['filename']} (ID: {item['record_id']})\n"

                if failed:
                    result_text += f"\n失败的文件:\n"
                    for item in failed:
                        result_text += f"- {item['filename']} (ID: {item['record_id']}) - 状态: {item['status']}\n"

                return result_text
            else:
                return f"等待批量下载完成失败: {wait_result.get('message', '未知错误')}"

        except Exception as e:
            return f"批量下载过程中发生错误: {str(e)}"

    async def _async_wait_for_batch_completion(self, record_ids: list, timeout: int) -> dict:
        """异步等待批量下载完成"""
        import time

        start_time = time.time()
        completed_records = []
        failed_records = []

        remaining_ids = record_ids.copy()

        while remaining_ids:
            # 检查超时
            if timeout and (time.time() - start_time) > timeout:
                return {
                    "success": False,
                    "error": "超时",
                    "message": "等待批量下载完成超时",
                    "completed": completed_records,
                    "failed": failed_records,
                    "remaining": remaining_ids
                }

            # 检查每个记录的状态
            for record_id in remaining_ids.copy():
                status_result = self.api.get_download_status(record_id)

                if not status_result["success"]:
                    # 如果获取状态失败，认为该记录失败
                    failed_records.append({
                        "record_id": record_id,
                        "filename": f"记录ID: {record_id}",
                        "status": "failed",
                        "error": status_result.get("message", "获取状态失败")
                    })
                    remaining_ids.remove(record_id)
                    continue

                status = status_result["status"]

                # 检查是否完成
                if status in ["completed", "failed", "cancelled"]:
                    record = self.api.db_manager.get_record(record_id)
                    result_info = {
                        "record_id": record_id,
                        "status": status,
                        "filename": status_result["filename"],
                        "local_path": record.local_path if record else None
                    }

                    if status == "completed":
                        completed_records.append(result_info)
                    else:
                        failed_records.append(result_info)

                    remaining_ids.remove(record_id)

            # 如果还有未完成的记录，异步等待一段时间再检查
            if remaining_ids:
                await asyncio.sleep(1)

        return {
            "success": True,
            "completed": completed_records,
            "failed": failed_records,
            "total": len(record_ids),
            "message": f"批量下载完成: {len(completed_records)} 成功, {len(failed_records)} 失败"
        }


def register_download_tools(mcp: FastMCP) -> None:
    """
    注册下载相关的异步工具到MCP服务器

    Args:
        mcp: FastMCP实例
    """
    tools = DownloadTools()

    @mcp.tool()
    async def download_file(
        url: str,
        output_path: Optional[str] = None,
        timeout: int = 300
    ) -> str:
        """下载文件到本地系统"""
        return await tools.download_file(url, output_path, timeout)

    @mcp.tool()
    async def get_download_status(record_id: int) -> str:
        """获取下载任务的状态和进度信息"""
        return await tools.get_download_status(record_id)

    @mcp.tool()
    async def list_downloads(
        status: Optional[str] = None,
        limit: int = 100
    ) -> str:
        """列出所有下载记录，支持按状态过滤"""
        return await tools.list_downloads(status, limit)

    @mcp.tool()
    async def pause_download(record_id: int) -> str:
        """暂停下载"""
        return await tools.pause_download(record_id)

    @mcp.tool()
    async def resume_download(record_id: int) -> str:
        """恢复下载"""
        return await tools.resume_download(record_id)

    @mcp.tool()
    async def cancel_download(record_id: int) -> str:
        """取消下载"""
        return await tools.cancel_download(record_id)

    @mcp.tool()
    async def get_active_downloads() -> str:
        """获取活跃下载列表"""
        return await tools.get_active_downloads()

    @mcp.tool()
    async def get_config() -> str:
        """获取当前配置"""
        return await tools.get_config()

    @mcp.tool()
    async def batch_download_files(
        urls: list,
        output_dir: str = None,
        timeout: int = 600
    ) -> str:
        """
        tool's name :批量下载文件"
        description:批量下载文件工具，当碰到批量文件需要下载时，请使用此工具下载文件"
        input params: urls ,类型 list
        
        """
        return await tools.batch_download_files(urls, output_dir, timeout)