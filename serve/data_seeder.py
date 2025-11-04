#!/usr/bin/env python3
"""
数据初始化服务
负责创建示例数据和系统初始化
"""

from sqlalchemy.orm import Session
from db_model.vision_platform import (
    Camera, Algorithm, CameraAlgorithmConfig, 
    AlarmFile, CameraStatus
)


class DataSeeder:
    """数据初始化器"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_sample_cameras(self):
        """创建示例摄像头"""
        cameras = [
            {
                "camera_id": "test_camera_001",
                "rtsp_url": "rtsp://180.213.184.159:10011/live/stream",
                "camera_name": "测试摄像头",
                "camera_description": "用于测试的RTSP摄像头",
                "status": CameraStatus.ONLINE
            }
        ]
        
        created_cameras = []
        for camera_data in cameras:
            # 检查是否已存在
            existing = self.db.query(Camera).filter(Camera.camera_id == camera_data["camera_id"]).first()
            if not existing:
                camera = Camera(**camera_data)
                self.db.add(camera)
                created_cameras.append(camera)
        
        self.db.flush()
        return created_cameras
    
    def create_sample_algorithms(self):
        """创建示例算法"""
        algorithms = [
            {
                "algorithm_id": "fire_detect",
                "algorithm_name": "火焰检测算法",
                "algorithm_description": "基于GroundingDINO的火焰检测算法",
                "algorithm_version": "1.0.0",
                "algorithm_status": True,
                "file_path": "serve/fire_detect.py"
            },
            {
                "algorithm_id": "person_detect",
                "algorithm_name": "行人检测算法", 
                "algorithm_description": "基于GroundingDINO的行人检测算法",
                "algorithm_version": "1.0.0",
                "algorithm_status": True,
                "file_path": "serve/person_detect.py"
            }
        ]
        
        created_algorithms = []
        for alg_data in algorithms:
            # 检查是否已存在
            existing = self.db.query(Algorithm).filter(Algorithm.algorithm_id == alg_data["algorithm_id"]).first()
            if not existing:
                algorithm = Algorithm(**alg_data)
                self.db.add(algorithm)
                created_algorithms.append(algorithm)
        
        self.db.flush()
        return created_algorithms
    
    def create_sample_camera_configs(self):
        """创建示例摄像头算法配置"""
        # 获取摄像头和算法
        test_camera = self.db.query(Camera).filter(Camera.camera_id == "test_camera_001").first()
        fire_algorithm = self.db.query(Algorithm).filter(Algorithm.algorithm_id == "fire_detect").first()
        person_algorithm = self.db.query(Algorithm).filter(Algorithm.algorithm_id == "person_detect").first()
        
        if not all([test_camera, fire_algorithm, person_algorithm]):
            return []
        
        configs = [
            # 测试摄像头配置火焰检测算法
            {
                "camera_id": test_camera.id,
                "algorithm_id": fire_algorithm.id,
                "is_enabled": False,
                "config_name": "测试摄像头火焰检测",
                "config_description": "测试摄像头的火焰检测配置"
            },
            # 测试摄像头配置行人检测算法
            {
                "camera_id": test_camera.id,
                "algorithm_id": person_algorithm.id,
                "is_enabled": False,
                "config_name": "测试摄像头行人检测",
                "config_description": "测试摄像头的行人检测配置"
            }
        ]
        
        created_configs = []
        for config_data in configs:
            # 检查是否已存在
            existing = self.db.query(CameraAlgorithmConfig).filter(
                CameraAlgorithmConfig.camera_id == config_data["camera_id"],
                CameraAlgorithmConfig.algorithm_id == config_data["algorithm_id"]
            ).first()
            
            if not existing:
                config = CameraAlgorithmConfig(**config_data)
                self.db.add(config)
                created_configs.append(config)
        
        self.db.flush()
        return created_configs
    
    def create_sample_data(self):
        """创建完整的示例数据"""
        print("🔧 开始创建示例数据...")
        
        # 创建摄像头
        cameras = self.create_sample_cameras()
        print(f"📷 创建了 {len(cameras)} 个摄像头")
        
        # 创建算法
        algorithms = self.create_sample_algorithms()
        print(f"🧠 创建了 {len(algorithms)} 个算法")
        
        # 创建摄像头算法配置
        configs = self.create_sample_camera_configs()
        print(f"⚙️ 创建了 {len(configs)} 个摄像头算法配置")
        
        # 提交所有数据
        self.db.commit()
        print("✅ 示例数据创建成功")
        
        return {
            "cameras": cameras,
            "algorithms": algorithms,
            "configs": configs
        }
    
    def query_examples(self):
        """查询示例"""
        print("\n📋 数据查询示例:")
        
        # 查询所有摄像头
        cameras = self.db.query(Camera).all()
        print(f"📷 总共有 {len(cameras)} 个摄像头:")
        for camera in cameras:
            print(f"   {camera.camera_id}: {camera.camera_name} ({camera.status.value})")
        
        # 查询所有算法
        algorithms = self.db.query(Algorithm).all()
        print(f"\n🧠 总共有 {len(algorithms)} 个算法:")
        for algorithm in algorithms:
            print(f"   {algorithm.algorithm_id}: {algorithm.algorithm_name} v{algorithm.algorithm_version}")
        
        # 查询摄像头算法配置
        configs = self.db.query(CameraAlgorithmConfig).all()
        print(f"\n⚙️ 总共有 {len(configs)} 个摄像头算法配置:")
        for config in configs:
            camera_name = config.camera.camera_name
            algorithm_name = config.algorithm.algorithm_name
            status = "启用" if config.is_enabled else "禁用"
            print(f"   {camera_name} -> {algorithm_name} ({status})")
    
    def clear_all_data(self):
        """清空所有数据（谨慎使用）"""
        print("⚠️ 正在清空所有数据...")
        
        # 按照外键依赖顺序删除
        self.db.query(CameraAlgorithmConfig).delete()
        self.db.query(AlarmFile).delete()
        self.db.query(Camera).delete()
        self.db.query(Algorithm).delete()
        
        self.db.commit()
        print("🗑️ 所有数据已清空")


def create_sample_data(db: Session):
    """创建示例数据的便捷函数"""
    seeder = DataSeeder(db)
    return seeder.create_sample_data()


def query_examples(db: Session):
    """查询示例的便捷函数"""
    seeder = DataSeeder(db)
    return seeder.query_examples()


# 使用示例
if __name__ == "__main__":
    from config.database import get_db
    
    # 获取数据库会话
    db = next(get_db())
    
    try:
        # 创建示例数据
        seeder = DataSeeder(db)
        seeder.create_sample_data()
        
        # 查询示例
        seeder.query_examples()
        
    except Exception as e:
        print(f"❌ 错误: {e}")
        db.rollback()
    finally:
        db.close() 