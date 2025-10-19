"""
MCP专用的API管理器

使用延迟初始化的下载管理器，避免干扰asyncio事件循环
"""
import json
from typing import Dict, List, Optional, Union
from pathlib import Path
from datetime import datetime

from model.models import DatabaseManager
from config.config_manager import ConfigManager
from mcp_services.mcp_download_manager import MCPDownloadManager


class MCPDownloaderAPI:
    """MCP专用的下载器API管理器 - 延迟初始化"""

    def __init__(self, config_file: str = 'config/config.json'):
        """
        初始化MCP API管理器

        Args:
            config_file: 配置文件路径
        """
        self.config_manager = ConfigManager(config_file)
        self.db_manager = DatabaseManager()
        self.download_manager = None  # 延迟初始化

    def _ensure_download_manager(self):
        """确保下载管理器已初始化"""
        if self.download_manager is None:
            self.download_manager = MCPDownloadManager(self.db_manager, self.config_manager)

    def create_download_task(self, url: str, output_path: Optional[str] = None) -> Dict:
        """
        创建下载任务

        Args:
            url: 下载URL
            output_path: 输出文件路径，可选，默认使用配置的下载目录

        Returns:
            Dict: 包含任务ID和状态的信息
        """
        try:
            self._ensure_download_manager()

            # 确定保存路径
            if output_path:
                save_path = Path(output_path)
            else:
                save_path = None

            # 添加下载任务
            record_id = self.download_manager.add_download(url, save_path)

            return {
                "success": True,
                "record_id": record_id,
                "message": "下载任务已创建"
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"创建下载任务失败: {str(e)}"
            }

    def get_all_records(self, status: Optional[str] = None, limit: int = 100) -> Dict:
        """
        获取所有下载记录

        Args:
            status: 过滤状态 (pending, downloading, completed, failed, paused, cancelled)
            limit: 返回记录数量限制

        Returns:
            Dict: 包含下载记录列表的信息
        """
        try:
            records = self.db_manager.get_records(status=status, limit=limit)

            formatted_records = []
            for record in records:
                formatted_records.append({
                    "id": record.id,
                    "filename": record.filename,
                    "url": record.url,
                    "status": record.status,
                    "file_size": record.file_size,
                    "downloaded_size": record.downloaded_size,
                    "local_path": record.local_path,
                    "created_at": record.created_at.strftime("%Y-%m-%d %H:%M:%S") if record.created_at else None,
                    "updated_at": record.updated_at.strftime("%Y-%m-%d %H:%M:%S") if record.updated_at else None
                })

            return {
                "success": True,
                "records": formatted_records,
                "total": len(formatted_records)
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"获取下载记录失败: {str(e)}"
            }

    def get_download_status(self, record_id: int) -> Dict:
        """
        获取下载状态

        Args:
            record_id: 下载记录ID

        Returns:
            Dict: 包含下载状态和进度的信息
        """
        try:
            if self.download_manager:
                progress = self.download_manager.get_download_progress(record_id)
            else:
                # 如果下载管理器未初始化，直接从数据库获取
                record = self.db_manager.get_record(record_id)
                if not record:
                    return {
                        "success": False,
                        "error": "记录不存在",
                        "message": f"未找到下载记录 ID: {record_id}"
                    }

                progress = {
                    'record_id': record.id,
                    'filename': record.filename,
                    'status': record.status,
                    'file_size': record.file_size,
                    'downloaded_size': record.downloaded_size,
                    'progress': 0
                }

                if record.file_size and record.file_size > 0:
                    progress['progress'] = record.downloaded_size / record.file_size

            if not progress:
                return {
                    "success": False,
                    "error": "记录不存在",
                    "message": f"未找到下载记录 ID: {record_id}"
                }

            progress_percent = f"{progress['progress'] * 100:.1f}%"

            return {
                "success": True,
                "record_id": progress['record_id'],
                "filename": progress['filename'],
                "status": progress['status'],
                "file_size": progress['file_size'],
                "downloaded_size": progress['downloaded_size'],
                "progress": progress['progress'],
                "progress_percent": progress_percent
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"获取下载状态失败: {str(e)}"
            }

    def pause_download(self, record_id: int) -> Dict:
        """
        暂停下载

        Args:
            record_id: 下载记录ID

        Returns:
            Dict: 操作结果信息
        """
        try:
            self._ensure_download_manager()
            self.download_manager.pause_download(record_id)

            return {
                "success": True,
                "message": "下载已暂停"
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"暂停下载失败: {str(e)}"
            }

    def resume_download(self, record_id: int) -> Dict:
        """
        恢复下载

        Args:
            record_id: 下载记录ID

        Returns:
            Dict: 操作结果信息
        """
        try:
            self._ensure_download_manager()
            self.download_manager.resume_download(record_id)

            return {
                "success": True,
                "message": "下载已恢复"
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"恢复下载失败: {str(e)}"
            }

    def cancel_download(self, record_id: int) -> Dict:
        """
        取消下载

        Args:
            record_id: 下载记录ID

        Returns:
            Dict: 操作结果信息
        """
        try:
            self._ensure_download_manager()
            self.download_manager.cancel_download(record_id)

            return {
                "success": True,
                "message": "下载已取消"
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"取消下载失败: {str(e)}"
            }

    def get_active_downloads(self) -> Dict:
        """
        获取活跃下载列表

        Returns:
            Dict: 包含活跃下载列表的信息
        """
        try:
            if self.download_manager:
                active_downloads = self.download_manager.get_active_downloads()
            else:
                active_downloads = []

            return {
                "success": True,
                "active_downloads": active_downloads,
                "total": len(active_downloads)
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"获取活跃下载失败: {str(e)}"
            }

    def wait_for_completion(self, record_id: int, timeout: Optional[int] = None) -> Dict:
        """
        等待下载完成

        Args:
            record_id: 下载记录ID
            timeout: 超时时间（秒），可选

        Returns:
            Dict: 下载结果信息
        """
        try:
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
                status_result = self.get_download_status(record_id)

                if not status_result["success"]:
                    return status_result

                status = status_result["status"]

                # 检查是否完成
                if status in ["completed", "failed", "cancelled"]:
                    record = self.db_manager.get_record(record_id)
                    return {
                        "success": True,
                        "status": status,
                        "filename": status_result["filename"],
                        "local_path": record.local_path if record else None
                    }

                # 等待一段时间再检查
                time.sleep(1)

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"等待下载完成失败: {str(e)}"
            }

    def create_batch_download_tasks(self, urls: list, output_dir: str = None) -> Dict:
        """
        批量创建下载任务

        Args:
            urls: 下载URL列表
            output_dir: 输出目录路径，可选，默认使用配置的下载目录

        Returns:
            Dict: 包含任务ID列表和状态的信息
        """
        try:
            self._ensure_download_manager()

            record_ids = []
            errors = []

            for i, url in enumerate(urls, 1):
                try:
                    # 确定保存路径
                    save_path = None
                    if output_dir:
                        from pathlib import Path
                        output_dir_path = Path(output_dir)
                        output_dir_path.mkdir(parents=True, exist_ok=True)
                        # 使用默认文件名生成逻辑
                        save_path = self.download_manager._get_unique_filename(output_dir_path, f"download_{i}")

                    record_id = self.download_manager.add_download(url, save_path)
                    record_ids.append(record_id)

                except Exception as e:
                    errors.append({
                        "url": url,
                        "error": str(e)
                    })

            return {
                "success": True,
                "record_ids": record_ids,
                "errors": errors,
                "total_urls": len(urls),
                "successful": len(record_ids),
                "failed": len(errors),
                "message": f"批量下载任务创建完成: {len(record_ids)} 成功, {len(errors)} 失败"
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"批量创建下载任务失败: {str(e)}"
            }

    def wait_for_batch_completion(self, record_ids: list, timeout: Optional[int] = None) -> Dict:
        """
        等待批量下载完成

        Args:
            record_ids: 下载记录ID列表
            timeout: 超时时间（秒），可选

        Returns:
            Dict: 批量下载结果信息
        """
        try:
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
                    status_result = self.get_download_status(record_id)

                    if not status_result["success"]:
                        # 如果获取状态失败，认为该记录失败
                        failed_records.append({
                            "record_id": record_id,
                            "error": status_result.get("message", "获取状态失败")
                        })
                        remaining_ids.remove(record_id)
                        continue

                    status = status_result["status"]

                    # 检查是否完成
                    if status in ["completed", "failed", "cancelled"]:
                        record = self.db_manager.get_record(record_id)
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

                # 如果还有未完成的记录，等待一段时间再检查
                if remaining_ids:
                    time.sleep(1)

            return {
                "success": True,
                "completed": completed_records,
                "failed": failed_records,
                "total": len(record_ids),
                "message": f"批量下载完成: {len(completed_records)} 成功, {len(failed_records)} 失败"
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"等待批量下载完成失败: {str(e)}"
            }

    def get_config(self) -> Dict:
        """
        获取当前配置

        Returns:
            Dict: 包含配置信息
        """
        try:
            config = {
                "download_dir": str(self.config_manager.download_dir),
                "max_concurrent_downloads": self.config_manager.max_concurrent_downloads,
                "timeout": self.config_manager.timeout,
                "retry_count": self.config_manager.retry_count,
                "retry_delay": self.config_manager.retry_delay,
                "chunk_size": self.config_manager.chunk_size,
                "enable_progress_bar": self.config_manager.enable_progress_bar
            }

            return {
                "success": True,
                "config": config
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"获取配置失败: {str(e)}"
            }

    def update_config(self, **kwargs) -> Dict:
        """
        更新配置

        Args:
            **kwargs: 配置键值对

        Returns:
            Dict: 操作结果信息
        """
        try:
            self.config_manager.update_config(**kwargs)

            return {
                "success": True,
                "message": "配置已更新"
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"更新配置失败: {str(e)}"
            }