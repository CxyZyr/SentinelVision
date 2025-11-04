# coding=utf-8

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    func,
    ForeignKey,
    Table,
    Boolean,
)
from sqlalchemy.orm import relationship
from config.database import Base


# --- 基础实体，包含公共字段 ---
class BaseEntity(Base):
    __abstract__ = True  # 声明为抽象基类，不会创建实际的表
    id = Column(Integer, primary_key=True, autoincrement=True)
    create_time = Column(DateTime, default=func.now(), comment="创建时间")
    update_time = Column(
        DateTime, default=func.now(), onupdate=func.now(), comment="更新时间"
    )
    create_user = Column(Integer, comment="创建人ID")
    update_user = Column(Integer, comment="更新人ID")


# --- 权限-角色关联表 (中间表) ---
# 注意：SQLAlchemy 更推荐直接在 relationship 中指定 secondary 表名或 Table 对象
# 但如果您想为关联表也添加公共字段，可以定义一个模型类
class RolePermission(BaseEntity):
    __tablename__ = "role_permission"
    __table_args__ = {"comment": "角色权限关联表"}  # 添加表注释
    permission_id = Column(Integer, ForeignKey("permissions.id"), comment="权限ID")
    role_id = Column(Integer, ForeignKey("roles.id"), comment="角色ID")
    remark = Column(String(255), comment="备注")  # 备注字段


# --- 角色-用户关联表 (中间表) ---
class UserRole(BaseEntity):
    __tablename__ = "user_role"
    __table_args__ = {"comment": "用户角色关联表"}  # 添加表注释
    role_id = Column(Integer, ForeignKey("roles.id"), comment="角色ID")
    user_id = Column(Integer, ForeignKey("users.id"), comment="用户ID")
    remark = Column(String(255), comment="备注")  # 备注字段


# --- 权限对象 ---
class Permission(BaseEntity):
    __tablename__ = "permissions"
    __table_args__ = {"comment": "权限表"}  # 添加表注释
    expression = Column(String(200), nullable=False, unique=True, comment="权限表达式")
    description = Column(String(255), comment="权限描述")
    action = Column(String(100), comment="关联操作")

    # 反向关系，方便从权限查找关联的角色
    roles = relationship(
        "Role", secondary="role_permission", back_populates="permissions"
    )


# --- 角色对象 ---
class Role(BaseEntity):
    __tablename__ = "roles"
    __table_args__ = {"comment": "角色表"}  # 添加表注释
    name = Column(String(50), nullable=False, unique=True, comment="角色名称")
    description = Column(String(255), comment="角色描述")

    # 多对多关系：一个角色可以有多个权限
    permissions = relationship(
        "Permission", secondary="role_permission", back_populates="roles"
    )
    # 反向关系，方便从角色查找关联的用户
    users = relationship("User", secondary="user_role", back_populates="roles")


# --- 用户对象 ---
class User(BaseEntity):
    __tablename__ = "users"
    __table_args__ = {"comment": "用户表"}  # 添加表注释
    name = Column(String(50), nullable=False, unique=True, comment="用户名")
    email = Column(String(100), unique=True, index=True, comment="邮箱")
    phone = Column(String(20), unique=True, comment="电话号码")
    password = Column(
        String(255), nullable=False, comment="密码哈希"
    )  # 存储哈希后的密码
    nickname = Column(String(50), comment="昵称")
    status = Column(
        Boolean, default=True, comment="用户状态 (True: 启用, False: 禁用)"
    )  # 使用 Boolean 类型表示状态

    # 多对多关系：一个用户可以有多个角色
    roles = relationship("Role", secondary="user_role", back_populates="users")
    # 注释掉与其他模块的关系，避免循环导入
    # assistants = relationship(
    #     "Assistant", secondary="user_assistant", back_populates="users"
    # )
    # sessions = relationship(
    #     "Session", back_populates="user", cascade="all, delete-orphan"
    # )
    # files = relationship(
    #     "File", back_populates="user", cascade="all, delete-orphan"
    # )
