# coding=utf-8

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    func,
    ForeignKey,
    Boolean,
    Text,
    Float,
    JSON,
    UniqueConstraint,
    Enum,
)
import enum
from sqlalchemy.orm import relationship
from .users import BaseEntity


class CameraStatus(enum.Enum):
    """摄像头状态枚举"""
    ONLINE = "online"      # 在线
    OFFLINE = "offline"    # 离线
    ERROR = "error"        # 异常


class ParamType(enum.Enum):
    """参数类型枚举"""
    INTEGER = "integer"     # 整数
    FLOAT = "float"        # 浮点数
    STRING = "string"      # 字符串
    BOOLEAN = "boolean"    # 布尔值
    SELECT = "select"      # 选择框
    JSON = "json"          # JSON对象（用于复杂结构，如时间段）


class Camera(BaseEntity):
    """摄像头表"""
    __tablename__ = "cameras"
    __table_args__ = {"comment": "摄像头表"}

    camera_id = Column(String(100), nullable=False, unique=True, comment="摄像头ID")
    rtsp_url = Column(String(500), nullable=False, comment="RTSP视频流地址")
    camera_name = Column(String(100), nullable=False, comment="摄像头名称")
    camera_description = Column(String(500), comment="摄像头描述")
    status = Column(Enum(CameraStatus), default=CameraStatus.OFFLINE, comment="摄像头状态 (在线/离线/异常)")

    # 一对多关系：一个摄像头可以配置多个算法
    camera_algorithm_configs = relationship(
        "CameraAlgorithmConfig",
        back_populates="camera",
        cascade="all, delete-orphan"
    )
    
    # 一对多关系：一个摄像头可以产生多个报警文件
    alarm_files = relationship(
        "AlarmFile",
        back_populates="camera",
        cascade="all, delete-orphan"
    )


class Algorithm(BaseEntity):
    """算法表"""
    __tablename__ = "algorithms"
    __table_args__ = {"comment": "算法表"}

    algorithm_id = Column(String(100), nullable=False, unique=True, comment="算法ID")
    algorithm_name = Column(String(100), nullable=False, comment="算法名称")
    algorithm_description = Column(String(500), comment="算法描述")
    algorithm_version = Column(String(50), nullable=False, comment="算法版本")
    algorithm_status = Column(Boolean, default=True, comment="算法状态 (True: 启用, False: 禁用)")
    file_path = Column(String(500), comment="算法文件路径")

    # 一对多关系：一个算法有多个参数项定义
    param_definitions = relationship(
        "AlgorithmParamDefinition",
        back_populates="algorithm",
        cascade="all, delete-orphan"
    )
    
    # 一对多关系：一个算法可以被多个摄像头配置
    camera_algorithm_configs = relationship(
        "CameraAlgorithmConfig",
        back_populates="algorithm",
        cascade="all, delete-orphan"
    )
    
    # 一对多关系：一个算法可以产生多个报警文件
    alarm_files = relationship(
        "AlarmFile",
        back_populates="algorithm",
        cascade="all, delete-orphan"
    )


class AlgorithmParamDefinition(BaseEntity):
    """算法参数项定义表 - 定义算法有哪些参数项"""
    __tablename__ = "algorithm_param_definitions"
    __table_args__ = (
        UniqueConstraint('algorithm_id', 'param_key', name='uk_algorithm_param_key'),
        {"comment": "算法参数项定义表"}
    )

    algorithm_id = Column(Integer, ForeignKey("algorithms.id"), nullable=False, comment="算法ID")
    param_key = Column(String(100), nullable=False, comment="参数键名")
    param_name = Column(String(200), nullable=False, comment="参数显示名称")
    param_type = Column(Enum(ParamType), nullable=False, comment="参数类型")
    param_description = Column(String(500), comment="参数描述")
    
    # 参数约束
    min_value = Column(Float, comment="最小值 (数值类型)")
    max_value = Column(Float, comment="最大值 (数值类型)")
    default_value = Column(String(200), comment="默认值 (字符串形式存储)")
    select_options = Column(JSON, comment="选择项 (SELECT类型的可选值)")
    
    # 显示控制
    display_order = Column(Integer, default=0, comment="显示顺序")
    is_required = Column(Boolean, default=True, comment="是否必填")
    is_unique = Column(Boolean, default=False, comment="是否为独有参数")
    is_active = Column(Boolean, default=True, comment="是否激活显示")
    
    # 多对参数定义对应一个算法
    algorithm = relationship("Algorithm", back_populates="param_definitions")
    
    # 一对多关系：一个参数定义对应多个参数值
    param_values = relationship(
        "AlgorithmParamValue",
        back_populates="param_definition",
        cascade="all, delete-orphan"
    )


class AlgorithmParamValue(BaseEntity):
    """算法参数值表 - 存储不同场景下的参数值"""
    __tablename__ = "algorithm_param_values"
    __table_args__ = (
        UniqueConstraint('param_definition_id', 'value_type', 'camera_config_id', name='uk_param_value'),
        {"comment": "算法参数值表"}
    )

    param_definition_id = Column(Integer, ForeignKey("algorithm_param_definitions.id"), nullable=False, comment="参数定义ID")
    value_type = Column(String(50), nullable=False, comment="值类型: 'default'(系统默认), 'original'(初始默认), 'runtime'(运行时)")
    param_value = Column(String(500), comment="参数值 (字符串形式存储)")
    
    # 可选的摄像头配置关联 (仅当value_type='runtime'时使用)
    camera_config_id = Column(Integer, ForeignKey("camera_algorithm_configs.id"), comment="摄像头算法配置ID (运行时参数)")
    
    # 多对一关系
    param_definition = relationship("AlgorithmParamDefinition", back_populates="param_values")
    camera_config = relationship("CameraAlgorithmConfig", back_populates="param_values")


class CameraAlgorithmConfig(BaseEntity):
    """摄像头算法配置表"""
    __tablename__ = "camera_algorithm_configs"
    __table_args__ = (
        UniqueConstraint('camera_id', 'algorithm_id', name='uk_camera_algorithm'),
        {"comment": "摄像头算法配置表"}
    )

    camera_id = Column(Integer, ForeignKey("cameras.id"), nullable=False, comment="摄像头ID")
    algorithm_id = Column(Integer, ForeignKey("algorithms.id"), nullable=False, comment="算法ID")
    is_enabled = Column(Boolean, default=False, comment="是否启用该算法")
    config_name = Column(String(200), comment="配置名称")
    config_description = Column(String(500), comment="配置描述")
    
    # 多对一关系
    camera = relationship("Camera", back_populates="camera_algorithm_configs")
    algorithm = relationship("Algorithm", back_populates="camera_algorithm_configs")
    
    # 一对多关系：一个配置对应多个运行时参数值
    param_values = relationship(
        "AlgorithmParamValue",
        back_populates="camera_config",
        cascade="all, delete-orphan"
    )


class AlarmFile(BaseEntity):
    """报警文件表"""
    __tablename__ = "alarm_files"
    __table_args__ = {"comment": "报警文件表"}

    alarm_id = Column(String(100), nullable=False, comment="报警ID (原图和结果图共用)")
    is_result_image = Column(Boolean, default=False, comment="是否为结果图 (True: 结果图, False: 原图)")
    file_url = Column(String(500), nullable=False, comment="文件访问URL")
    file_path = Column(String(500), nullable=False, comment="文件存储路径")
    file_size = Column(Integer, comment="文件大小 (字节)")
    file_type = Column(String(50), comment="文件类型")
    
    camera_id = Column(Integer, ForeignKey("cameras.id"), nullable=False, comment="归属摄像头ID")
    algorithm_id = Column(Integer, ForeignKey("algorithms.id"), nullable=False, comment="归属算法ID")
    
    # 多对一关系
    camera = relationship("Camera", back_populates="alarm_files")
    algorithm = relationship("Algorithm", back_populates="alarm_files")



