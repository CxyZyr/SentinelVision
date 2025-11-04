"use client"

import { useState, useEffect, useRef } from "react"
import { useSearchParams, useRouter } from "next/navigation"
import { ProtectedLayout } from "@/components/protected-layout"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Switch } from "@/components/ui/switch"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Search, Settings, ChevronLeft, ChevronRight, Video, VideoOff, Download } from "lucide-react"
import RealAlgorithmConfigPanelComponent from "@/components/real-algorithm-config-panel"
import { AlarmImageModal } from "@/components/alarm-image-modal"
import { getOptimizedImageUrl, getImageSizeForContext } from "@/lib/api"
import { useToast } from "@/hooks/use-toast"
import { 
  Camera, 
  AlgorithmConfig, 
  Alarm, 
  CameraAPI, 
  AlarmAPI, 
  AlgorithmAPI,
  WebSocketManager, 
  createVideoStreamWebSocket,
  getAlgorithmDisplayName,
  formatTime,
  formatDateTime
} from "@/lib/api"



const MainPage = () => {
  const { toast } = useToast()
  const searchParams = useSearchParams()
  const router = useRouter()
  
  // 基础状态
  const [cameras, setCameras] = useState<Camera[]>([])
  const [selectedCameraId, setSelectedCameraId] = useState<string>("")
  const [algorithms, setAlgorithms] = useState<AlgorithmConfig[]>([])
  const [alarms, setAlarms] = useState<Alarm[]>([])
  const [loading, setLoading] = useState(true)

  // UI状态
  const [searchTerm, setSearchTerm] = useState("")
  const [leftSidebarCollapsed, setLeftSidebarCollapsed] = useState(false)
  const [rightSidebarCollapsed, setRightSidebarCollapsed] = useState(false)

  // 视频流状态
  const [videoConnected, setVideoConnected] = useState(false)
  const videoRef = useRef<HTMLImageElement>(null)
  const wsManagerRef = useRef<WebSocketManager | null>(null)
  
  // 报警WebSocket状态
  const alarmWsRef = useRef<WebSocketManager | null>(null)
  const alarmReconnectTimerRef = useRef<NodeJS.Timeout | null>(null)

  // 配置面板状态
  const [selectedAlgorithmConfig, setSelectedAlgorithmConfig] = useState<string | null>(null)

  // 置顶算法ID
  const [pinnedAlgorithmId, setPinnedAlgorithmId] = useState<string | null>(null)
  
  // 报警筛选状态
  const [selectedAlgorithmFilter, setSelectedAlgorithmFilter] = useState<string>("all-results")
  
  // 报警图像弹窗状态
  const [selectedAlarm, setSelectedAlarm] = useState<Alarm | null>(null)
  const [isAlarmModalOpen, setIsAlarmModalOpen] = useState(false)

  // 加载摄像头列表
  useEffect(() => {
    loadCameras()
    
    return () => {
      disconnectAlarmWebSocket()
      disconnectVideoStream()
    }
  }, [])

  // 当选择摄像头改变时，加载算法配置
  useEffect(() => {
    if (selectedCameraId) {
      loadCameraAlgorithms()
      loadAlarms()
      connectVideoStream()
    } else {
      disconnectVideoStream()
    }
    
    // 清理函数：当摄像头切换时断开视频流
    return () => {
      disconnectVideoStream()
    }
  }, [selectedCameraId])

  // 报警WebSocket连接管理 - 独立的useEffect
  useEffect(() => {
    // 如果有摄像头，连接报警WebSocket
    if (cameras.length > 0) {
      // 先断开现有连接，避免重复连接
      disconnectAlarmWebSocket()
      // 延迟一点再连接，确保旧连接完全断开
      const timer = setTimeout(() => {
        connectAlarmWebSocket()
      }, 100)
      
      return () => {
        clearTimeout(timer)
        disconnectAlarmWebSocket()
      }
    }
  }, [cameras.length > 0]) // 只依赖是否有摄像头，避免数组引用变化导致的重复连接

  // 加载摄像头列表
  const loadCameras = async () => {
    try {
      const response = await CameraAPI.getCameraList()
      if (response.success) {
        setCameras(response.data)
        
        // 检查URL参数中是否指定了摄像头
        const cameraParam = searchParams.get('camera')
        if (cameraParam && response.data.some(camera => camera.id === cameraParam)) {
          // 如果URL参数中的摄像头存在，选择它
          setSelectedCameraId(cameraParam)
          console.log(`🎯 从URL参数选择摄像头: ${cameraParam}`)
        } else if (response.data.length > 0) {
          // 否则默认选择第一个
          setSelectedCameraId(response.data[0].id)
        }
      } else {
        toast({
          title: "加载失败",
          description: response.message,
          variant: "destructive",
        })
      }
    } catch (error) {
      console.error('加载摄像头列表失败:', error)
      toast({
        title: "加载失败",
        description: "无法连接到服务器",
        variant: "destructive",
      })
    } finally {
      setLoading(false)
    }
  }

  // 加载摄像头算法配置
  const loadCameraAlgorithms = async () => {
    if (!selectedCameraId) return

    try {
      const response = await CameraAPI.getCameraAlgorithms(selectedCameraId)
      if (response.success) {
        setAlgorithms(response.data)
        // 设置默认置顶算法
        if (response.data.length > 0 && !pinnedAlgorithmId) {
          setPinnedAlgorithmId(response.data[0].algorithm_id)
        }
      } else {
        toast({
          title: "加载算法配置失败",
          description: response.message,
          variant: "destructive",
        })
      }
    } catch (error) {
      console.error('加载算法配置失败:', error)
      toast({
        title: "加载算法配置失败",
        description: "无法连接到服务器",
        variant: "destructive",
      })
  }
  }

  // 加载报警数据
  const loadAlarms = async () => {
    if (!selectedCameraId) return

    try {
      const response = await AlarmAPI.getLatestAlarms(selectedCameraId, 50)
      if (response.success) {
        // 按时间倒序排列（最新的在前）
        const sortedAlarms = response.data.sort((a, b) => 
          new Date(b.alarm_time || b.created_at).getTime() - 
          new Date(a.alarm_time || a.created_at).getTime()
        )
        setAlarms(sortedAlarms)
      }
    } catch (error) {
      console.error('加载报警数据失败:', error)
    }
  }

  // 连接视频流
  const connectVideoStream = () => {
    if (!selectedCameraId) return

    // 断开现有连接
    disconnectVideoStream()

    try {
      const wsManager = createVideoStreamWebSocket(selectedCameraId)
      wsManagerRef.current = wsManager

      wsManager.connect(
        (data) => {
          // 处理视频流数据
          if (data.type === 'live_frame' && data.data && videoRef.current) {
            // 设置连接状态
            setVideoConnected(true)
            
            // 处理视频帧数据
            if (data.data.frame && videoRef.current) {
              // 直接将base64图像设置到img元素
              const img = videoRef.current as any
              img.src = `data:image/jpeg;base64,${data.data.frame}`
              img.style.display = 'block'
            }
          }
        },
        (error) => {
          console.error('视频流连接错误:', error)
          setVideoConnected(false)
          toast({
            title: "视频流连接失败",
            description: "无法连接到视频流",
            variant: "destructive",
          })
        }
      )
    } catch (error) {
      console.error('创建视频流连接失败:', error)
      setVideoConnected(false)
    }
  }

  // 断开视频流
  const disconnectVideoStream = () => {
    if (wsManagerRef.current) {
      wsManagerRef.current.disconnect()
      wsManagerRef.current = null
    }
    setVideoConnected(false)
  }

  // 连接报警WebSocket
  const connectAlarmWebSocket = () => {
    // 清理之前的重连定时器
    if (alarmReconnectTimerRef.current) {
      clearTimeout(alarmReconnectTimerRef.current)
      alarmReconnectTimerRef.current = null
    }
    
    // 先断开现有连接
    disconnectAlarmWebSocket()
    
    try {
      console.log('🔗 连接报警WebSocket...')
      // 使用正确的后端WebSocket地址（端口8000），启用自动重连
      const wsUrl = `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.hostname}:8000/ws/alarms`
      const wsManager = new WebSocketManager(wsUrl, true) // 启用自动重连
      alarmWsRef.current = wsManager

      wsManager.connect(
        (data) => {
          // 处理报警推送数据
          if (data.type === 'alarm_image' && data.data) {
            const alarmData = data.data
            // 只有当前摄像头的报警才添加到列表
            if (alarmData.camera_id === selectedCameraId) {
              setAlarms(prevAlarms => {
                const currentTime = Date.now()
                
                // 为实时WebSocket报警创建原图和结果图两条记录
                const originalAlarm: Alarm = {
                  id: -currentTime - 1, // 使用负数区分实时报警，-1表示原图
                  alarm_id: alarmData.alarm_id,
                  is_result_image: false,
                  image_type: 'jpg',
                  file_url: alarmData.original_url,
                  file_path: alarmData.original_image_path,
                  file_size: 0,
                  file_type: 'image/jpeg',
                  created_at: alarmData.timestamp,
                  alarm_time: alarmData.timestamp,
                  camera_id: alarmData.camera_id,
                  camera_name: cameras.find(c => c.id === alarmData.camera_id)?.name || '未知摄像头',
                  algorithm_id: alarmData.algorithm_id,
                  algorithm_name: alarmData.algorithm_name,
                  file_exists: true
                }
                
                const resultAlarm: Alarm = {
                  id: -currentTime - 2, // 使用负数区分实时报警，-2表示结果图
                  alarm_id: alarmData.alarm_id,
                  is_result_image: true,
                  image_type: 'jpg',
                  file_url: alarmData.result_url,
                  file_path: alarmData.result_image_path,
                  file_size: 0,
                  file_type: 'image/jpeg',
                  created_at: alarmData.timestamp,
                  alarm_time: alarmData.timestamp,
                  camera_id: alarmData.camera_id,
                  camera_name: cameras.find(c => c.id === alarmData.camera_id)?.name || '未知摄像头',
                  algorithm_id: alarmData.algorithm_id,
                  algorithm_name: alarmData.algorithm_name,
                  file_exists: true
                }
                
                // 添加新报警（原图在前，结果图在后）并按时间倒序排列，保持最多50条记录
                const allAlarms = [originalAlarm, resultAlarm, ...prevAlarms]
                const sortedAlarms = allAlarms.sort((a, b) => 
                  new Date(b.alarm_time || b.created_at).getTime() - 
                  new Date(a.alarm_time || a.created_at).getTime()
                )
                return sortedAlarms.slice(0, 50)
              })

              // 显示通知
              toast({
                title: "新报警！",
                description: `${getAlgorithmDisplayName(alarmData.algorithm_id)} 检测到异常`,
                variant: "destructive",
              })
            }
          }
        },
        (error) => {
          // 只在开发环境记录WebSocket连接错误
          if (process.env.NODE_ENV === 'development') {
            console.warn('报警WebSocket连接失败，这是正常的，如果服务端未提供WebSocket服务')
          }
          // WebSocketManager会自动处理重连，无需手动重连
        }
      )
    } catch (error) {
      console.error('创建报警WebSocket连接失败:', error)
      // WebSocketManager会自动处理重连，无需手动重连
    }
  }

  // 断开报警WebSocket
  const disconnectAlarmWebSocket = () => {
    // 清理重连定时器
    if (alarmReconnectTimerRef.current) {
      clearTimeout(alarmReconnectTimerRef.current)
      alarmReconnectTimerRef.current = null
    }
    
    if (alarmWsRef.current) {
      console.log('🔌 断开报警WebSocket连接')
      alarmWsRef.current.disconnect()
      alarmWsRef.current = null
    }
  }

  // 切换算法开关
  const toggleAlgorithm = async (algorithmId: string) => {
    if (!selectedCameraId) return

    const algorithm = algorithms.find(alg => alg.algorithm_id === algorithmId)
    if (!algorithm) return

    // 如果要启用算法，先检查全局算法状态
    if (!algorithm.is_enabled) {
      try {
        // 获取全局算法详情
        const globalAlgorithmResponse = await AlgorithmAPI.getAlgorithmDetail(algorithmId)
        if (globalAlgorithmResponse.success) {
          const globalAlgorithm = globalAlgorithmResponse.data
          // 检查全局算法是否已启用
          if (!globalAlgorithm.status) {
            toast({
              title: "无法启用算法",
              description: `${getAlgorithmDisplayName(algorithmId)} 的全局开关未启用，请先在算法管理页面中启用该算法`,
              variant: "destructive",
            })
            return
          }
        } else {
          toast({
            title: "检查失败",
            description: "无法获取算法状态信息",
            variant: "destructive",
          })
          return
        }
      } catch (error) {
        console.error('检查全局算法状态失败:', error)
        toast({
          title: "检查失败",
          description: "无法连接到服务器",
          variant: "destructive",
        })
        return
      }
    }

    try {
      const response = await CameraAPI.toggleAlgorithm(
        selectedCameraId, 
        algorithmId, 
        !algorithm.is_enabled
      )
      
      if (response.success) {
        // 更新本地状态
        setAlgorithms(algorithms.map(alg => 
          alg.algorithm_id === algorithmId 
            ? { ...alg, is_enabled: !alg.is_enabled }
            : alg
        ))
        
        toast({
          title: "操作成功",
          description: `${getAlgorithmDisplayName(algorithmId)} 已${!algorithm.is_enabled ? '启用' : '停用'}`,
        })
      } else {
        toast({
          title: "操作失败",
          description: response.message,
          variant: "destructive",
        })
      }
    } catch (error) {
      console.error('切换算法状态失败:', error)
      toast({
        title: "操作失败",
        description: "无法连接到服务器",
        variant: "destructive",
      })
    }
  }

  // 过滤算法
  const filteredAlgorithms = algorithms.filter((alg) => 
    getAlgorithmDisplayName(alg.algorithm_id).toLowerCase().includes(searchTerm.toLowerCase())
  )

  // 切换置顶算法
  const togglePinAlgorithm = (algorithmId: string) => {
    if (pinnedAlgorithmId === algorithmId) {
      setPinnedAlgorithmId(null)
    } else {
      setPinnedAlgorithmId(algorithmId)
    }
  }

  // 处理报警图像点击
  const handleAlarmImageClick = (alarm: Alarm) => {
    setSelectedAlarm(alarm)
    setIsAlarmModalOpen(true)
  }

  // 关闭报警图像弹窗
  const handleCloseAlarmModal = () => {
    setIsAlarmModalOpen(false)
    setSelectedAlarm(null)
  }

  // 排序算法：置顶的在前面
  const sortedAlgorithms = [...filteredAlgorithms].sort((a, b) => {
    if (pinnedAlgorithmId === a.algorithm_id) return -1
    if (pinnedAlgorithmId === b.algorithm_id) return 1
    return 0
  })

  // 修改摄像头加载后的useEffect
  useEffect(() => {
    if (cameras.length > 0) {
      // 如果有摄像头，默认选择第一个并连接报警WebSocket
      if (!selectedCameraId) {
        setSelectedCameraId(cameras[0].id)
      }
      connectAlarmWebSocket()
    }
  }, [cameras])

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">加载中...</p>
        </div>
      </div>
    )
  }

  return (
    <ProtectedLayout>
      <div className="flex h-[calc(100vh-80px)]">
        {/* Left Sidebar - Algorithm Control */}
        {!leftSidebarCollapsed && (
          <div className="w-80 min-w-80 max-w-80 bg-white border-r border-gray-200 flex flex-col h-full flex-shrink-0">
            {/* 侧边栏头部 */}
            <div className="p-4 border-b border-gray-200 flex-shrink-0">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                  <Button
                    variant="ghost"
                    size="sm"
                    className="h-6 w-6 p-0"
                    onClick={() => setLeftSidebarCollapsed(!leftSidebarCollapsed)}
                  >
                    <ChevronLeft className="w-4 h-4 text-gray-400" />
                  </Button>
                  <h2 className="text-lg font-semibold">算法控制</h2>
                </div>
              </div>

              <div className="relative mb-4">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-gray-400" />
                <Input
                  placeholder="请输入算法名称进行查询"
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>

              {/* 当前摄像头信息 */}
              {selectedCameraId && (
                <div className="text-sm text-gray-600 mb-2">
                  当前摄像头: {cameras.find(c => c.id === selectedCameraId)?.name || '未知'}
                </div>
              )}
            </div>

            {/* 侧边栏内容 */}
            <div className="flex-1 overflow-y-auto p-4">
              <div className="space-y-3">
                {sortedAlgorithms.map((algorithm) => (
                  <Card key={algorithm.algorithm_id} className="p-3 group relative">
                    <div className="flex items-center justify-between mb-1">
                      <div className="flex items-center gap-2">
                        <span className="font-medium text-sm whitespace-nowrap">
                          {getAlgorithmDisplayName(algorithm.algorithm_id)}
                        </span>
                        <Button
                          variant="ghost"
                          size="sm"
                          className="h-5 w-5 p-0 flex-shrink-0"
                          onClick={() => setSelectedAlgorithmConfig(algorithm.algorithm_id)}
                        >
                          <Settings className="w-3 h-3 text-sky-400" />
                        </Button>
                      </div>
                      <div className="flex items-center gap-2 flex-shrink-0">
                        <Switch
                          checked={algorithm.is_enabled}
                          onCheckedChange={() => toggleAlgorithm(algorithm.algorithm_id)}
                          className="scale-75 data-[state=checked]:bg-sky-400"
                        />
                        <div className="relative">
                          <Button
                            variant="ghost"
                            size="sm"
                            className={`h-5 w-5 p-0 text-xs font-medium transition-opacity duration-200 ${
                              pinnedAlgorithmId === algorithm.algorithm_id
                                ? "opacity-100 bg-gray-800 text-white hover:bg-gray-700"
                                : "opacity-0 group-hover:opacity-100 bg-gray-100 text-gray-600 hover:bg-gray-200"
                            }`}
                            onClick={() => togglePinAlgorithm(algorithm.algorithm_id)}
                          >
                            顶
                          </Button>
                        </div>
                      </div>
                    </div>
                    <div className="text-xs text-gray-500">
                      状态: {algorithm.is_enabled ? '启用' : '停用'}
                    </div>
                  </Card>
                ))}
                
                {sortedAlgorithms.length === 0 && (
                  <div className="text-center text-gray-500 py-8">
                    {searchTerm ? '没有找到匹配的算法' : '暂无算法配置'}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Center and Right - Main Content Area */}
        {selectedAlgorithmConfig ? (
          // Algorithm Configuration Panel
          <div className="flex-1 min-w-0">
            <RealAlgorithmConfigPanelComponent
              cameraId={selectedCameraId}
              algorithmId={selectedAlgorithmConfig || ""}
              onClose={() => setSelectedAlgorithmConfig(null)}
            />
          </div>
        ) : (
          <>
            {/* Center - Main Video Feed */}
            <div className="flex-1 relative bg-gray-50 h-full min-w-0 p-3">
              {/* 展开按钮 */}
              {leftSidebarCollapsed && (
                <Button
                  variant="ghost"
                  size="sm"
                  className="absolute top-4 left-4 z-20 bg-white/80 hover:bg-white shadow-md"
                  onClick={() => setLeftSidebarCollapsed(false)}
                >
                  <ChevronRight className="w-4 h-4" />
                </Button>
              )}

              {rightSidebarCollapsed && (
                <Button
                  variant="ghost"
                  size="sm"
                  className="absolute top-4 right-4 z-20 bg-white/80 hover:bg-white shadow-md"
                  onClick={() => setRightSidebarCollapsed(false)}
                >
                  <ChevronLeft className="w-4 h-4" />
                </Button>
              )}

              {/* 整个中间区域的统一边框容器 */}
              <div className="w-full h-full bg-white rounded-2xl border-2 border-gray-200 shadow-lg overflow-hidden flex flex-col">
                {/* 摄像头选择区域 - 统一底色，凸显下拉框 */}
                <div className="flex-shrink-0 p-4 bg-gray-100 border-b border-gray-200">
                  <div className="flex items-center justify-center gap-4">
                    <span className="text-sm text-gray-600 font-medium">选择摄像头</span>
                    <Select value={selectedCameraId} onValueChange={setSelectedCameraId}>
                      <SelectTrigger className="w-48 bg-white border-gray-300 shadow-sm">
                        <SelectValue placeholder="请选择摄像头" />
                      </SelectTrigger>
                      <SelectContent>
                        {cameras.map((camera) => (
                          <SelectItem key={camera.id} value={camera.id}>
                            {camera.name}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <div className="flex items-center gap-2">
                      {videoConnected ? (
                        <Video className="w-4 h-4 text-green-500" />
                      ) : (
                        <VideoOff className="w-4 h-4 text-red-500" />
                      )}
                      <span className="text-xs text-gray-500">
                        {videoConnected ? '已连接' : '未连接'}
                      </span>
                    </div>
                  </div>
                </div>

                {/* 主视频显示区域 - 去除实时监控标签 */}
                <div className="flex-1 relative bg-gray-100 flex items-center justify-center">
                  <img
                    ref={videoRef}
                    className="max-w-full max-h-full object-contain"
                    style={{ display: videoConnected ? 'block' : 'none' }}
                    alt="实时视频流"
                  />
                  {!videoConnected && (
                    <div className="text-gray-400 text-lg text-center">
                      <VideoOff className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                      <div className="text-xl font-medium text-gray-600 mb-2">视频流显示区域</div>
                      <div className="text-sm text-gray-500">
                        {selectedCameraId ? '正在连接视频流...' : '请选择摄像头开始监控'}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Right Sidebar - Inference Results */}
            {!rightSidebarCollapsed && (
              <div className="w-80 min-w-80 max-w-80 bg-white border-l border-gray-200 flex flex-col h-full flex-shrink-0">
                {/* 侧边栏头部 */}
                <div className="p-4 border-b border-gray-200 flex-shrink-0">
                  <div className="flex items-center justify-between mb-4">
                    <h2 className="text-lg font-semibold">推理结果</h2>
                    <Button
                      variant="ghost"
                      size="sm"
                      className="h-6 w-6 p-0"
                      onClick={() => setRightSidebarCollapsed(!rightSidebarCollapsed)}
                    >
                      <ChevronRight className="w-4 h-4 text-gray-400" />
                    </Button>
                  </div>

                  <div className="mb-4">
                    <Select value={selectedAlgorithmFilter} onValueChange={setSelectedAlgorithmFilter}>
                      <SelectTrigger className="text-sm">
                        <SelectValue placeholder="所有算法结果" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="all-results">所有算法结果</SelectItem>
                        {algorithms.map(algorithm => (
                          <SelectItem key={algorithm.algorithm_id} value={algorithm.algorithm_id}>
                            {getAlgorithmDisplayName(algorithm.algorithm_id)}
                            {algorithm.is_enabled ? "" : " (已停用)"}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>

                  <div className="flex items-center gap-2">
                    <span className="text-sm text-gray-600">
                      共计{alarms.filter(alarm => {
                        if (!alarm.is_result_image) return false
                        if (selectedAlgorithmFilter === "all-results") return true
                        return alarm.algorithm_id === selectedAlgorithmFilter
                      }).length}条
                    </span>
                    <Button 
                      variant="link" 
                      size="sm" 
                      className="text-blue-600 p-0 h-auto"
                      onClick={loadAlarms}
                    >
                      刷新
                    </Button>
                    <Button 
                      variant="link" 
                      size="sm" 
                      className="text-green-600 p-0 h-auto flex items-center gap-1"
                      onClick={() => router.push('/data')}
                    >
                      <Download className="w-3 h-3" />
                      下载
                    </Button>
                  </div>
                </div>

                {/* 侧边栏内容 */}
                <div className="flex-1 overflow-y-auto p-4">
                  <div className="space-y-3">
                    {alarms.filter(alarm => {
                      if (!alarm.is_result_image) return false
                      if (selectedAlgorithmFilter === "all-results") return true
                      return alarm.algorithm_id === selectedAlgorithmFilter
                    }).map((alarm) => (
                      <Card 
                        key={alarm.id} 
                        className="p-3 cursor-pointer hover:shadow-md transition-shadow"
                        onClick={() => handleAlarmImageClick(alarm)}
                      >
                        <div className="flex gap-3">
                          <div className="relative w-16 h-12">
                            <img
                              src={alarm.file_exists 
                                ? (alarm.id < 0 // 实时报警使用file_url
                                    ? alarm.file_url 
                                    : getOptimizedImageUrl(alarm.id, 'thumbnail', 80))
                                : '/placeholder.svg'
                              }
                              alt={getAlgorithmDisplayName(alarm.algorithm_id)}
                              className="w-full h-full object-cover rounded transition-opacity duration-200"
                              loading="lazy"
                              onError={(e) => {
                                const target = e.target as HTMLImageElement
                                target.src = '/placeholder.svg'
                              }}
                            />
                          </div>
                          <div className="flex-1">
                            <div className="font-medium text-sm">
                              {getAlgorithmDisplayName(alarm.algorithm_id)}
                            </div>
                            <div className="text-xs text-gray-500">
                              {formatDateTime(alarm.alarm_time || alarm.created_at)}
                            </div>
                            <div className="text-xs text-blue-600">
                              {alarm.camera_name}
                            </div>
                          </div>
                        </div>
                      </Card>
                    ))}
                    
                    {alarms.filter(alarm => {
                      if (!alarm.is_result_image) return false
                      if (selectedAlgorithmFilter === "all-results") return true
                      return alarm.algorithm_id === selectedAlgorithmFilter
                    }).length === 0 && (
                      <div className="text-center text-gray-500 py-8">
                        {selectedAlgorithmFilter === "all-results" 
                          ? "暂无检测结果"
                          : `暂无${getAlgorithmDisplayName(selectedAlgorithmFilter)}检测结果`
                        }
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}
          </>
        )}
      </div>
      
      {/* 报警图像弹窗 */}
      <AlarmImageModal
        isOpen={isAlarmModalOpen}
        onClose={handleCloseAlarmModal}
        alarm={selectedAlarm}
        allAlarms={alarms}
      />
    </ProtectedLayout>
  )
}

export default MainPage
