"""
数据库模型定义
"""
import os
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()

class DownloadRecord(Base):
    """下载记录模型"""
    __tablename__ = 'download_records'

    id = Column(Integer, primary_key=True, autoincrement=True)
    url = Column(Text, nullable=False)
    filename = Column(String(255), nullable=False)
    local_path = Column(Text, nullable=False)
    file_size = Column(Integer)
    downloaded_size = Column(Integer, default=0)
    status = Column(String(20), default='pending')  # pending, downloading, completed, failed, paused, cancelled
    error_message = Column(Text)  # 错误信息
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def __repr__(self):
        return f"<DownloadRecord(id={self.id}, filename='{self.filename}', status='{self.status}')>"


class DatabaseManager:
    """数据库管理器"""

    def __init__(self, db_path='db/downloads.db'):
        self.db_path = db_path
        self.engine = create_engine(f'sqlite:///{db_path}')
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.session = Session()

    def create_record(self, url, filename, local_path, file_size=None):
        """创建下载记录"""
        record = DownloadRecord(
            url=url,
            filename=filename,
            local_path=local_path,
            file_size=file_size,
            status='pending',
            start_time=datetime.now()
        )
        self.session.add(record)
        self.session.commit()
        return record

    def update_record(self, record_id, **kwargs):
        """更新下载记录"""
        record = self.session.query(DownloadRecord).filter(DownloadRecord.id == record_id).first()
        if record:
            for key, value in kwargs.items():
                setattr(record, key, value)
            self.session.commit()
            return record
        return None

    def get_record(self, record_id):
        """获取下载记录"""
        return self.session.query(DownloadRecord).filter(DownloadRecord.id == record_id).first()

    def get_records(self, status=None, limit=100):
        """获取下载记录列表"""
        query = self.session.query(DownloadRecord)
        if status:
            query = query.filter(DownloadRecord.status == status)
        return query.order_by(DownloadRecord.created_at.desc()).limit(limit).all()

    def delete_record(self, record_id):
        """删除下载记录"""
        record = self.session.query(DownloadRecord).filter(DownloadRecord.id == record_id).first()
        if record:
            self.session.delete(record)
            self.session.commit()
            return True
        return False