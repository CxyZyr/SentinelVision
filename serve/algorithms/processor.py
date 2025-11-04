#!/usr/bin/env python3
"""
算法处理模块
负责算法推理、冷却控制、报警处理等功能
"""

import asyncio
import datetime
import os
import cv2
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

@dataclass
class AlgorithmResult:
    """算法处理结果"""
    algorithm_id: str
    has_detection: bool
    result_frame: Optional[np.ndarray] = None
    confidence: float = 0.0
    detection_count: int = 0
    error_message: Optional[str] = None

class AlgorithmProcessor:
    """算法处理器"""
    
    def __init__(self):
        # 算法处理状态跟踪（防止重复处理）
        self.algorithm_processing_status: Dict[str, bool] = {}
        
        # 算法处理间隔控制
        self.algorithm_processing_interval = 3.0  # 3秒处理一次算法
        self.last_algorithm_process_time: Dict[str, datetime.datetime] = {}
        
        # 导入算法检测服务和报警处理器
        try:
            from serve.fire_detect import FireDetectServer
            from serve.person_detect import PersonDetectServer
            from serve.no_person_area import NOPersonDetectServer
            from serve.helmet_detect import HelmetDetectServer
            from serve.alarm_handler import alarm_handler
            
            self.fire_detector = FireDetectServer()
            self.person_detector = PersonDetectServer()
            self.no_person_detector = NOPersonDetectServer()
            self.helmet_detector = HelmetDetectServer()
            self.alarm_handler = alarm_handler  # 使用共享的报警处理器
            print("🔥 算法处理器初始化成功")
        except ImportError as e:
            print(f"⚠️  算法检测服务导入失败: {e}")
            self.fire_detector = None
            self.person_detector = None
            self.no_person_detector = None
            self.helmet_detector = None
            self.alarm_handler = None
    
    def is_in_cooldown(self, camera_id: str, algorithm_id: str, cooldown_seconds: int) -> bool:
        """检查算法是否处于冷却期 - 使用报警处理器的状态"""
        if self.alarm_handler:
            return self.alarm_handler.is_in_cooldown(camera_id, algorithm_id, cooldown_seconds)
        return False
    
    def should_process_algorithms(self, camera_id: str) -> bool:
        """检查是否应该处理算法"""
        current_time = datetime.datetime.now()
        
        if camera_id not in self.last_algorithm_process_time:
            return True
        
        time_since_last_process = (current_time - self.last_algorithm_process_time[camera_id]).total_seconds()
        return time_since_last_process >= self.algorithm_processing_interval
    
    def update_algorithm_process_time(self, camera_id: str):
        """更新算法处理时间"""
        self.last_algorithm_process_time[camera_id] = datetime.datetime.now()
    
    def get_effective_params(self, camera_id: str, algorithm_id: str, 
                           camera_algorithm_params: Dict, algorithms: Dict) -> Dict:
        """获取有效参数：运行参数优先，默认参数兜底"""
        # 运行参数优先
        if (camera_id in camera_algorithm_params and 
            algorithm_id in camera_algorithm_params[camera_id]):
            return camera_algorithm_params[camera_id][algorithm_id]
        
        # 使用默认参数
        if algorithm_id in algorithms:
            return algorithms[algorithm_id].default_params
        
        # 返回空字典作为兜底
        return {}
    
    def is_algorithm_in_schedule(self, camera_id: str, algorithm_id: str, 
                               camera_algorithm_params: Dict, algorithms: Dict) -> bool:
        """检查算法是否在当前时间段内运行"""
        try:
            # 获取当前时间
            now = datetime.datetime.now()
            current_weekday = now.strftime('%A').lower()
            current_hour = now.hour  # 获取当前小时 (0-23)
            
            # 获取有效参数（运行参数优先）
            params = self.get_effective_params(camera_id, algorithm_id, camera_algorithm_params, algorithms)
            
            # 使用新的参数名称 active_schedule
            if not params or 'active_schedule' not in params:
                return True
            
            active_schedule = params['active_schedule']
            if current_weekday not in active_schedule:
                return False
            
            # 新格式：时间点数组，检查当前小时是否在数组中
            day_schedule = active_schedule[current_weekday]
            
            # 支持两种格式：数组格式（新）和对象格式（旧，向后兼容）
            if isinstance(day_schedule, list):
                # 新格式：[0, 8, 18] 表示0点、8点、18点运行
                return current_hour in day_schedule
            elif isinstance(day_schedule, dict):
                # 旧格式：{"start": 0, "end": 23} 表示0-23点连续运行
                start_hour = int(day_schedule.get('start', 0))
                end_hour = int(day_schedule.get('end', 23))
                return start_hour <= current_hour <= end_hour
            else:
                # 格式错误，默认运行
                return True
            
        except Exception as e:
            print(f"⚠️  时间段检查错误: {e}")
            return True
    
    async def run_fire_detection_sync(self, encoded_frame: str, sensitivity: float) -> Tuple[Optional[np.ndarray], bool]:
        """同步执行火焰检测（在线程池中运行）"""
        try:
            if self.fire_detector is None:
                return None, False
            
            # 更新检测参数
            self.fire_detector.update_params({"sensitivity": max(0.1, sensitivity)})
            
            # 运行检测
            result = self.fire_detector.groundingdino_request_from_base64(encoded_frame, "fire")
            
            if "error" in result:
                print(f"🔥 火焰检测错误: {result['error']}")
                return None, False
            
            boxes = result.get("boxes", [])
            has_fire = len(boxes) > 0
            
            if has_fire:
                print(f"🔥 检测到火焰! 目标数量: {len(boxes)}")
                
                # 生成结果图像
                import tempfile
                with tempfile.NamedTemporaryFile(suffix='_result.jpg', delete=False) as result_file:
                    result_path = result_file.name
                    
                # 直接从base64数据生成可视化结果
                self.fire_detector.visualize_detection_from_base64(encoded_frame, result_path, result)
                
                # 读取结果图像
                result_frame = cv2.imread(result_path)
                
                # 清理临时文件
                if os.path.exists(result_path):
                    os.unlink(result_path)
                    
                return result_frame, True
            else:
                return None, False
                
        except Exception as e:
            print(f"❌ 火焰检测异常: {e}")
            return None, False
    
    async def run_person_detection_sync(self, encoded_frame: str, sensitivity: float) -> Tuple[Optional[np.ndarray], bool]:
        """同步执行行人检测（在线程池中运行）"""
        try:
            if self.person_detector is None:
                return None, False
            
            # 更新检测参数
            self.person_detector.update_params({"sensitivity": max(0.1, sensitivity)})
            
            # 运行检测
            result = self.person_detector.groundingdino_request_from_base64(encoded_frame, "person")
            
            if "error" in result:
                print(f"👤 行人检测错误: {result['error']}")
                return None, False
            
            boxes = result.get("boxes", [])
            has_person = len(boxes) > 0
            
            if has_person:
                print(f"👤 检测到行人! 目标数量: {len(boxes)}")
                
                # 生成结果图像
                import tempfile
                with tempfile.NamedTemporaryFile(suffix='_result.jpg', delete=False) as result_file:
                    result_path = result_file.name
                    
                # 直接从base64数据生成可视化结果
                self.person_detector.visualize_detection_from_base64(encoded_frame, result_path, result)
                
                # 读取结果图像
                result_frame = cv2.imread(result_path)
                
                # 清理临时文件
                if os.path.exists(result_path):
                    os.unlink(result_path)
                    
                return result_frame, True
            else:
                return None, False
                
        except Exception as e:
            print(f"❌ 行人检测异常: {e}")
            return None, False

    async def run_no_person_area_detection_sync(self, encoded_frame: str, sensitivity: float) -> Tuple[Optional[np.ndarray], bool]:
        """同步执行区域无人算法（在线程池中运行）"""
        try:
            if self.no_person_detector is None:
                return None, False

            # 更新检测参数
            self.no_person_detector.update_params({"sensitivity": max(0.1, sensitivity)})

            # 运行检测
            result = self.no_person_detector.groundingdino_request_from_base64(encoded_frame, "fire")

            if "error" in result:
                print(f"区域无人算法错误: {result['error']}")
                return None, False

            boxes = result.get("boxes", [])
            has_person = len(boxes) > 0

            if has_person:
                print(f"检测到人员！ 目标数量: {len(boxes)}")

                # 生成结果图像
                import tempfile
                with tempfile.NamedTemporaryFile(suffix='_result.jpg', delete=False) as result_file:
                    result_path = result_file.name

                # 直接从base64数据生成可视化结果
                self.no_person_detector.visualize_detection_from_base64(encoded_frame, result_path, result)

                # 读取结果图像
                result_frame = cv2.imread(result_path)

                # 清理临时文件
                if os.path.exists(result_path):
                    os.unlink(result_path)

                return result_frame, True
            else:
                return None, False

        except Exception as e:
            print(f"❌ 区域无人算法异常: {e}")
            return None, False

    async def run_helmet_detection_sync(self, encoded_frame: str, sensitivity: float) -> Tuple[
        Optional[np.ndarray], bool]:
        """同步执行安全帽检测（在线程池中运行）"""
        try:
            if self.helmet_detector is None:
                return None, False

            # 更新检测参数
            self.helmet_detector.update_params({"sensitivity": max(0.1, sensitivity)})

            # 运行检测
            result = self.helmet_detector.groundingdino_request_from_base64(encoded_frame, "fire")

            if "error" in result:
                print(f"安全帽检测错误: {result['error']}")
                return None, False

            boxes = result.get("boxes", [])
            has_helmet = len(boxes) > 0

            if has_helmet:
                print(f"检测到安全帽! 目标数量: {len(boxes)}")

                # 生成结果图像
                import tempfile
                with tempfile.NamedTemporaryFile(suffix='_result.jpg', delete=False) as result_file:
                    result_path = result_file.name

                # 直接从base64数据生成可视化结果
                self.helmet_detector.visualize_detection_from_base64(encoded_frame, result_path, result)

                # 读取结果图像
                result_frame = cv2.imread(result_path)

                # 清理临时文件
                if os.path.exists(result_path):
                    os.unlink(result_path)

                return result_frame, True
            else:
                return None, False

        except Exception as e:
            print(f"❌ 安全帽检测异常: {e}")
            return None, False
    async def run_algorithm_inference(self, encoded_frame: str, algorithm_id: str, 
                                    camera_id: str, algorithms: Dict, 
                                    camera_algorithm_params: Dict = None) -> AlgorithmResult:
        """运行算法推理，完全异步执行"""
        try:
            algorithm = algorithms.get(algorithm_id)
            if not algorithm:
                return AlgorithmResult(
                    algorithm_id=algorithm_id,
                    has_detection=False,
                    error_message="算法不存在"
                )
            
            algorithm_name = algorithm.algorithm_name.lower()
            
            # 获取有效参数（运行参数优先）
            if camera_algorithm_params is None:
                camera_algorithm_params = {}
            params = self.get_effective_params(camera_id, algorithm_id, camera_algorithm_params, algorithms)
            sensitivity = params.get('sensitivity', 0.5)
            
            print(f"🔍 运行算法推理: {algorithm.algorithm_name} (摄像头: {camera_id[:8]})")
            
            try:
                # 在线程池中执行算法推理，避免阻塞事件循环
                loop = asyncio.get_event_loop()
                
                if "火焰" in algorithm_name or "fire" in algorithm_name:
                    result_frame, has_detection = await loop.run_in_executor(
                        None, 
                        self._run_fire_detection_sync_wrapper,
                        encoded_frame, 
                        sensitivity
                    )
                elif "行人" in algorithm_name or "person" in algorithm_name:
                    result_frame, has_detection = await loop.run_in_executor(
                        None, 
                        self._run_person_detection_sync_wrapper,
                        encoded_frame, 
                        sensitivity
                    )
                elif "区域无人" in algorithm_name or "no_person" in algorithm_name:
                    result_frame, has_detection = await loop.run_in_executor(
                        None,
                        self._run_no_person_area_detection_sync_wrapper,
                        encoded_frame,
                        sensitivity
                    )
                elif "安全帽" in algorithm_name or "helmet" in algorithm_name:
                    result_frame, has_detection = await loop.run_in_executor(
                        None,
                        self._run_helmet_detection_sync_wrapper,
                        encoded_frame,
                        sensitivity
                    )
                else:
                    return AlgorithmResult(
                        algorithm_id=algorithm_id,
                        has_detection=False,
                        error_message=f"未知算法类型: {algorithm_name}"
                    )
                
                return AlgorithmResult(
                    algorithm_id=algorithm_id,
                    has_detection=has_detection,
                    result_frame=result_frame,
                    confidence=sensitivity
                )
                
            except Exception as e:
                print(f"❌ 算法 {algorithm_id} 推理异常: {e}")
                return AlgorithmResult(
                    algorithm_id=algorithm_id,
                    has_detection=False,
                    error_message=str(e)
                )
                
        except Exception as e:
            print(f"❌ 算法推理异常: {e}")
            return AlgorithmResult(
                algorithm_id=algorithm_id,
                has_detection=False,
                error_message=str(e)
            )
    
    def _run_fire_detection_sync_wrapper(self, encoded_frame: str, sensitivity: float) -> Tuple[Optional[np.ndarray], bool]:
        """火焰检测同步包装器"""
        import asyncio
        return asyncio.run(self.run_fire_detection_sync(encoded_frame, sensitivity))
    
    def _run_person_detection_sync_wrapper(self, encoded_frame: str, sensitivity: float) -> Tuple[Optional[np.ndarray], bool]:
        """行人检测同步包装器"""
        import asyncio
        return asyncio.run(self.run_person_detection_sync(encoded_frame, sensitivity))
    def _run_no_person_area_detection_sync_wrapper(self, encoded_frame: str, sensitivity: float) -> Tuple[Optional[np.ndarray], bool]:
        """区域无人检测同步包装器"""
        import asyncio
        return asyncio.run(self.run_no_person_area_detection_sync(encoded_frame, sensitivity))

    def _run_helmet_detection_sync_wrapper(self, encoded_frame: str, sensitivity: float) -> Tuple[Optional[np.ndarray], bool]:
        """安全帽检测同步包装器"""
        import asyncio
        return asyncio.run(self.run_helmet_detection_sync(encoded_frame, sensitivity))
    
    async def process_algorithms_for_camera(self, camera_id: str, encoded_frame: str, 
                                          original_frame: np.ndarray, camera_algorithms: Dict,
                                          algorithms: Dict, camera_algorithm_params: Dict) -> List[AlgorithmResult]:
        """处理摄像头的所有算法"""
        # 检查是否已经在处理中（跳过中间帧的核心逻辑）
        if self.algorithm_processing_status.get(camera_id, False):
            print(f"⏭️  摄像头 {camera_id[:8]} 算法处理中，跳过当前帧")
            return []
        
        # 标记开始处理
        self.algorithm_processing_status[camera_id] = True
        
        try:
            # 获取当前启用的算法，并检查冷却期
            enabled_algorithms = []
            for algorithm_id, enabled in camera_algorithms.items():
                if not enabled or algorithm_id not in algorithms:
                    continue
                
                # 检查时间段
                if not self.is_algorithm_in_schedule(camera_id, algorithm_id, 
                                                   camera_algorithm_params, algorithms):
                    continue
                
                # 🔧 新增：检查冷却期（在算法执行前检查）
                params = self.get_effective_params(camera_id, algorithm_id, camera_algorithm_params, algorithms)
                cooldown_time = params.get('cooldown_time', 30)
                
                if self.is_in_cooldown(camera_id, algorithm_id, cooldown_time):
                    print(f"⏳ 算法 {algorithm_id} 处于冷却期，跳过处理")
                    continue
                
                enabled_algorithms.append(algorithm_id)
            
            if not enabled_algorithms:
                return []
            
            print(f"🎯 开始算法处理: 摄像头 {camera_id[:8]}, 算法数量: {len(enabled_algorithms)}")
            
            # 并发处理所有算法
            tasks = []
            for algorithm_id in enabled_algorithms:
                task = asyncio.create_task(
                    self.run_algorithm_inference(encoded_frame, algorithm_id, camera_id, 
                                               algorithms, camera_algorithm_params)
                )
                tasks.append(task)
            
            # 等待所有推理完成
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 过滤有效结果
            valid_results = []
            for result in results:
                if isinstance(result, AlgorithmResult) and result.has_detection:
                    valid_results.append(result)
            
            print(f"✅ 算法处理完成: 摄像头 {camera_id[:8]}, 检测结果: {len(valid_results)}")
            
            return valid_results
            
        finally:
            # 标记处理完成（释放处理锁）
            self.algorithm_processing_status[camera_id] = False 