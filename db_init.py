# coding=utf-8
"""
数据库初始化脚本
用于创建数据库表和初始化基础数据
"""

import asyncio
from sqlalchemy.orm import Session
from config.database import engine, SessionLocal, create_tables, get_database_url
from db_model.vision_platform import (
    Camera as CameraModel, 
    Algorithm as AlgorithmModel, 
    AlgorithmParamDefinition,
    AlgorithmParamValue,
    CameraAlgorithmConfig as CameraAlgorithmConfigModel,
    AlarmFile as AlarmFileModel,
    ParamType
)
from db_model.users import BaseEntity
from serve.managers.param_manager import AlgorithmParamManager
from sqlalchemy import create_engine, inspect, text


def migrate_database():
    """迁移数据库字段"""
    database_url = get_database_url()
    engine = create_engine(database_url)
    
    # 检查是否需要迁移
    inspector = inspect(engine)
    
    if 'cameras' in inspector.get_table_names():
        columns = [col['name'] for col in inspector.get_columns('cameras')]
        
        # 如果存在stream_url列，需要重命名为rtsp_url
        if 'stream_url' in columns and 'rtsp_url' not in columns:
            print("🔄 迁移数据库字段: stream_url -> rtsp_url")
            
            with engine.connect() as connection:
                # 为SQLite数据库重命名列
                connection.execute(text("ALTER TABLE cameras RENAME COLUMN stream_url TO rtsp_url"))
                connection.commit()
                
            print("✅ 数据库字段迁移完成")
        else:
            print("📋 数据库字段已是最新版本")


def create_algorithm_consistency_triggers(engine):
    """创建算法状态一致性触发器"""
    try:
        with engine.begin() as conn:
            # 触发器1：当算法全局状态变为False时，自动禁用所有摄像头配置
            trigger1_sql = """
            CREATE TRIGGER IF NOT EXISTS enforce_algorithm_global_disable
            AFTER UPDATE ON algorithms
            FOR EACH ROW
            WHEN NEW.algorithm_status = 0 AND OLD.algorithm_status = 1
            BEGIN
                UPDATE camera_algorithm_configs 
                SET is_enabled = 0 
                WHERE algorithm_id = NEW.id AND is_enabled = 1;
            END;
            """
            
            # 触发器2：防止在全局算法禁用时启用摄像头配置
            trigger2_sql = """
            CREATE TRIGGER IF NOT EXISTS prevent_camera_enable_when_global_disabled
            BEFORE UPDATE ON camera_algorithm_configs
            FOR EACH ROW
            WHEN NEW.is_enabled = 1 AND OLD.is_enabled = 0
            BEGIN
                SELECT CASE 
                    WHEN (SELECT algorithm_status FROM algorithms WHERE id = NEW.algorithm_id) = 0 
                    THEN RAISE(ABORT, 'Cannot enable camera algorithm when global algorithm is disabled')
                END;
            END;
            """
            
            # 分别执行两个触发器
            conn.execute(text(trigger1_sql))
            conn.execute(text(trigger2_sql))
            print("✅ 算法状态一致性触发器创建成功")
            
    except Exception as e:
        print(f"⚠️ 创建触发器失败: {e}")


def init_database():
    """初始化数据库"""
    try:
        print("🔧 开始初始化数据库...")
        
        # 创建数据库表
        BaseEntity.metadata.create_all(bind=engine)
        print("✅ 数据库表结构创建完成")
        
        # 创建一致性触发器
        create_algorithm_consistency_triggers(engine)
        
        # 先进行字段迁移
        migrate_database()
        
        # 创建所有表
        create_tables()
        print("✅ 数据库表创建成功")
        
        # 初始化基础数据
        init_default_algorithms()
        print("✅ 基础数据初始化完成")
        
    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")
        raise


def init_default_algorithms():
    """初始化默认算法"""
    db = SessionLocal()
    
    try:
        # 检查是否已有算法数据
        existing_count = db.query(AlgorithmModel).count()
        if existing_count > 0:
            print(f"📊 已存在 {existing_count} 个算法，跳过默认算法初始化")
            return
        
        # 创建参数管理器
        param_manager = AlgorithmParamManager(db)
        
        # 火焰检测算法
        fire_algorithm = AlgorithmModel(
            algorithm_id="fire_detect",
            algorithm_name="火焰检测算法",
            algorithm_description="用于监测是否有火焰产生",
            algorithm_version="1.0.0",
            algorithm_status=True,
            file_path="serve/fire_detect.py"
        )
        
        db.add(fire_algorithm)
        db.flush()  # 获取ID
        
        # 行人检测算法
        person_algorithm = AlgorithmModel(
            algorithm_id="person_detect",
            algorithm_name="行人检测算法",
            algorithm_description="用于监测是否存在行人",
            algorithm_version="1.0.0",
            algorithm_status=True,
            file_path="serve/person_detect.py"
        )
        
        db.add(person_algorithm)
        db.flush()  # 获取ID

        # 区域无人算法
        person_algorithm = AlgorithmModel(
            algorithm_id="no_person_area",
            algorithm_name="区域无人算法",
            algorithm_description="用于监测是否存在人员活动",
            algorithm_version="1.0.0",
            algorithm_status=True,
            file_path="serve/no_person_area.py"
        )

        db.add(person_algorithm)
        db.flush()  # 获取ID

        # 安全帽检测算法
        person_algorithm = AlgorithmModel(
            algorithm_id="helmet_detect",
            algorithm_name="安全帽检测算法",
            algorithm_description="用于监测人员是否佩戴安全帽",
            algorithm_version="1.0.0",
            algorithm_status=True,
            file_path="serve/helmet_detect.py"
        )

        db.add(person_algorithm)
        db.flush()  # 获取ID
        
        # 提交算法创建
        db.commit()
        
        # 初始化算法参数
        print("🔧 初始化火焰检测算法参数...")
        param_manager.init_algorithm_params("fire_detect")

        print("🔧 初始化行人检测算法参数...")
        param_manager.init_algorithm_params("person_detect")

        print("🔧 初始化区域无人算法参数...")
        param_manager.init_algorithm_params("no_person_area")

        print("🔧 初始化安全帽检测算法参数...")
        param_manager.init_algorithm_params("helmet_detect")
        
        # 提交参数创建
        db.commit()
        
        # 确保original参数值从default参数值复制
        print("📋 确保original参数值从default参数值复制...")
        param_manager.ensure_original_from_default("fire_detect")
        param_manager.ensure_original_from_default("person_detect")
        param_manager.ensure_original_from_default("no_person_area")
        param_manager.ensure_original_from_default("helmet_detect")
        
        print(" 火焰检测算法初始化完成")
        print(" 行人检测算法初始化完成")
        print(" 区域无人算法初始化完成")
        print(" 安全帽检测算法初始化完成")
        
        # 显示初始化的参数
        _show_initialized_params(param_manager)
        
    except Exception as e:
        db.rollback()
        print(f"❌ 初始化默认算法失败: {e}")
        raise
    finally:
        db.close()


def _show_initialized_params(param_manager: AlgorithmParamManager):
    """显示初始化的参数"""
    print("\n📋 初始化的算法参数:")
    
    # 火焰检测参数
    fire_params = param_manager.get_algorithm_params("fire_detect")
    print(f"火焰检测默认参数: {fire_params}")
    
    # 行人检测参数
    person_params = param_manager.get_algorithm_params("person_detect")
    print(f"行人检测默认参数: {person_params}")

    # 区域无人参数
    no_person_params = param_manager.get_algorithm_params("no_person_area")
    print(f"区域无人默认参数: {no_person_params}")

    # 安全帽检测参数
    helmet_params = param_manager.get_algorithm_params("helmet_detect")
    print(f"安全帽检测默认参数: {helmet_params}")


def add_new_param_to_algorithm(algorithm_id: str, param_config: dict):
    """为现有算法添加新参数"""
    db = SessionLocal()
    
    try:
        # 查找算法
        algorithm = db.query(AlgorithmModel).filter(AlgorithmModel.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise ValueError(f"算法 {algorithm_id} 不存在")
        
        # 检查参数是否已存在
        existing_param = db.query(AlgorithmParamDefinition).filter(
            AlgorithmParamDefinition.algorithm_id == algorithm.id,
            AlgorithmParamDefinition.param_key == param_config["param_key"]
        ).first()
        
        if existing_param:
            print(f"⚠️  参数 {param_config['param_key']} 已存在，跳过添加")
            return
        
        # 创建参数定义
        param_def = AlgorithmParamDefinition(
            algorithm_id=algorithm.id,
            **param_config
        )
        db.add(param_def)
        db.flush()
        
        # 创建默认值和初始值
        default_value = param_config["default_value"]
        
        # 系统默认值
        default_param = AlgorithmParamValue(
            param_definition_id=param_def.id,
            value_type="default",
            param_value=default_value
        )
        db.add(default_param)
        
        # 初始默认值
        original_param = AlgorithmParamValue(
            param_definition_id=param_def.id,
            value_type="original",
            param_value=default_value
        )
        db.add(original_param)
        
        db.commit()
        
        print(f"✅ 成功为算法 {algorithm_id} 添加参数 {param_config['param_key']}")
        
    except Exception as e:
        db.rollback()
        print(f"❌ 添加参数失败: {e}")
        raise
    finally:
        db.close()


def example_add_iou_threshold():
    """示例：为人体检测算法添加IOU阈值参数"""
    iou_param = {
        "param_key": "iou_threshold",
        "param_name": "IOU阈值",
        "param_type": ParamType.FLOAT,
        "param_description": "交并比阈值，用于判断检测框重叠程度",
        "min_value": 0.1,
        "max_value": 1.0,
        "default_value": "0.5",
        "display_order": 5,
        "is_required": True,
        "is_unique": True
    }
    
    add_new_param_to_algorithm("person_detect", iou_param)


def reset_database():
    """重置数据库（慎用！）"""
    print("⚠️  警告：即将重置数据库，所有数据将被删除！")
    
    from config.database import drop_tables
    
    try:
        # 删除所有表
        drop_tables()
        print("🗑️  所有表已删除")
        
        # 重新创建表
        create_tables()
        print("✅ 数据库表重新创建成功")
        
        # 初始化基础数据
        init_default_algorithms()
        print("✅ 基础数据重新初始化完成")
        
    except Exception as e:
        print(f"❌ 重置数据库失败: {e}")
        raise


def migrate_schedule_params():
    """迁移active_schedule参数从连续时间段格式到时间点数组格式"""
    db = SessionLocal()
    
    try:
        print("🔄 开始迁移active_schedule参数格式...")
        
        # 查询所有active_schedule参数值
        param_values = db.query(AlgorithmParamValue).join(
            AlgorithmParamDefinition
        ).filter(
            AlgorithmParamDefinition.param_key == "active_schedule"
        ).all()
        
        updated_count = 0
        
        for param_value in param_values:
            try:
                import json
                
                # 解析当前参数值
                if param_value.param_value:
                    old_schedule = json.loads(param_value.param_value)
                    new_schedule = {}
                    
                    # 检查是否需要转换
                    needs_conversion = False
                    for day, day_config in old_schedule.items():
                        if isinstance(day_config, dict) and 'start' in day_config and 'end' in day_config:
                            needs_conversion = True
                            break
                    
                    if needs_conversion:
                        # 转换格式
                        for day, day_config in old_schedule.items():
                            if isinstance(day_config, dict) and 'start' in day_config and 'end' in day_config:
                                # 从连续时间段转换为时间点数组
                                start = int(day_config['start'])
                                end = int(day_config['end'])
                                
                                if start == 0 and end == 0:
                                    # 没有激活时间
                                    new_schedule[day] = []
                                else:
                                    # 生成连续时间点
                                    new_schedule[day] = list(range(start, end + 1))
                            else:
                                # 保持现有格式
                                new_schedule[day] = day_config
                        
                        # 更新参数值
                        param_value.param_value = json.dumps(new_schedule)
                        updated_count += 1
                        
                        print(f"✅ 已更新参数值 ID {param_value.id}: {param_value.value_type}")
                    
            except Exception as e:
                print(f"⚠️  更新参数值 ID {param_value.id} 失败: {e}")
                continue
        
        if updated_count > 0:
            db.commit()
            print(f"🎉 迁移完成！成功更新了 {updated_count} 个active_schedule参数值")
        else:
            print("📋 没有需要迁移的参数值")
        
    except Exception as e:
        db.rollback()
        print(f"❌ 迁移失败: {e}")
        raise
    finally:
        db.close()


def migrate_old_params():
    """迁移旧的参数系统到新系统（如果需要）"""
    print("🔄 开始迁移旧参数系统...")
    
    # 迁移active_schedule参数格式
    migrate_schedule_params()
    
    print("✅ 参数系统迁移完成")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "--reset":
            reset_database()
        elif command == "--add-iou":
            example_add_iou_threshold()
        elif command == "--migrate":
            migrate_old_params()
        else:
            print("可用命令:")
            print("  --reset     重置数据库")
            print("  --add-iou   为人体检测添加IOU阈值参数")
            print("  --migrate   迁移旧参数系统")
    else:
        init_database() 