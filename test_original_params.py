#!/usr/bin/env python3
"""
测试original参数值从default参数值复制的功能
"""

from sqlalchemy.orm import Session
from config.database import SessionLocal
from serve.managers.param_manager import AlgorithmParamManager

def test_original_params():
    """测试原始参数值的复制"""
    db = SessionLocal()
    
    try:
        param_manager = AlgorithmParamManager(db)
        
        # 测试火焰检测算法
        print("🔥 测试火焰检测算法参数...")
        
        # 获取default参数
        default_params = param_manager.get_algorithm_params("fire_detect", "default")
        print(f"📋 Default参数: {default_params}")
        
        # 获取original参数
        original_params = param_manager.get_algorithm_params("fire_detect", "original")
        print(f"📋 Original参数: {original_params}")
        
        # 验证original参数是否与default参数相同
        if default_params == original_params:
            print("✅ 火焰检测算法的original参数值正确地从default参数值复制")
        else:
            print("❌ 火焰检测算法的original参数值与default参数值不匹配")
            print(f"   差异: {set(default_params.items()) - set(original_params.items())}")
        
        print()
        
        # 测试行人检测算法
        print("👤 测试行人检测算法参数...")
        
        # 获取default参数
        default_params = param_manager.get_algorithm_params("person_detect", "default")
        print(f"📋 Default参数: {default_params}")
        
        # 获取original参数
        original_params = param_manager.get_algorithm_params("person_detect", "original")
        print(f"📋 Original参数: {original_params}")
        
        # 验证original参数是否与default参数相同
        if default_params == original_params:
            print("✅ 行人检测算法的original参数值正确地从default参数值复制")
        else:
            print("❌ 行人检测算法的original参数值与default参数值不匹配")
            print(f"   差异: {set(default_params.items()) - set(original_params.items())}")
        
        print()
        
        # 测试确保同步功能
        print("🔄 测试确保同步功能...")
        param_manager.ensure_original_from_default("fire_detect")
        param_manager.ensure_original_from_default("person_detect")
        
        print("✅ 测试完成")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    test_original_params() 