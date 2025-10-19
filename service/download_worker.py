"""
下载工作器 - 执行具体的下载操作
"""
import os
import requests
import time
from pathlib import Path
from tqdm import tqdm
from datetime import datetime


class DownloadWorker:
    """下载工作器"""

    def __init__(self, db_manager, config_manager):
        self.db_manager = db_manager
        self.config_manager = config_manager
        self.session = requests.Session()
        # 设置请求头，模拟浏览器
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })

    def get_file_info(self, url):
        """获取文件信息"""
        try:
            response = self.session.head(url, timeout=self.config_manager.timeout, allow_redirects=True)
            response.raise_for_status()

            # 获取文件名
            filename = self._extract_filename(url, response)

            # 获取文件大小
            file_size = int(response.headers.get('content-length', 0))

            return {
                'filename': filename,
                'file_size': file_size,
                'content_type': response.headers.get('content-type', '')
            }
        except requests.RequestException as e:
            raise Exception(f"获取文件信息失败: {str(e)}")

    def _extract_filename(self, url, response):
        """从URL或响应头中提取文件名"""
        # 从Content-Disposition头中获取文件名
        content_disposition = response.headers.get('content-disposition', '')
        if 'filename=' in content_disposition:
            filename = content_disposition.split('filename=')[1].strip('"\'')
            if filename and self._is_valid_filename(filename):
                return filename

        # 从URL路径中获取文件名
        filename = self._extract_filename_from_url(url)
        if filename and self._is_valid_filename(filename):
            return filename

        # 从Content-Type推断文件名
        content_type = response.headers.get('content-type', '')
        filename = self._infer_filename_from_content_type(content_type)
        if filename:
            return filename

        # 默认文件名
        return f"download_{int(time.time())}"

    def _extract_filename_from_url(self, url):
        """从URL中提取文件名"""
        from urllib.parse import urlparse, unquote

        try:
            # 解析URL
            parsed = urlparse(url)

            # 获取路径部分
            path = parsed.path
            if not path:
                return None

            # URL解码
            decoded_path = unquote(path)

            # 获取文件名部分
            filename = Path(decoded_path).name

            # 清理文件名，移除查询参数等
            if '?' in filename:
                filename = filename.split('?')[0]
            if '#' in filename:
                filename = filename.split('#')[0]

            # 检查是否有扩展名
            if '.' in filename and len(filename) > 1:
                return filename

            return None

        except Exception:
            return None

    def _is_valid_filename(self, filename):
        """检查文件名是否有效"""
        if not filename or len(filename) > 255:
            return False

        # 检查是否包含非法字符
        invalid_chars = ['<', '>', ':', '"', '|', '?', '*']
        for char in invalid_chars:
            if char in filename:
                return False

        # 检查是否为保留文件名
        reserved_names = ['CON', 'PRN', 'AUX', 'NUL', 'COM1', 'COM2', 'COM3', 'COM4',
                         'COM5', 'COM6', 'COM7', 'COM8', 'COM9', 'LPT1', 'LPT2', 'LPT3',
                         'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9']
        if filename.upper() in reserved_names:
            return False

        return True

    def _infer_filename_from_content_type(self, content_type):
        """根据Content-Type推断文件名"""
        if not content_type:
            return None

        # 常见文件类型映射
        content_type_mapping = {
            'image/jpeg': 'image.jpg',
            'image/png': 'image.png',
            'image/gif': 'image.gif',
            'image/webp': 'image.webp',
            'application/pdf': 'document.pdf',
            'application/zip': 'archive.zip',
            'application/x-zip-compressed': 'archive.zip',
            'application/x-rar-compressed': 'archive.rar',
            'application/x-tar': 'archive.tar',
            'application/gzip': 'archive.gz',
            'text/plain': 'text.txt',
            'text/html': 'page.html',
            'application/json': 'data.json',
            'application/xml': 'data.xml',
            'video/mp4': 'video.mp4',
            'video/mpeg': 'video.mpeg',
            'audio/mpeg': 'audio.mp3',
            'audio/wav': 'audio.wav',
        }

        # 查找匹配的Content-Type
        for content_type_pattern, default_filename in content_type_mapping.items():
            if content_type_pattern in content_type:
                return default_filename

        return None

    def download_file(self, url, save_path, record_id=None, progress_callback=None):
        """下载文件"""
        try:
            # 获取文件信息
            file_info = self.get_file_info(url)

            # 确保保存目录存在
            save_dir = Path(save_path).parent
            save_dir.mkdir(parents=True, exist_ok=True)

            # 检查磁盘空间
            self._check_disk_space(save_dir, file_info['file_size'])

            # 开始下载
            if record_id:
                self.db_manager.update_record(record_id, status='downloading')

            # 支持断点续传
            downloaded_size = 0
            temp_path = save_path.with_suffix(save_path.suffix + '.part')

            if temp_path.exists():
                downloaded_size = temp_path.stat().st_size
                headers = {'Range': f'bytes={downloaded_size}-'}
            else:
                headers = {}

            response = self.session.get(url, stream=True, headers=headers, timeout=self.config_manager.timeout)
            response.raise_for_status()

            # 创建进度条
            total_size = file_info['file_size'] or int(response.headers.get('content-length', 0))
            if downloaded_size > 0:
                total_size = max(total_size, downloaded_size)

            progress_bar = tqdm(
                total=total_size,
                initial=downloaded_size,
                unit='B',
                unit_scale=True,
                desc=file_info['filename'],
                ncols=80
            )

            # 下载文件
            with open(temp_path, 'ab' if downloaded_size > 0 else 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded_size += len(chunk)
                        progress_bar.update(len(chunk))

                        # 更新进度
                        if record_id and progress_callback:
                            progress = downloaded_size / total_size if total_size > 0 else 0
                            progress_callback(record_id, downloaded_size, progress)

            progress_bar.close()

            # 重命名临时文件
            temp_path.rename(save_path)

            # 更新数据库记录
            if record_id:
                self.db_manager.update_record(
                    record_id,
                    status='completed',
                    downloaded_size=downloaded_size,
                    end_time=datetime.now()
                )

            return {
                'success': True,
                'filename': file_info['filename'],
                'file_size': downloaded_size,
                'local_path': str(save_path)
            }

        except Exception as e:
            # 更新数据库记录为失败状态，并保存错误信息
            if record_id:
                self.db_manager.update_record(record_id, status='failed', error_message=str(e))

            return {
                'success': False,
                'error': str(e)
            }

    def _check_disk_space(self, directory, required_size):
        """检查磁盘空间"""
        if required_size <= 0:
            return

        try:
            # Windows系统使用shutil.disk_usage
            import shutil
            disk_usage = shutil.disk_usage(directory)
            free_space = disk_usage.free
        except (AttributeError, ImportError):
            # Linux系统使用os.statvfs
            try:
                statvfs = os.statvfs(directory)
                free_space = statvfs.f_frsize * statvfs.f_bavail
            except AttributeError:
                # 如果两种方法都不可用，跳过磁盘空间检查
                return

        if free_space < required_size:
            raise Exception(f"磁盘空间不足，需要 {required_size} 字节，可用 {free_space} 字节")

    def validate_url(self, url):
        """验证URL有效性"""
        try:
            response = self.session.head(url, timeout=10, allow_redirects=True)
            # 允许任何有效的HTTP响应通过验证，这样可以在下载阶段捕获具体的错误
            return True
        except:
            return False