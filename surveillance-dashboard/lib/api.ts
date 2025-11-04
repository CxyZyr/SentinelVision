// API基础配置 - 动态获取当前主机地址
const getAPIBaseURL = () => {
  if (typeof window !== 'undefined') {
    // 客户端：使用当前页面的主机地址，端口改为8000
    return `http://${window.location.hostname}:8000/api`
  }
  // 服务端渲染：回退到localhost
  return 'http://localhost:8000/api'
}

const API_BASE_URL = getAPIBaseURL()

// 通用API响应类型
interface ApiResponse<T> {
  success: boolean
  message: string
  data: T
}

// 摄像头数据类型
export interface Camera {
  id: string
  name: string
  description: string
  rtsp_url: string
  status: 'online' | 'offline' | 'error'
  created_at: string
  updated_at: string
  algorithms_count: number
}

// 添加摄像头请求类型
export interface AddCameraRequest {
  name: string
  description?: string
  rtsp_url: string
}

// 更新摄像头请求类型
export interface UpdateCameraRequest {
  name?: string
  description?: string
  rtsp_url?: string
}

// 算法数据类型
export interface Algorithm {
  id: string
  name: string
  description: string
  version: string
  file_path: string
  status: boolean
  created_at: string
  updated_at: string
  usage_count: number
  param_count: number
}

// 算法详情数据类型
export interface AlgorithmDetail {
  id: string
  name: string
  description: string
  version: string
  file_path: string
  status: boolean
  created_at: string
  updated_at: string
  default_params: Record<string, any>
  param_schema: AlgorithmParamSchema[]
  using_cameras: any[]
  usage_count: number
}

// 算法参数结构类型
export interface AlgorithmParamSchema {
  param_key: string
  param_name: string
  param_type: string
  param_description: string
  min_value?: number
  max_value?: number
  default_value: string
  select_options?: string[]
  display_order: number
  is_required: boolean
  is_unique: boolean
}

// 算法参数类型
export interface AlgorithmParam {
  param_name: string
  param_display_name: string
  param_type: string
  param_description: string
  param_value: any
  min_value?: number
  max_value?: number
  default_value: string
  select_options?: string[]
  display_order: number
  is_required: boolean
}

// 算法配置类型
export interface AlgorithmConfig {
  algorithm_id: string
  algorithm_name: string
  is_enabled: boolean
  config_name?: string
  config_description?: string
}

// 报警数据类型
export interface Alarm {
  id: number
  alarm_id: string
  is_result_image: boolean
  image_type: string
  file_url: string
  file_path: string
  file_size: number
  file_type: string
  created_at: string
  alarm_time: string
  camera_id: string
  camera_name: string
  algorithm_id: string
  algorithm_name: string
  file_exists: boolean
}

// 报警查询请求类型
export interface AlarmQueryRequest {
  camera_id?: string
  algorithm_id?: string
  start_time?: string
  end_time?: string
  page?: number
  page_size?: number
}

// 摄像头API类
export class CameraAPI {
  // 获取摄像头列表
  static async getCameraList(): Promise<ApiResponse<Camera[]>> {
    const response = await fetch(`${API_BASE_URL}/cameras/list-cameras`)
    return response.json()
  }

  // 添加摄像头
  static async addCamera(data: AddCameraRequest): Promise<ApiResponse<any>> {
    const response = await fetch(`${API_BASE_URL}/cameras/add-camera`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(data)
    })
    return response.json()
  }

  // 更新摄像头
  static async updateCamera(cameraId: string, data: UpdateCameraRequest): Promise<ApiResponse<any>> {
    const response = await fetch(`${API_BASE_URL}/cameras/${cameraId}`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(data)
    })
    return response.json()
  }

  // 删除摄像头
  static async deleteCamera(cameraId: string): Promise<ApiResponse<any>> {
    const response = await fetch(`${API_BASE_URL}/cameras/${cameraId}`, {
      method: 'DELETE',
    })
    return response.json()
  }

  // 测试摄像头连接
  static async testConnection(cameraId: string): Promise<ApiResponse<any>> {
    const response = await fetch(`${API_BASE_URL}/cameras/test-connection`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ camera_id: cameraId })
    })
    return response.json()
  }

  // 批量测试摄像头连接
  static async batchTestConnections(): Promise<ApiResponse<any>> {
    const response = await fetch(`${API_BASE_URL}/cameras/batch-test`, {
      method: 'POST',
    })
    return response.json()
  }

  // 获取摄像头详情
  static async getCameraDetail(cameraId: string): Promise<ApiResponse<any>> {
    const response = await fetch(`${API_BASE_URL}/cameras/${cameraId}`)
    return response.json()
  }

  // 获取摄像头算法配置
  static async getCameraAlgorithms(cameraId: string): Promise<ApiResponse<AlgorithmConfig[]>> {
    const response = await fetch(`${API_BASE_URL}/cameras/${cameraId}/algorithms`)
    return response.json()
  }

  // 获取算法参数
  static async getAlgorithmParams(cameraId: string, algorithmId: string): Promise<ApiResponse<{
    camera_id: string
    camera_name: string
    algorithm_id: string
    algorithm_name: string
    runtime_params: any
    default_params: any
    is_using_default: boolean
    enabled: boolean
  }>> {
    const response = await fetch(`${API_BASE_URL}/cameras/${cameraId}/algorithms/${algorithmId}/params`)
    return response.json()
  }

  // 更新算法参数
  static async updateAlgorithmParams(cameraId: string, algorithmId: string, params: Record<string, any>): Promise<ApiResponse<any>> {
    const response = await fetch(`${API_BASE_URL}/cameras/${cameraId}/algorithms/${algorithmId}/params`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        camera_id: cameraId,
        algorithm_id: algorithmId,
        params: params
      })
    })
    return response.json()
  }

  // 切换算法开关
  static async toggleAlgorithm(cameraId: string, algorithmId: string, enabled: boolean): Promise<ApiResponse<any>> {
    const response = await fetch(`${API_BASE_URL}/cameras/${cameraId}/algorithms/toggle`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        camera_id: cameraId,
        algorithm_id: algorithmId,
        enabled: enabled
      })
    })
    return response.json()
  }

  // 重置算法参数为默认值
  static async resetAlgorithmParams(cameraId: string, algorithmId: string): Promise<ApiResponse<any>> {
    const response = await fetch(`${API_BASE_URL}/cameras/${cameraId}/algorithms/${algorithmId}/reset-to-original`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      }
    })
    return response.json()
  }
}

// 报警API类
export class AlarmAPI {
  // 查询报警记录
  static async queryAlarms(params: AlarmQueryRequest = {}): Promise<ApiResponse<Alarm[]>> {
    const searchParams = new URLSearchParams()
    
    if (params.camera_id) searchParams.append('camera_id', params.camera_id)
    if (params.algorithm_id) searchParams.append('algorithm_id', params.algorithm_id)
    if (params.start_time) searchParams.append('start_time', params.start_time)
    if (params.end_time) searchParams.append('end_time', params.end_time)
    if (params.page) searchParams.append('page', params.page.toString())
    if (params.page_size) searchParams.append('page_size', params.page_size.toString())

    const response = await fetch(`${API_BASE_URL}/alarms/query-alarms?${searchParams.toString()}`)
    return response.json()
  }

  // 获取最新报警记录（用于实时推送模拟）
  static async getLatestAlarms(cameraId?: string, limit: number = 50): Promise<ApiResponse<Alarm[]>> {
    const params: AlarmQueryRequest = {
      page: 1,
      page_size: limit
    }
    if (cameraId) {
      params.camera_id = cameraId
    }

    const response = await this.queryAlarms(params)
    return response
  }
}

// WebSocket连接管理类
export class WebSocketManager {
  private ws: WebSocket | null = null
  private url: string
  private reconnectAttempts = 0
  private maxReconnectAttempts = 5
  private reconnectDelay = 1000
  private autoReconnect = false  // 默认不自动重连
  private reconnectTimer: NodeJS.Timeout | null = null

  constructor(url: string, autoReconnect = false) {
    this.url = url
    this.autoReconnect = autoReconnect
  }

  connect(onMessage?: (data: any) => void, onError?: (error: Event) => void) {
    try {
      this.ws = new WebSocket(this.url)
      
      this.ws.onopen = () => {
        console.log('WebSocket连接已建立')
        this.reconnectAttempts = 0
      }

      this.ws.onmessage = (event) => {
        if (onMessage) {
          try {
            const data = JSON.parse(event.data)
            onMessage(data)
          } catch (e) {
            console.error('解析WebSocket消息失败:', e)
          }
        }
      }

      this.ws.onerror = (error) => {
        // 只在开发环境或需要调试时记录错误
        if (process.env.NODE_ENV === 'development') {
          console.warn('WebSocket连接失败，这是正常的，如果服务端未提供WebSocket服务')
        }
        if (onError) {
          onError(error)
        }
      }

      this.ws.onclose = () => {
        console.log('WebSocket连接已关闭')
        // 只有在启用自动重连时才尝试重连
        if (this.autoReconnect) {
          this.attemptReconnect(onMessage, onError)
        }
      }
    } catch (error) {
      console.error('创建WebSocket连接失败:', error)
      if (onError) {
        onError(error as Event)
      }
    }
  }

  private attemptReconnect(onMessage?: (data: any) => void, onError?: (error: Event) => void) {
    if (this.reconnectAttempts < this.maxReconnectAttempts && this.autoReconnect) {
      this.reconnectAttempts++
      console.log(`尝试重连WebSocket (${this.reconnectAttempts}/${this.maxReconnectAttempts})`)
      
      this.reconnectTimer = setTimeout(() => {
        if (this.autoReconnect) { // 再次检查是否还需要重连
          this.connect(onMessage, onError)
        }
      }, this.reconnectDelay * this.reconnectAttempts)
    } else {
      console.error('WebSocket重连失败，已达到最大重连次数或已禁用自动重连')
    }
  }

  disconnect() {
    // 禁用自动重连
    this.autoReconnect = false
    
    // 清理重连定时器
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer)
      this.reconnectTimer = null
    }
    
    if (this.ws) {
      this.ws.close()
      this.ws = null
    }
  }

  isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN
  }

  // 设置自动重连
  setAutoReconnect(enabled: boolean) {
    this.autoReconnect = enabled
  }
}

// 创建视频流WebSocket连接
export const createVideoStreamWebSocket = (cameraId: string): WebSocketManager => {
  // 动态获取WebSocket地址
  const getWebSocketURL = () => {
    if (typeof window !== 'undefined') {
      // 客户端：使用当前页面的主机地址
      return `ws://${window.location.hostname}:8000/ws/live/${cameraId}`
    }
    // 服务端渲染：回退到localhost
    return `ws://localhost:8000/ws/live/${cameraId}`
  }
  
  const wsUrl = getWebSocketURL()
  return new WebSocketManager(wsUrl, false) // 视频流不自动重连，由主页面控制
}

// 状态映射函数
export const mapApiStatusToDisplay = (status: string): string => {
  switch (status.toLowerCase()) {
    case 'online':
      return '在线'
    case 'offline':
      return '离线'
    case 'error':
      return '异常'
    default:
      return '未知'
  }
}

// 显示状态映射到API状态
export const mapDisplayStatusToApi = (status: string): string => {
  switch (status) {
    case '在线':
      return 'online'
    case '离线':
      return 'offline'
    case '异常':
      return 'error'
    default:
      return 'offline'
  }
}

// 算法名称映射
export const getAlgorithmDisplayName = (algorithmId: string): string => {
  switch (algorithmId) {
    case 'fire_detect':
      return '火焰检测'
    case 'person_detect':
      return '行人检测'
    default:
      return algorithmId
  }
}

// 格式化时间
export const formatTime = (timestamp: string): string => {
  const date = new Date(timestamp)
  return date.toLocaleTimeString('zh-CN', { 
    hour12: false,
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  })
}

// 格式化日期时间
export const formatDateTime = (timestamp: string): string => {
  const date = new Date(timestamp)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false
  })
}

// 算法管理API类
export class AlgorithmAPI {
  // 获取算法列表
  static async getAlgorithmsList(): Promise<ApiResponse<Algorithm[]>> {
    const response = await fetch(`${API_BASE_URL}/algorithms/list-algorithms`)
    return response.json()
  }

  // 获取算法详情
  static async getAlgorithmDetail(algorithmId: string): Promise<ApiResponse<AlgorithmDetail>> {
    const response = await fetch(`${API_BASE_URL}/algorithms/${algorithmId}`)
    return response.json()
  }

  // 获取算法当前参数（original参数）
  static async getAlgorithmCurrentParams(algorithmId: string): Promise<ApiResponse<AlgorithmParam[]>> {
    const response = await fetch(`${API_BASE_URL}/algorithms/${algorithmId}/params/default`)
    return response.json()
  }

  // 更新算法当前参数（original参数）
  static async updateAlgorithmCurrentParams(algorithmId: string, params: Record<string, any>): Promise<ApiResponse<any>> {
    const response = await fetch(`${API_BASE_URL}/algorithms/${algorithmId}/params/default`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ params }),
    })
    return response.json()
  }

  // 恢复算法参数为默认值（将original重置为default）
  static async resetAlgorithmToDefault(algorithmId: string): Promise<ApiResponse<any>> {
    const response = await fetch(`${API_BASE_URL}/algorithms/${algorithmId}/reset-original-to-default`, {
      method: 'POST',
    })
    return response.json()
  }

  // 切换算法状态
  static async toggleAlgorithmStatus(algorithmId: string, enabled: boolean): Promise<ApiResponse<any>> {
    const response = await fetch(`${API_BASE_URL}/algorithms/${algorithmId}/toggle-status`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ enabled }),
    })
    return response.json()
  }

  // 更新算法信息
  static async updateAlgorithm(algorithmId: string, data: { name?: string, description?: string, version?: string }): Promise<ApiResponse<any>> {
    const response = await fetch(`${API_BASE_URL}/algorithms/${algorithmId}`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(data),
    })
    return response.json()
  }

  // 添加算法（伪接口）
  static async addAlgorithm(algorithmData: FormData): Promise<ApiResponse<any>> {
    const response = await fetch(`${API_BASE_URL}/algorithms/add-algorithm`, {
      method: 'POST',
      body: algorithmData,
    })
    return response.json()
  }

  // 删除算法
  static async deleteAlgorithm(algorithmId: string): Promise<ApiResponse<any>> {
    const response = await fetch(`${API_BASE_URL}/algorithms/${algorithmId}`, {
      method: 'DELETE',
    })
    return response.json()
  }

  // 获取算法使用情况
  static async getAlgorithmUsage(algorithmId: string): Promise<ApiResponse<{in_use: boolean, camera_count: number}>> {
    const response = await fetch(`${API_BASE_URL}/algorithms/${algorithmId}/usage`)
    return response.json()
  }
}

/**
 * 获取优化后的图像URL
 * @param imageId 图像ID
 * @param size 图像尺寸: thumbnail, small, medium, large, original
 * @param quality JPEG质量 (1-100)
 * @returns 优化后的图像URL
 */
export function getOptimizedImageUrl(
  imageId: number, 
  size: 'thumbnail' | 'small' | 'medium' | 'large' | 'original' = 'medium',
  quality: number = 85
): string {
  const apiBaseUrl = typeof window !== 'undefined' 
    ? `http://${window.location.hostname}:8000` 
    : 'http://localhost:8000'
  
  return `${apiBaseUrl}/api/alarms/image/${imageId}?size=${size}&quality=${quality}`
}

/**
 * 根据使用场景获取合适的图像尺寸
 */
export function getImageSizeForContext(context: 'thumbnail' | 'preview' | 'modal' | 'download'): string {
  switch (context) {
    case 'thumbnail':
      return 'thumbnail'  // 150px - 用于列表缩略图
    case 'preview':
      return 'small'      // 300px - 用于侧边栏预览
    case 'modal':
      return 'large'      // 1200px - 用于弹窗显示
    case 'download':
      return 'original'   // 原图 - 用于下载
    default:
      return 'medium'     // 600px - 默认尺寸
  }
}

/**
 * 图像预加载函数
 * @param urls 要预加载的图像URL列表
 */
export function preloadImages(urls: string[]): Promise<void[]> {
  return Promise.all(
    urls.map(url => 
      new Promise<void>((resolve, reject) => {
        const img = new Image()
        img.onload = () => resolve()
        img.onerror = () => reject(new Error(`Failed to load image: ${url}`))
        img.src = url
      })
    )
  )
} 