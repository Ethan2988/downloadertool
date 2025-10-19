"""
配置管理器
"""
import os
import json
from pathlib import Path


class ConfigManager:
    """配置管理器"""

    def __init__(self, config_file='config.json'):
        self.config_file = config_file
        self.default_config = {
            'download_dir': 'downloads',
            'max_concurrent_downloads': 3,
            'timeout': 30,
            'retry_count': 3,
            'retry_delay': 5,
            'chunk_size': 8192,
            'enable_progress_bar': True
        }
        self.config = self._load_config()

    def _load_config(self):
        """加载配置文件"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                    # 合并默认配置和用户配置
                    config = self.default_config.copy()
                    config.update(user_config)
                    return config
            except Exception:
                return self.default_config.copy()
        else:
            # 创建默认配置文件
            self._save_config(self.default_config)
            return self.default_config.copy()

    def _save_config(self, config):
        """保存配置文件"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"保存配置文件失败: {e}")

    def get(self, key, default=None):
        """获取配置值"""
        return self.config.get(key, default)

    def set(self, key, value):
        """设置配置值"""
        self.config[key] = value
        self._save_config(self.config)

    @property
    def download_dir(self):
        """下载目录"""
        download_dir = Path(self.config['download_dir'])
        download_dir.mkdir(parents=True, exist_ok=True)
        return download_dir

    @property
    def max_concurrent_downloads(self):
        """最大并发下载数"""
        return self.config['max_concurrent_downloads']

    @property
    def timeout(self):
        """超时时间"""
        return self.config['timeout']

    @property
    def retry_count(self):
        """重试次数"""
        return self.config['retry_count']

    @property
    def retry_delay(self):
        """重试延迟"""
        return self.config['retry_delay']

    @property
    def chunk_size(self):
        """分块大小"""
        return self.config['chunk_size']

    @property
    def enable_progress_bar(self):
        """是否启用进度条"""
        return self.config['enable_progress_bar']

    def update_config(self, **kwargs):
        """更新配置"""
        for key, value in kwargs.items():
            if key in self.config:
                self.config[key] = value
        self._save_config(self.config)