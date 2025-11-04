#!/usr/bin/env python3
"""
算法参数管理器
负责算法参数的初始化、获取、更新和验证
"""

from sqlalchemy.orm import Session
from db_model.vision_platform import (
    Algorithm, 
    AlgorithmParamDefinition, 
    AlgorithmParamValue,
    CameraAlgorithmConfig,
    ParamType
)

class AlgorithmParamManager:
    """算法参数管理器"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def init_algorithm_params(self, algorithm_id: str):
        """初始化算法参数定义"""
        algorithm = self.db.query(Algorithm).filter(Algorithm.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise ValueError(f"算法 {algorithm_id} 不存在")
        
        if algorithm_id == "fire_detect":
            self._init_fire_detect_params(algorithm.id)
        elif algorithm_id == "person_detect":
            self._init_person_detect_params(algorithm.id)
        elif algorithm_id == "no_person_area":
            self._init_no_person_area_params(algorithm.id)
        elif algorithm_id == "helmet_detect":
            self._init_helmet_detect_params(algorithm.id)
    
    def _init_fire_detect_params(self, algorithm_db_id: int):
        """初始化火焰检测算法参数"""
        params = [
            {
                "param_key": "sensitivity",
                "param_name": "检测灵敏度",
                "param_type": ParamType.FLOAT,
                "param_description": "检测灵敏度，用于控制检测置信度",
                "min_value": 0.1,
                "max_value": 1.0,
                "default_value": "0.5",
                "display_order": 1,
                "is_required": True,
                "is_unique": False,
                "is_active": True
            },
            {
                "param_key": "cooldown_time",
                "param_name": "算法冷却时间",
                "param_type": ParamType.INTEGER,
                "param_description": "算法触发后的冷却时间",
                "min_value": 0,
                "max_value": 3600,
                "default_value": "30",
                "display_order": 5,
                "is_required": True,
                "is_unique": False,
                "is_active": True
            },
            {
                "param_key": "active_schedule",
                "param_name": "算法生效时间段",
                "param_type": ParamType.JSON,
                "param_description": "算法的生效时间",
                "default_value": '{"monday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "tuesday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "wednesday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "thursday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "friday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "saturday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "sunday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23]}',
                "display_order": 6,
                "is_required": True,
                "is_unique": False,
                "is_active": True
            }
        ]
        
        self._create_param_definitions(algorithm_db_id, params)
    
    def _init_person_detect_params(self, algorithm_db_id: int):
        """初始化人体检测算法参数"""
        params = [
            {
                "param_key": "sensitivity",
                "param_name": "检测灵敏度",
                "param_type": ParamType.FLOAT,
                "param_description": "检测灵敏度，控制检测置信度",
                "min_value": 0.1,
                "max_value": 1.0,
                "default_value": "0.5",
                "display_order": 1,
                "is_required": True,
                "is_unique": False,
                "is_active": True
            },
            {
                "param_key": "cooldown_time",
                "param_name": "算法冷却时间",
                "param_type": ParamType.INTEGER,
                "param_description": "算法触发后的冷却时间",
                "min_value": 0,
                "max_value": 3600,
                "default_value": "30",
                "display_order": 5,
                "is_required": True,
                "is_unique": False,
                "is_active": True
            },
            {
                "param_key": "active_schedule",
                "param_name": "算法生效时间段",
                "param_type": ParamType.JSON,
                "param_description": "算法的生效时间",
                "default_value": '{"monday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "tuesday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "wednesday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "thursday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "friday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "saturday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "sunday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23]}',
                "display_order": 6,
                "is_required": True,
                "is_unique": False,
                "is_active": True
            }
        ]

        self._create_param_definitions(algorithm_db_id, params)

    def _init_no_person_area_params(self, algorithm_db_id: int):
        """初始化区域无人检测算法参数"""
        params = [
            {
                "param_key": "sensitivity",
                "param_name": "检测灵敏度",
                "param_type": ParamType.FLOAT,
                "param_description": "检测灵敏度，控制检测置信度",
                "min_value": 0.1,
                "max_value": 1.0,
                "default_value": "0.5",
                "display_order": 1,
                "is_required": True,
                "is_unique": False,
                "is_active": True
            },
            {
                "param_key": "cooldown_time",
                "param_name": "算法冷却时间",
                "param_type": ParamType.INTEGER,
                "param_description": "算法触发后的冷却时间",
                "min_value": 0,
                "max_value": 3600,
                "default_value": "30",
                "display_order": 5,
                "is_required": True,
                "is_unique": False,
                "is_active": True
            },
            {
                "param_key": "active_schedule",
                "param_name": "算法生效时间段",
                "param_type": ParamType.JSON,
                "param_description": "算法的生效时间",
                "default_value": '{"monday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "tuesday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "wednesday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "thursday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "friday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "saturday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "sunday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23]}',
                "display_order": 6,
                "is_required": True,
                "is_unique": False,
                "is_active": True
            }
        ]

        self._create_param_definitions(algorithm_db_id, params)

    def _init_helmet_detect_params(self, algorithm_db_id: int):
        """初始化安全帽检测算法参数"""
        params = [
            {
                "param_key": "sensitivity",
                "param_name": "检测灵敏度",
                "param_type": ParamType.FLOAT,
                "param_description": "检测灵敏度，控制检测置信度",
                "min_value": 0.1,
                "max_value": 1.0,
                "default_value": "0.5",
                "display_order": 1,
                "is_required": True,
                "is_unique": False,
                "is_active": True
            },
            {
                "param_key": "cooldown_time",
                "param_name": "算法冷却时间",
                "param_type": ParamType.INTEGER,
                "param_description": "算法触发后的冷却时间",
                "min_value": 0,
                "max_value": 3600,
                "default_value": "30",
                "display_order": 5,
                "is_required": True,
                "is_unique": False,
                "is_active": True
            },
            {
                "param_key": "active_schedule",
                "param_name": "算法生效时间段",
                "param_type": ParamType.JSON,
                "param_description": "算法的生效时间",
                "default_value": '{"monday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "tuesday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "wednesday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "thursday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "friday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "saturday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23], "sunday": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23]}',
                "display_order": 6,
                "is_required": True,
                "is_unique": False,
                "is_active": True
            }
        ]

        self._create_param_definitions(algorithm_db_id, params)
    
    def _create_param_definitions(self, algorithm_db_id: int, params: list):
        """创建参数定义"""
        for param_config in params:
            # 创建参数定义
            param_def = AlgorithmParamDefinition(
                algorithm_id=algorithm_db_id,
                **param_config
            )
            self.db.add(param_def)
            self.db.flush()  # 获取ID
            
            # 创建默认值和初始值
            self._create_param_values(param_def.id, param_config["default_value"])
    
    def _create_param_values(self, param_definition_id: int, default_value: str):
        """创建参数值记录"""
        # 系统默认值
        default_param = AlgorithmParamValue(
            param_definition_id=param_definition_id,
            value_type="default",
            param_value=default_value
        )
        self.db.add(default_param)
        
        # 初始默认值（用于恢复）- 明确从default参数值复制
        original_param = AlgorithmParamValue(
            param_definition_id=param_definition_id,
            value_type="original",
            param_value=default_value  # 明确复制default参数值
        )
        self.db.add(original_param)
        
        print(f"📋 创建参数值: param_definition_id={param_definition_id}, default='{default_value}', original='{default_value}'")
    
    def ensure_original_from_default(self, algorithm_id: str):
        """确保算法的original参数值从default参数值复制"""
        algorithm = self.db.query(Algorithm).filter(Algorithm.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise ValueError(f"算法 {algorithm_id} 不存在")
        
        # 获取所有参数定义
        param_defs = self.db.query(AlgorithmParamDefinition).filter(
            AlgorithmParamDefinition.algorithm_id == algorithm.id
        ).all()
        
        updated_count = 0
        for param_def in param_defs:
            # 获取default参数值
            default_param = self.db.query(AlgorithmParamValue).filter(
                AlgorithmParamValue.param_definition_id == param_def.id,
                AlgorithmParamValue.value_type == "default"
            ).first()
            
            if not default_param:
                continue
            
            # 获取或创建original参数值
            original_param = self.db.query(AlgorithmParamValue).filter(
                AlgorithmParamValue.param_definition_id == param_def.id,
                AlgorithmParamValue.value_type == "original"
            ).first()
            
            if original_param:
                # 如果original值与default值不同，则更新
                if original_param.param_value != default_param.param_value:
                    original_param.param_value = default_param.param_value
                    updated_count += 1
                    print(f"🔄 更新参数 {param_def.param_key} 的original值: {original_param.param_value}")
            else:
                # 创建新的original参数值
                new_original = AlgorithmParamValue(
                    param_definition_id=param_def.id,
                    value_type="original",
                    param_value=default_param.param_value
                )
                self.db.add(new_original)
                updated_count += 1
                print(f"➕ 创建参数 {param_def.param_key} 的original值: {default_param.param_value}")
        
        if updated_count > 0:
            self.db.commit()
            print(f"✅ 算法 {algorithm_id} 的 {updated_count} 个参数original值已从default值复制")
        else:
            print(f"📋 算法 {algorithm_id} 的original参数值已是最新状态")
    
    def get_algorithm_params(self, algorithm_id: str, value_type: str = "default"):
        """获取算法参数"""
        algorithm = self.db.query(Algorithm).filter(Algorithm.algorithm_id == algorithm_id).first()
        if not algorithm:
            return {}
        
        # 查询参数定义和对应的值
        param_defs = self.db.query(AlgorithmParamDefinition).filter(
            AlgorithmParamDefinition.algorithm_id == algorithm.id
        ).order_by(AlgorithmParamDefinition.display_order).all()
        
        params = {}
        for param_def in param_defs:
            # 获取指定类型的参数值
            param_value = self.db.query(AlgorithmParamValue).filter(
                AlgorithmParamValue.param_definition_id == param_def.id,
                AlgorithmParamValue.value_type == value_type
            ).first()
            
            if param_value:
                # 根据参数类型转换值
                converted_value = self._convert_param_value(param_def.param_type, param_value.param_value)
                params[param_def.param_key] = converted_value
        
        return params
    
    def update_algorithm_params(self, algorithm_id: str, params: dict, value_type: str = "default"):
        """更新算法参数"""
        algorithm = self.db.query(Algorithm).filter(Algorithm.algorithm_id == algorithm_id).first()
        if not algorithm:
            raise ValueError(f"算法 {algorithm_id} 不存在")
        
        for param_key, param_value in params.items():
            # 查找参数定义
            param_def = self.db.query(AlgorithmParamDefinition).filter(
                AlgorithmParamDefinition.algorithm_id == algorithm.id,
                AlgorithmParamDefinition.param_key == param_key
            ).first()
            
            if not param_def:
                continue
            
            # 验证参数值
            if not self._validate_param_value(param_def, param_value):
                raise ValueError(f"参数 {param_key} 的值 {param_value} 不符合要求")
            
            # 更新或创建参数值
            param_value_record = self.db.query(AlgorithmParamValue).filter(
                AlgorithmParamValue.param_definition_id == param_def.id,
                AlgorithmParamValue.value_type == value_type
            ).first()
            
            # 对JSON类型参数进行特殊处理
            if param_def.param_type == ParamType.JSON and not isinstance(param_value, str):
                import json
                param_value_str = json.dumps(param_value)
            else:
                param_value_str = str(param_value)
            
            if param_value_record:
                param_value_record.param_value = param_value_str
            else:
                new_param_value = AlgorithmParamValue(
                    param_definition_id=param_def.id,
                    value_type=value_type,
                    param_value=param_value_str
                )
                self.db.add(new_param_value)
        
        # 提交事务
        self.db.commit()
    
    def get_camera_runtime_params(self, camera_id: str, algorithm_id: str):
        """获取摄像头的运行时参数"""
        # 先获取默认参数作为基础
        default_params = self.get_algorithm_params(algorithm_id, "default")
        
        # 查找摄像头配置
        from db_model.vision_platform import Camera
        camera = self.db.query(Camera).filter(Camera.camera_id == camera_id).first()
        algorithm = self.db.query(Algorithm).filter(Algorithm.algorithm_id == algorithm_id).first()
        
        if not camera or not algorithm:
            return default_params
        
        config = self.db.query(CameraAlgorithmConfig).filter(
            CameraAlgorithmConfig.camera_id == camera.id,
            CameraAlgorithmConfig.algorithm_id == algorithm.id
        ).first()
        
        if not config:
            return default_params
        
        # 获取运行时参数值，覆盖默认值
        runtime_values = self.db.query(AlgorithmParamValue).filter(
            AlgorithmParamValue.value_type == "runtime",
            AlgorithmParamValue.camera_config_id == config.id
        ).all()
        
        runtime_params = default_params.copy()
        for param_value in runtime_values:
            param_def = param_value.param_definition
            converted_value = self._convert_param_value(param_def.param_type, param_value.param_value)
            runtime_params[param_def.param_key] = converted_value
        
        return runtime_params
    
    def update_camera_runtime_params(self, camera_id: str, algorithm_id: str, params: dict):
        """更新摄像头的运行时参数"""
        # 查找摄像头和算法
        from db_model.vision_platform import Camera
        camera = self.db.query(Camera).filter(Camera.camera_id == camera_id).first()
        algorithm = self.db.query(Algorithm).filter(Algorithm.algorithm_id == algorithm_id).first()
        
        if not camera or not algorithm:
            raise ValueError(f"摄像头 {camera_id} 或算法 {algorithm_id} 不存在")
        
        # 查找摄像头算法配置
        config = self.db.query(CameraAlgorithmConfig).filter(
            CameraAlgorithmConfig.camera_id == camera.id,
            CameraAlgorithmConfig.algorithm_id == algorithm.id
        ).first()
        
        if not config:
            raise ValueError(f"摄像头 {camera_id} 未配置算法 {algorithm_id}")
        
        # 更新每个参数
        for param_key, param_value in params.items():
            # 查找参数定义
            param_def = self.db.query(AlgorithmParamDefinition).filter(
                AlgorithmParamDefinition.algorithm_id == algorithm.id,
                AlgorithmParamDefinition.param_key == param_key
            ).first()
            
            if not param_def:
                continue
            
            # 验证参数值
            if not self._validate_param_value(param_def, param_value):
                raise ValueError(f"参数 {param_key} 的值 {param_value} 不符合要求")
            
            # 更新或创建运行时参数值
            runtime_param = self.db.query(AlgorithmParamValue).filter(
                AlgorithmParamValue.param_definition_id == param_def.id,
                AlgorithmParamValue.value_type == "runtime",
                AlgorithmParamValue.camera_config_id == config.id
            ).first()
            
            # 对JSON类型参数进行特殊处理
            if param_def.param_type == ParamType.JSON and not isinstance(param_value, str):
                import json
                param_value_str = json.dumps(param_value)
            else:
                param_value_str = str(param_value)
            
            if runtime_param:
                runtime_param.param_value = param_value_str
            else:
                new_runtime_param = AlgorithmParamValue(
                    param_definition_id=param_def.id,
                    value_type="runtime",
                    param_value=param_value_str,
                    camera_config_id=config.id
                )
                self.db.add(new_runtime_param)
        
        # 提交事务
        self.db.commit()
    
    def _convert_param_value(self, param_type: ParamType, value_str: str):
        """转换参数值到对应类型"""
        if param_type == ParamType.INTEGER:
            return int(value_str)
        elif param_type == ParamType.FLOAT:
            return float(value_str)
        elif param_type == ParamType.BOOLEAN:
            return value_str.lower() in ('true', '1', 'yes', 'on')
        elif param_type == ParamType.JSON:
            import json
            try:
                return json.loads(value_str)
            except json.JSONDecodeError:
                return value_str  # 如果解析失败，返回原字符串
        else:
            return value_str
    
    def _validate_param_value(self, param_def: AlgorithmParamDefinition, value):
        """验证参数值"""
        if param_def.param_type in [ParamType.INTEGER, ParamType.FLOAT]:
            try:
                num_value = float(value)
                if param_def.min_value is not None and num_value < param_def.min_value:
                    return False
                if param_def.max_value is not None and num_value > param_def.max_value:
                    return False
            except (ValueError, TypeError):
                return False
        elif param_def.param_type == ParamType.SELECT:
            if param_def.select_options and value not in param_def.select_options:
                return False
        elif param_def.param_type == ParamType.JSON and param_def.param_key == "active_schedule":
            # 特殊验证：时间段参数
            return self._validate_schedule_param(value)
        
        return True
    
    def _validate_schedule_param(self, schedule_value):
        """验证时间段参数格式"""
        try:
            if isinstance(schedule_value, str):
                import json
                schedule = json.loads(schedule_value)
            else:
                schedule = schedule_value
            
            # 检查是否包含所有必需的星期
            required_days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
            
            if not isinstance(schedule, dict):
                return False
            
            for day in required_days:
                if day not in schedule:
                    continue  # 允许部分天数不设置，默认不生效
                
                day_config = schedule[day]
                if not isinstance(day_config, list):
                    return False
                
                # 检查每个小时点是否在0-23之间
                for hour in day_config:
                    if not (0 <= hour <= 23):
                        return False
            
            return True
            
        except (ValueError, TypeError, KeyError, json.JSONDecodeError):
            return False 