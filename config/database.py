# coding=utf-8

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator
import os

# 导入存储配置
from .storage import get_database_path

# 数据库配置 - 使用配置化路径
def get_database_url():
    """获取数据库URL"""
    # 优先使用环境变量，然后使用存储配置
    if "DATABASE_URL" in os.environ:
        return os.environ["DATABASE_URL"]
    
    # 使用存储配置中的数据库路径
    db_path = get_database_path()
    return f"sqlite:///{db_path}"

DATABASE_URL = get_database_url()

# 创建数据库引擎
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
    echo=False  # 设置为True可以看到SQL语句
)

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建Base类
Base = declarative_base()

def get_db() -> Generator[Session, None, None]:
    """获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_db_session() -> Session:
    """获取数据库会话 - 直接使用"""
    return SessionLocal()

def create_tables():
    """创建所有表"""
    Base.metadata.create_all(bind=engine)

def drop_tables():
    """删除所有表"""
    Base.metadata.drop_all(bind=engine)

def get_current_database_info():
    """获取当前数据库配置信息"""
    return {
        "database_url": DATABASE_URL,
        "database_path": get_database_path(),
        "engine_info": str(engine.url)
    } 