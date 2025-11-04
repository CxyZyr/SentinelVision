# coding=utf-8

import os
from pathlib import Path
from typing import Optional

class StorageConfig:
    """存储路径配置管理"""
    
    def __init__(self):
        # 项目根目录
        self.project_root = Path(__file__).parent.parent.absolute()
        
        # 从环境变量获取存储配置，提供默认值
        self._images_dir = os.getenv("IMAGES_STORAGE_PATH", "images")
        self._database_dir = os.getenv("DATABASE_STORAGE_PATH", ".")
        self._cache_dir = os.getenv("CACHE_STORAGE_PATH", "images/cache")
        self._logs_dir = os.getenv("LOGS_STORAGE_PATH", "logs")
        
        # 存储URL前缀配置
        self._images_url_prefix = os.getenv("IMAGES_URL_PREFIX", "/images")
        
        # 初始化存储目录
        self._init_storage_directories()
    
    def _init_storage_directories(self):
        """初始化所有存储目录"""
        directories = [
            self.images_dir,
            self.cache_dir,
            self.logs_dir,
            Path(self.database_dir)
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
        
        print(f"📁 存储目录初始化完成:")
        print(f"   - 图像存储: {self.images_dir}")
        print(f"   - 缓存存储: {self.cache_dir}")
        print(f"   - 日志存储: {self.logs_dir}")
        print(f"   - 数据库存储: {self.database_dir}")
    
    @property
    def images_dir(self) -> Path:
        """图像存储目录的绝对路径"""
        if os.path.isabs(self._images_dir):
            return Path(self._images_dir)
        return self.project_root / self._images_dir
    
    @property
    def database_dir(self) -> str:
        """数据库存储目录"""
        if os.path.isabs(self._database_dir):
            return self._database_dir
        return str(self.project_root / self._database_dir)
    
    @property
    def cache_dir(self) -> Path:
        """缓存存储目录的绝对路径"""
        if os.path.isabs(self._cache_dir):
            return Path(self._cache_dir)
        return self.project_root / self._cache_dir
    
    @property
    def logs_dir(self) -> Path:
        """日志存储目录的绝对路径"""
        if os.path.isabs(self._logs_dir):
            return Path(self._logs_dir)
        return self.project_root / self._logs_dir
    
    @property
    def database_path(self) -> str:
        """数据库文件的完整路径"""
        db_filename = os.getenv("DATABASE_FILENAME", "vision_platform.db")
        return os.path.join(self.database_dir, db_filename)
    
    @property
    def images_url_prefix(self) -> str:
        """图像URL前缀"""
        return self._images_url_prefix
    
    def get_image_url(self, filename: str) -> str:
        """生成图像访问URL"""
        return f"{self.images_url_prefix.rstrip('/')}/{filename}"
    
    def get_image_path(self, filename: str) -> Path:
        """生成图像存储路径"""
        return self.images_dir / filename
    
    def get_cache_path(self, filename: str) -> Path:
        """生成缓存文件路径"""
        return self.cache_dir / filename
    
    def get_environment_info(self) -> dict:
        """获取当前存储环境信息"""
        return {
            "project_root": str(self.project_root),
            "images_dir": str(self.images_dir),
            "database_dir": self.database_dir,
            "cache_dir": str(self.cache_dir),
            "logs_dir": str(self.logs_dir),
            "database_path": self.database_path,
            "images_url_prefix": self.images_url_prefix,
            "environment_variables": {
                "IMAGES_STORAGE_PATH": self._images_dir,
                "DATABASE_STORAGE_PATH": self._database_dir,
                "CACHE_STORAGE_PATH": self._cache_dir,
                "LOGS_STORAGE_PATH": self._logs_dir,
                "IMAGES_URL_PREFIX": self._images_url_prefix
            }
        }
    
    def set_docker_environment(self):
        """设置Docker环境的存储路径"""
        # 在Docker环境中使用容器内的标准路径
        self._images_dir = "/app/images"
        self._database_dir = "/app/data"
        self._cache_dir = "/app/images/cache"
        self._logs_dir = "/app/logs"
        print("🐳 已切换到Docker环境存储配置")
        self._init_storage_directories()
    
    def set_cloud_environment(self, 
                             images_path: Optional[str] = None,
                             database_path: Optional[str] = None,
                             cache_path: Optional[str] = None):
        """设置云环境的存储路径"""
        if images_path:
            self._images_dir = images_path
        if database_path:
            self._database_dir = database_path
        if cache_path:
            self._cache_dir = cache_path
        print("☁️ 已切换到云环境存储配置")
        self._init_storage_directories()

# 全局存储配置实例
storage_config = StorageConfig()

# 便捷函数
def get_images_dir() -> Path:
    """获取图像存储目录"""
    return storage_config.images_dir

def get_database_path() -> str:
    """获取数据库路径"""
    return storage_config.database_path

def get_cache_dir() -> Path:
    """获取缓存目录"""
    return storage_config.cache_dir

def get_image_url(filename: str) -> str:
    """生成图像URL"""
    return storage_config.get_image_url(filename)

def get_image_path(filename: str) -> Path:
    """生成图像路径"""
    return storage_config.get_image_path(filename) 