"use client"

import { useState, useEffect } from "react"
import { ProtectedLayout } from "@/components/protected-layout"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog"
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger } from "@/components/ui/alert-dialog"
import { ChevronLeft, ChevronRight, Download, Play, Trash2 } from "lucide-react"
import { useToast } from "@/hooks/use-toast"
import { format } from "date-fns"

// 动态获取API地址
const getAPIBaseURL = () => {
  if (typeof window !== 'undefined') {
    return `http://${window.location.hostname}:8000`
  }
  return 'http://localhost:8000'
}

// 数据接口定义
interface Camera {
  id: string
  name: string
  description: string
  rtsp_url: string
  status: string
  created_at: string
  updated_at: string
  algorithms_count: number
}

interface Algorithm {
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

interface Alarm {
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

interface AlarmResponse {
  success: boolean
  message: string
  data: Alarm[]
  pagination: {
    total: number
    returned: number
    offset: number
    limit: number
    has_more: boolean
  }
}

export default function DataPage() {
  const { toast } = useToast()
  
  // 基础数据
  const [cameras, setCameras] = useState<Camera[]>([])
  const [algorithms, setAlgorithms] = useState<Algorithm[]>([])
  const [alarms, setAlarms] = useState<Alarm[]>([])
  const [loading, setLoading] = useState(false)
  
  // 筛选条件
  const [selectedCameraId, setSelectedCameraId] = useState<string>("all-cameras")
  const [selectedAlgorithmId, setSelectedAlgorithmId] = useState<string>("all-results")
  const [startDateTime, setStartDateTime] = useState<string>("")
  const [endDateTime, setEndDateTime] = useState<string>("")
  
  // 显示控制
  const [showResultImages, setShowResultImages] = useState(false) // false=原图, true=结果图
  
  // 分页控制
  const [currentPage, setCurrentPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)
  const [totalCount, setTotalCount] = useState(0)
  const [jumpPage, setJumpPage] = useState("")
  
  // 选择控制
  const [selectedItems, setSelectedItems] = useState<number[]>([])
  const [selectAll, setSelectAll] = useState(false)
  
  // 下载对话框
  const [isDownloadDialogOpen, setIsDownloadDialogOpen] = useState(false)
  const [downloadOptions, setDownloadOptions] = useState({
    resultImage: true,
    originalImage: true,
  })
  const [isDownloading, setIsDownloading] = useState(false)
  const [isDeleting, setIsDeleting] = useState(false)

  // 初始化数据
  useEffect(() => {
    loadInitialData()
  }, [])

  // 当分页参数变化时重新查询
  useEffect(() => {
    if (cameras.length > 0 && algorithms.length > 0) {
      queryAlarms()
    }
  }, [currentPage, pageSize, showResultImages])

  // 加载基础数据
  const loadInitialData = async () => {
    try {
      await Promise.all([
        loadCameras(),
        loadAlgorithms()
      ])
      // 不设置默认时间范围，显示所有图像
      // setStartDateTime("") 
      // setEndDateTime("")
      
      // 延迟查询，确保状态更新
      setTimeout(() => queryAlarms(), 100)
    } catch (error) {
      console.error("初始化失败:", error)
    }
  }

  // 加载摄像头列表
  const loadCameras = async () => {
    try {
      const response = await fetch(`${getAPIBaseURL()}/api/cameras/list-cameras`)
      const result = await response.json()
      if (result.success) {
        setCameras(result.data)
      }
    } catch (error) {
      console.error('加载摄像头失败:', error)
    }
  }

  // 加载算法列表
  const loadAlgorithms = async () => {
    try {
      const response = await fetch(`${getAPIBaseURL()}/api/algorithms/list-algorithms`)
      const result = await response.json()
      if (result.success) {
        setAlgorithms(result.data)
      }
    } catch (error) {
      console.error('加载算法失败:', error)
    }
  }

  // 查询报警数据
  const queryAlarms = async () => {
    setLoading(true)
    try {
      const params = new URLSearchParams()
      
      // 筛选条件
      if (selectedCameraId !== "all-cameras") {
        params.append('camera_id', selectedCameraId)
      }
      if (selectedAlgorithmId !== "all-results") {
        params.append('algorithm_id', selectedAlgorithmId)
      }
      
      // 图像类型筛选 - 根据当前显示模式
      params.append('is_result_image', showResultImages.toString())
      
      // 时间范围
      if (startDateTime) {
        params.append('start_date', new Date(startDateTime).toISOString())
      }
      if (endDateTime) {
        params.append('end_date', new Date(endDateTime).toISOString())
      }
      
      // 分页
      params.append('limit', pageSize.toString())
      params.append('offset', ((currentPage - 1) * pageSize).toString())
      
      const response = await fetch(`${getAPIBaseURL()}/api/alarms/query-alarms?${params}`)
      const result: AlarmResponse = await response.json()
      
      if (result.success) {
        setAlarms(result.data)
        setTotalCount(result.pagination.total)
        setSelectedItems([]) // 清空选择
        setSelectAll(false)
      }
    } catch (error) {
      console.error('查询失败:', error)
      toast({
        title: "查询失败",
        description: "网络连接错误",
        variant: "destructive",
      })
    } finally {
      setLoading(false)
    }
  }

  // 全选控制
  const handleSelectAll = (checked: boolean) => {
    setSelectAll(checked)
    if (checked) {
      setSelectedItems(alarms.map((item) => item.id))
    } else {
      setSelectedItems([])
    }
  }

  // 单项选择
  const handleItemSelect = (id: number, checked: boolean) => {
    if (checked) {
      setSelectedItems([...selectedItems, id])
    } else {
      setSelectedItems(selectedItems.filter((item) => item !== id))
      setSelectAll(false)
    }
  }

  // 批量下载
  const handleDownload = async () => {
    if (selectedItems.length === 0) {
      toast({
        title: "请选择要下载的文件",
        variant: "destructive",
      })
      return
    }

    setIsDownloading(true)
    try {
      // 构建下载数据 - 按alarm_id分组，避免重复
      const alarmGroups = new Map<string, boolean>()
      
      selectedItems.forEach(itemId => {
        const alarm = alarms.find(a => a.id === itemId)
        if (alarm && !alarmGroups.has(alarm.alarm_id)) {
          alarmGroups.set(alarm.alarm_id, true)
        }
      })

      // 为每个唯一的alarm_id构建下载项
      const downloadAlarms = Array.from(alarmGroups.keys()).map(alarmId => ({
        alarm_id: alarmId,
        include_original: downloadOptions.originalImage,
        include_result: downloadOptions.resultImage
      }))

      const downloadData = {
        alarms: downloadAlarms,
        filename: `alarm_batch_${format(new Date(), 'yyyyMMdd_HHmmss')}`
      }

      console.log("下载请求:", downloadData)
      console.log(`选中 ${selectedItems.length} 个文件，对应 ${downloadAlarms.length} 个唯一报警`)

      const response = await fetch(`${getAPIBaseURL()}/api/alarms/download-alarms`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(downloadData)
      })

      if (response.ok) {
        const blob = await response.blob()
        const url = window.URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = `${downloadData.filename}.zip`
        document.body.appendChild(a)
        a.click()
        window.URL.revokeObjectURL(url)
        document.body.removeChild(a)
        
        toast({
          title: "下载成功",
          description: `已下载 ${downloadAlarms.length} 个报警的图像文件`,
        })
        setIsDownloadDialogOpen(false)
      } else {
        throw new Error(`下载失败: ${response.status}`)
      }
    } catch (error) {
      console.error('下载失败:', error)
      toast({
        title: "下载失败",
        description: error instanceof Error ? error.message : "网络连接错误",
        variant: "destructive",
      })
    } finally {
      setIsDownloading(false)
    }
  }

  // 批量删除
  const handleDelete = async () => {
    if (selectedItems.length === 0) {
      toast({
        title: "请选择要删除的文件",
        variant: "destructive",
      })
      return
    }

    setIsDeleting(true)
    try {
      // 获取唯一的alarm_id列表
      const alarmIds = Array.from(new Set(
        selectedItems.map(itemId => {
          const alarm = alarms.find(a => a.id === itemId)
          return alarm?.alarm_id
        }).filter(Boolean)
      )) as string[]

      let deletedCount = 0
      for (const alarmId of alarmIds) {
        try {
          const params = new URLSearchParams()
          params.append('alarm_id', alarmId)
          params.append('confirm', 'true')

          const response = await fetch(`${getAPIBaseURL()}/api/alarms/delete-alarms?${params}`, {
            method: 'DELETE'
          })
          
          if (response.ok) {
            const result = await response.json()
            if (result.success) {
              deletedCount += result.data.deleted_records
            }
          }
        } catch (error) {
          console.error(`删除 ${alarmId} 失败:`, error)
        }
      }

      if (deletedCount > 0) {
        toast({
          title: "删除成功",
          description: `已删除 ${deletedCount} 条记录`,
        })
        // 重新查询数据
        await queryAlarms()
      }
    } catch (error) {
      console.error('删除失败:', error)
      toast({
        title: "删除失败",
        description: "网络连接错误",
        variant: "destructive",
      })
    } finally {
      setIsDeleting(false)
    }
  }

  // 页面跳转
  const handleJumpToPage = () => {
    const page = parseInt(jumpPage)
    const totalPages = Math.ceil(totalCount / pageSize)
    if (page >= 1 && page <= totalPages) {
      setCurrentPage(page)
      setJumpPage("")
    }
  }

  // 计算总页数
  const totalPages = Math.ceil(totalCount / pageSize)

  // 格式化时间显示
  const formatTime = (dateTime: string) => {
    try {
      return format(new Date(dateTime), 'yyyy-MM-dd HH:mm:ss')
    } catch {
      return dateTime
    }
  }

  // 格式化紧凑时间显示（用于卡片）
  const formatCompactTime = (dateTime: string) => {
    try {
      return format(new Date(dateTime), 'MM-dd HH:mm')
    } catch {
      return dateTime
    }
  }

  return (
    <ProtectedLayout>
      <main className="p-6">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-800 mb-2">数据管理</h1>
          <p className="text-gray-600">查看并管理摄像头运行结果图像</p>
        </div>

        <div className="bg-white rounded-lg p-6 mb-6 shadow-sm">
          {/* 第一行：筛选条件和操作按钮 */}
          <div className="flex items-center gap-4 flex-wrap mb-4">
            <Select value={selectedCameraId} onValueChange={setSelectedCameraId}>
              <SelectTrigger className="w-48">
                <SelectValue placeholder="全部摄像头" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all-cameras">全部摄像头</SelectItem>
                {cameras.map(camera => (
                  <SelectItem key={camera.id} value={camera.id}>
                    {camera.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            <Select value={selectedAlgorithmId} onValueChange={setSelectedAlgorithmId}>
              <SelectTrigger className="w-48">
                <SelectValue placeholder="所有算法结果" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all-results">所有算法结果</SelectItem>
                {algorithms.map(algorithm => (
                  <SelectItem key={algorithm.id} value={algorithm.id}>
                    {algorithm.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            <div className="flex items-center gap-2">
              <Input 
                type="datetime-local" 
                className="w-48" 
                value={startDateTime}
                onChange={(e) => setStartDateTime(e.target.value)}
              />
              <span className="text-gray-400">-</span>
              <Input 
                type="datetime-local" 
                className="w-48" 
                value={endDateTime}
                onChange={(e) => setEndDateTime(e.target.value)}
              />
            </div>

            <Button 
              className="bg-blue-600 hover:bg-blue-700 text-white px-6"
              onClick={() => {
                setCurrentPage(1)
                queryAlarms()
              }}
              disabled={loading}
            >
              {loading ? "查询中..." : "查询"}
            </Button>

            {/* 下载和删除按钮与时间选择在同一行 */}
            <div className="ml-auto flex items-center gap-2">
              <Dialog open={isDownloadDialogOpen} onOpenChange={setIsDownloadDialogOpen}>
                <DialogTrigger asChild>
                  <Button 
                    variant="outline" 
                    className="bg-gray-500 text-white hover:bg-gray-600 border-gray-500"
                    disabled={selectedItems.length === 0}
                  >
                    <Download className="w-4 h-4 mr-1" />
                    下载
                  </Button>
                </DialogTrigger>
                <DialogContent className="max-w-md">
                  <DialogHeader>
                    <DialogTitle>
                      <div className="flex items-center gap-2">
                        <Button variant="outline" className="bg-gray-500 text-white hover:bg-gray-600 border-gray-500">
                          下载
                        </Button>
                        <Button variant="outline" className="text-red-600 border-red-200 hover:bg-red-50">
                          删除
                        </Button>
                      </div>
                    </DialogTitle>
                  </DialogHeader>
                  <div className="space-y-4 mt-4">
                    <div className="flex items-center justify-between p-3 border rounded-lg">
                      <div className="flex items-center gap-3">
                        <div className="w-12 h-8 bg-gray-200 rounded"></div>
                        <div>
                          <div className="font-medium">结果图</div>
                          <div className="text-sm text-gray-500">
                            {selectedItems.length > 0 
                              ? `${Math.round(selectedItems.map(id => alarms.find(a => a.id === id)?.file_size || 0).reduce((a, b) => a + b, 0) / 1024 / 1024)}MB`
                              : "0MB"
                            }
                          </div>
                        </div>
                      </div>
                      <Checkbox
                        checked={downloadOptions.resultImage}
                        onCheckedChange={(checked) =>
                          setDownloadOptions({ ...downloadOptions, resultImage: checked as boolean })
                        }
                      />
                    </div>
                    <div className="flex items-center justify-between p-3 border rounded-lg">
                      <div className="flex items-center gap-3">
                        <div className="w-12 h-8 bg-gray-200 rounded"></div>
                        <div>
                          <div className="font-medium">原图</div>
                          <div className="text-sm text-gray-500">
                            {selectedItems.length > 0 
                              ? `${Math.round(selectedItems.map(id => alarms.find(a => a.id === id)?.file_size || 0).reduce((a, b) => a + b, 0) / 1024 / 1024)}MB`
                              : "0MB"
                            }
                          </div>
                        </div>
                      </div>
                      <Checkbox
                        checked={downloadOptions.originalImage}
                        onCheckedChange={(checked) =>
                          setDownloadOptions({ ...downloadOptions, originalImage: checked as boolean })
                        }
                      />
                    </div>
                    <div className="flex gap-2 pt-4">
                      <Button variant="outline" onClick={() => setIsDownloadDialogOpen(false)} className="flex-1">
                        取消
                      </Button>
                      <Button 
                        onClick={handleDownload} 
                        className="bg-blue-600 hover:bg-blue-700 flex-1"
                        disabled={isDownloading}
                      >
                        {isDownloading ? "下载中..." : "确认下载"}
                      </Button>
                    </div>
                  </div>
                </DialogContent>
              </Dialog>
              
              <AlertDialog>
                <AlertDialogTrigger asChild>
                  <Button 
                    variant="outline" 
                    className="text-red-600 border-red-200 hover:bg-red-50"
                    disabled={selectedItems.length === 0}
                  >
                    <Trash2 className="w-4 h-4 mr-1" />
                    删除
                  </Button>
                </AlertDialogTrigger>
                <AlertDialogContent>
                  <AlertDialogHeader>
                    <AlertDialogTitle>确认删除</AlertDialogTitle>
                    <AlertDialogDescription>
                      <div className="space-y-2">
                        <p>您即将删除 {selectedItems.length} 个文件项。</p>
                        <p className="text-amber-600 font-medium">
                          ⚠️ 此操作将同时删除数据库中对应的原图和结果图文件
                        </p>
                        <p className="text-red-600 font-medium">此操作不可恢复，请谨慎操作！</p>
                      </div>
                    </AlertDialogDescription>
                  </AlertDialogHeader>
                  <AlertDialogFooter>
                    <AlertDialogCancel>取消</AlertDialogCancel>
                    <AlertDialogAction 
                      onClick={handleDelete}
                      disabled={isDeleting}
                      className="bg-red-600 hover:bg-red-700"
                    >
                      {isDeleting ? "删除中..." : "确认删除"}
                    </AlertDialogAction>
                  </AlertDialogFooter>
                </AlertDialogContent>
              </AlertDialog>
            </div>
          </div>

          {/* 第二行：统计信息和全选 */}
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-600">共计{totalCount}条</span>
              <button 
                className="text-blue-600 text-sm hover:underline ml-2"
                onClick={() => {
                  setShowResultImages(!showResultImages)
                  setCurrentPage(1)
                }}
              >
                {showResultImages ? "展示原图" : "展示结果图"}
              </button>
            </div>

            <div className="flex items-center gap-2">
              <Checkbox 
                id="select-all" 
                checked={selectAll} 
                onCheckedChange={handleSelectAll}
                disabled={alarms.length === 0}
              />
              <label htmlFor="select-all" className="text-sm text-gray-600">
                全选
              </label>
            </div>
          </div>
        </div>

        {/* 图片网格 */}
        <div className="grid grid-cols-7 gap-4 mb-6">
          {alarms.map((alarm) => (
            <Card key={alarm.id} className="relative overflow-hidden hover:shadow-md transition-shadow">
              <div className="relative">
                <img
                  src={alarm.file_exists 
                    ? `${getAPIBaseURL()}${alarm.file_url}` 
                    : '/placeholder.svg?height=120&width=160'
                  }
                  alt={alarm.camera_name}
                  className="w-full h-28 object-cover"
                  onError={(e) => {
                    const target = e.target as HTMLImageElement
                    target.src = '/placeholder.svg?height=120&width=160'
                  }}
                />
                <div className="absolute top-2 left-2">
                  <Checkbox
                    checked={selectedItems.includes(alarm.id)}
                    onCheckedChange={(checked) => handleItemSelect(alarm.id, checked as boolean)}
                    className="bg-white/80"
                  />
                </div>

                <div className="absolute bottom-0 left-0 right-0 bg-black/60 text-white p-2">
                  <div className="flex items-center justify-between text-xs">
                    <span className="flex items-center gap-1">
                      <Play className="w-3 h-3" />
                      {alarm.camera_name}
                    </span>
                    <span>{formatCompactTime(alarm.alarm_time)}</span>
                  </div>
                </div>
              </div>
            </Card>
          ))}
        </div>

        {/* 空状态 */}
        {!loading && alarms.length === 0 && (
          <div className="text-center py-12">
            <p className="text-gray-500">暂无数据</p>
          </div>
        )}

        {/* 加载状态 */}
        {loading && (
          <div className="text-center py-12">
            <p className="text-gray-600">正在加载...</p>
          </div>
        )}

        {/* 分页控制 */}
        <div className="flex items-center justify-center gap-4">
          <span className="text-sm text-gray-600">共{totalCount}条</span>
          <div className="flex items-center gap-1">
            <Button 
              variant="ghost" 
              size="sm" 
              className="w-8 h-8 p-0"
              onClick={() => setCurrentPage(Math.max(1, currentPage - 1))}
              disabled={currentPage <= 1}
            >
              <ChevronLeft className="w-4 h-4" />
            </Button>
            
            {/* 页码按钮 */}
            {Array.from({ length: Math.min(5, totalPages) }, (_, index) => {
              let pageNumber
              if (totalPages <= 5) {
                pageNumber = index + 1
              } else {
                if (currentPage <= 3) {
                  pageNumber = index + 1
                } else if (currentPage >= totalPages - 2) {
                  pageNumber = totalPages - 4 + index
                } else {
                  pageNumber = currentPage - 2 + index
                }
              }
              
              return (
                <Button 
                  key={pageNumber}
                  variant="ghost" 
                  size="sm" 
                  className={`w-8 h-8 p-0 ${
                    currentPage === pageNumber 
                      ? "bg-blue-600 text-white hover:bg-blue-700" 
                      : ""
                  }`}
                  onClick={() => setCurrentPage(pageNumber)}
                >
                  {pageNumber}
                </Button>
              )
            })}
            
            {totalPages > 5 && (
              <>
                <span className="text-gray-400">...</span>
                <Button 
                  variant="ghost" 
                  size="sm" 
                  className="w-8 h-8 p-0"
                  onClick={() => setCurrentPage(totalPages)}
                >
                  {totalPages}
                </Button>
              </>
            )}
            
            <Button 
              variant="ghost" 
              size="sm" 
              className="w-8 h-8 p-0"
              onClick={() => setCurrentPage(Math.min(totalPages, currentPage + 1))}
              disabled={currentPage >= totalPages}
            >
              <ChevronRight className="w-4 h-4" />
            </Button>
          </div>
          
          <Select value={pageSize.toString()} onValueChange={(value) => {
            setPageSize(parseInt(value))
            setCurrentPage(1)
          }}>
            <SelectTrigger className="w-24">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="10">10条/页</SelectItem>
              <SelectItem value="20">20条/页</SelectItem>
              <SelectItem value="50">50条/页</SelectItem>
              <SelectItem value="100">100条/页</SelectItem>
            </SelectContent>
          </Select>
          
          <span className="text-sm text-gray-600">跳至</span>
          <Input 
            className="w-16 h-8" 
            value={jumpPage}
            onChange={(e) => setJumpPage(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') {
                handleJumpToPage()
              }
            }}
          />
          <span className="text-sm text-gray-600">页</span>
          <Button 
            variant="ghost" 
            size="sm"
            onClick={handleJumpToPage}
            disabled={!jumpPage}
          >
            跳转
          </Button>
        </div>
      </main>
    </ProtectedLayout>
  )
} 