"""
MCP专用的下载管理器 - 避免自动启动线程干扰asyncio事件循环
"""
import threading
import time
import queue
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed


class MCPDownloadManager:
    """MCP专用的下载管理器 - 延迟启动线程"""

    def __init__(self, db_manager, config_manager):
        self.db_manager = db_manager
        self.config_manager = config_manager
        self.download_queue = queue.Queue()
        self.active_downloads = {}
        self.paused_downloads = set()
        self.cancelled_downloads = set()
        self.lock = threading.Lock()

        # 线程池执行器 - 但不立即初始化
        self.executor = None
        self.queue_thread = None
        self._started = False

    def start(self):
        """手动启动下载管理器"""
        if self._started:
            return

        # 初始化线程池执行器
        self.executor = ThreadPoolExecutor(max_workers=self.config_manager.max_concurrent_downloads)

        # 启动队列处理线程
        self.queue_thread = threading.Thread(target=self._process_queue, daemon=True)
        self.queue_thread.start()

        self._started = True

    def add_download(self, url, save_path=None, callback=None):
        """添加下载任务"""
        from service.download_worker import DownloadWorker

        # 确保管理器已启动
        if not self._started:
            self.start()

        # 创建下载工作器
        worker = DownloadWorker(self.db_manager, self.config_manager)

        # 验证URL
        if not worker.validate_url(url):
            raise Exception(f"无效的URL: {url}")

        try:
            # 获取文件信息
            file_info = worker.get_file_info(url)

            # 确定保存路径
            if not save_path:
                save_path = self._get_unique_filename(self.config_manager.download_dir, file_info['filename'])

            # 创建下载记录
            record = self.db_manager.create_record(
                url=url,
                filename=save_path.name,  # 使用实际保存的文件名
                local_path=str(save_path),
                file_size=file_info['file_size']
            )

            # 添加到下载队列
            download_task = {
                'record_id': record.id,
                'url': url,
                'save_path': save_path,
                'worker': worker,
                'callback': callback
            }

            self.download_queue.put(download_task)
            return record.id

        except Exception as e:
            # 即使获取文件信息失败，也创建下载记录
            default_filename = f"download_{int(time.time())}"
            if not save_path:
                save_path = self._get_unique_filename(self.config_manager.download_dir, default_filename)

            record = self.db_manager.create_record(
                url=url,
                filename=default_filename,
                local_path=str(save_path),
                file_size=0
            )

            # 立即标记为失败并保存错误信息
            self.db_manager.update_record(record.id, status='failed', error_message=str(e))
            raise e

    def _process_queue(self):
        """处理下载队列"""
        while True:
            try:
                # 从队列中获取任务
                task = self.download_queue.get(timeout=1)

                # 检查任务是否被取消
                if task['record_id'] in self.cancelled_downloads:
                    self.cancelled_downloads.remove(task['record_id'])
                    self.download_queue.task_done()
                    continue

                # 检查任务是否被暂停
                if task['record_id'] in self.paused_downloads:
                    # 将任务重新放回队列
                    self.download_queue.put(task)
                    self.download_queue.task_done()
                    time.sleep(1)  # 暂停检查间隔
                    continue

                # 执行下载任务
                with self.lock:
                    self.active_downloads[task['record_id']] = task

                # 提交到线程池
                future = self.executor.submit(self._execute_download, task)
                future.add_done_callback(lambda f: self._download_complete(task['record_id']))

                self.download_queue.task_done()

            except queue.Empty:
                continue
            except Exception as e:
                print(f"处理下载队列时发生错误: {e}")

    def _execute_download(self, task):
        """执行下载任务"""
        def progress_callback(record_id, downloaded_size, progress):
            """进度回调函数"""
            # 更新数据库记录
            self.db_manager.update_record(
                record_id,
                downloaded_size=downloaded_size
            )

            # 调用用户回调函数
            if task['callback']:
                task['callback'](record_id, downloaded_size, progress)

        try:
            # 执行下载
            result = task['worker'].download_file(
                url=task['url'],
                save_path=task['save_path'],
                record_id=task['record_id'],
                progress_callback=progress_callback
            )

            return result

        except Exception as e:
            # 更新数据库记录为失败状态，并保存错误信息
            self.db_manager.update_record(task['record_id'], status='failed', error_message=str(e))
            return {'success': False, 'error': str(e)}

    def _download_complete(self, record_id):
        """下载完成处理"""
        with self.lock:
            if record_id in self.active_downloads:
                del self.active_downloads[record_id]

    def pause_download(self, record_id):
        """暂停下载"""
        self.paused_downloads.add(record_id)
        self.db_manager.update_record(record_id, status='paused')

    def resume_download(self, record_id):
        """恢复下载"""
        if record_id in self.paused_downloads:
            self.paused_downloads.remove(record_id)
            self.db_manager.update_record(record_id, status='pending')

    def cancel_download(self, record_id):
        """取消下载"""
        self.cancelled_downloads.add(record_id)

        # 如果任务在队列中，标记为取消
        # 如果任务正在执行，无法直接取消，但会在完成时跳过数据库更新
        self.db_manager.update_record(record_id, status='cancelled')

    def get_download_progress(self, record_id):
        """获取下载进度"""
        record = self.db_manager.get_record(record_id)
        if not record:
            return None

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

        return progress

    def get_active_downloads(self):
        """获取活跃下载列表"""
        return list(self.active_downloads.keys())

    def get_queue_size(self):
        """获取队列大小"""
        return self.download_queue.qsize()

    def wait_all_complete(self):
        """等待所有下载完成"""
        self.download_queue.join()
        # 等待所有活跃下载完成
        while self.active_downloads:
            import time
            time.sleep(0.1)

    def _get_unique_filename(self, directory, filename):
        """
        获取唯一的文件名，避免文件覆盖

        Args:
            directory: 目标目录
            filename: 原始文件名

        Returns:
            Path: 唯一的文件路径
        """
        from pathlib import Path

        # 确保目录是Path对象
        directory = Path(directory)

        # 如果文件不存在，直接返回原始路径
        target_path = directory / filename
        if not target_path.exists():
            return target_path

        # 分离文件名和扩展名
        stem = target_path.stem
        suffix = target_path.suffix

        # 查找可用的序号
        counter = 1
        while True:
            # 生成新文件名：原文件名_序号.扩展名
            new_filename = f"{stem}_{counter}{suffix}"
            new_path = directory / new_filename

            # 如果新文件名也不存在，返回这个路径
            if not new_path.exists():
                return new_path

            counter += 1

    def shutdown(self):
        """关闭下载管理器"""
        if self.executor:
            self.executor.shutdown(wait=False)