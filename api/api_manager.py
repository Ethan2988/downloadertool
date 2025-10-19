"""
下载器API管理器

提供统一的API接口，封装下载器的核心功能
"""
import json
from typing import Dict, List, Optional, Union
from pathlib import Path
from datetime import datetime

from model.models import DatabaseManager
from config.config_manager import ConfigManager
from service.download_manager import DownloadManager


class DownloaderAPI:
    """下载器API管理器"""

    def __init__(self, config_file: str = 'config/config.json'):
        """
        初始化API管理器

        Args:
            config_file: 配置文件路径
        """
        self.config_manager = ConfigManager(config_file)
        self.db_manager = DatabaseManager()
        self.download_manager = DownloadManager(self.db_manager, self.config_manager)

    def create_download_task(self, url: str, output_path: Optional[str] = None) -> Dict:
        """
        创建下载任务

        Args:
            url: 下载URL
            output_path: 输出文件路径，可选，默认使用配置的下载目录

        Returns:
            Dict: 包含任务ID和状态的信息

        Example:
            >>> api = DownloaderAPI()
            >>> result = api.create_download_task("https://example.com/file.zip")
            >>> print(result)
            {
                "success": True,
                "record_id": 1,
                "message": "下载任务已创建"
            }
        """
        try:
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

        Example:
            >>> api = DownloaderAPI()
            >>> result = api.get_all_records(status="completed", limit=10)
            >>> print(result)
            {
                "success": True,
                "records": [
                    {
                        "id": 1,
                        "filename": "file.zip",
                        "url": "https://example.com/file.zip",
                        "status": "completed",
                        "file_size": 1024000,
                        "downloaded_size": 1024000,
                        "local_path": "downloads/file.zip",
                        "created_at": "2024-01-01 10:00:00",
                        "updated_at": "2024-01-01 10:05:00"
                    }
                ],
                "total": 1
            }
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

        Example:
            >>> api = DownloaderAPI()
            >>> result = api.get_download_status(1)
            >>> print(result)
            {
                "success": True,
                "record_id": 1,
                "filename": "file.zip",
                "status": "downloading",
                "file_size": 1024000,
                "downloaded_size": 512000,
                "progress": 0.5,
                "progress_percent": "50.0%"
            }
        """
        try:
            progress = self.download_manager.get_download_progress(record_id)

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

        Example:
            >>> api = DownloaderAPI()
            >>> result = api.pause_download(1)
            >>> print(result)
            {
                "success": True,
                "message": "下载已暂停"
            }
        """
        try:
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

        Example:
            >>> api = DownloaderAPI()
            >>> result = api.resume_download(1)
            >>> print(result)
            {
                "success": True,
                "message": "下载已恢复"
            }
        """
        try:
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

        Example:
            >>> api = DownloaderAPI()
            >>> result = api.cancel_download(1)
            >>> print(result)
            {
                "success": True,
                "message": "下载已取消"
            }
        """
        try:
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

        Example:
            >>> api = DownloaderAPI()
            >>> result = api.get_active_downloads()
            >>> print(result)
            {
                "success": True,
                "active_downloads": [1, 2, 3],
                "total": 3
            }
        """
        try:
            active_downloads = self.download_manager.get_active_downloads()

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

        Example:
            >>> api = DownloaderAPI()
            >>> result = api.wait_for_completion(1, timeout=60)
            >>> print(result)
            {
                "success": True,
                "status": "completed",
                "filename": "file.zip",
                "local_path": "downloads/file.zip"
            }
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

    def get_config(self) -> Dict:
        """
        获取当前配置

        Returns:
            Dict: 包含配置信息

        Example:
            >>> api = DownloaderAPI()
            >>> result = api.get_config()
            >>> print(result)
            {
                "success": True,
                "config": {
                    "download_dir": "downloads",
                    "max_concurrent_downloads": 3,
                    "timeout": 30,
                    "retry_count": 3,
                    "retry_delay": 5,
                    "chunk_size": 8192,
                    "enable_progress_bar": true
                }
            }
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

        Example:
            >>> api = DownloaderAPI()
            >>> result = api.update_config(max_concurrent_downloads=5, timeout=60)
            >>> print(result)
            {
                "success": True,
                "message": "配置已更新"
            }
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