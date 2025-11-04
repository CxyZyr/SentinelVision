"use client"

import { useState, useEffect } from "react"
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Download, ChevronLeft, ChevronRight, Image as ImageIcon } from "lucide-react"
import { Alarm, AlarmAPI, getAlgorithmDisplayName, formatDateTime, getOptimizedImageUrl, getImageSizeForContext, preloadImages } from "@/lib/api"

interface AlarmImageModalProps {
  isOpen: boolean
  onClose: () => void
  alarm: Alarm | null
  allAlarms: Alarm[]
}

export function AlarmImageModal({ isOpen, onClose, alarm, allAlarms }: AlarmImageModalProps) {
  const [currentImageType, setCurrentImageType] = useState<'original' | 'result'>('result')
  const [relatedImages, setRelatedImages] = useState<{ original?: Alarm, result?: Alarm }>({})
  const [loading, setLoading] = useState(false)
  const [imageLoading, setImageLoading] = useState(false)

  // 监听状态变化
  useEffect(() => {
    console.log('Modal: currentImageType 变化为:', currentImageType)
    console.log('Modal: relatedImages 变化为:', relatedImages)
  }, [currentImageType, relatedImages])

  // 预加载相关图像
  useEffect(() => {
    if (relatedImages.original || relatedImages.result) {
      const imageUrls: string[] = []
      
      if (relatedImages.original) {
        imageUrls.push(relatedImages.original.id < 0 
          ? relatedImages.original.file_url 
          : getOptimizedImageUrl(relatedImages.original.id, 'large'))
      }
      if (relatedImages.result) {
        imageUrls.push(relatedImages.result.id < 0 
          ? relatedImages.result.file_url 
          : getOptimizedImageUrl(relatedImages.result.id, 'large'))
      }
      
      // 异步预加载图像
      preloadImages(imageUrls).catch(error => {
        console.warn('图像预加载失败:', error)
      })
    }
  }, [relatedImages])

  // 当alarm变化时，查找相关的原图和结果图
  useEffect(() => {
    if (!alarm) return

    console.log('Modal: 当前alarm:', alarm)
    console.log('Modal: 所有alarms数量:', allAlarms.length)

    // 查找同一个alarm_id的所有图片
    const sameAlarmImages = allAlarms.filter(a => a.alarm_id === alarm.alarm_id)
    const original = sameAlarmImages.find(a => !a.is_result_image)
    const result = sameAlarmImages.find(a => a.is_result_image)

    console.log('Modal: 同一报警ID的图片:', sameAlarmImages)
    console.log('Modal: 原图:', original ? '存在' : '不存在')
    console.log('Modal: 结果图:', result ? '存在' : '不存在')

    setRelatedImages({ original, result })
    
    // 智能选择默认显示的图像类型
    let defaultType: 'original' | 'result'
    if (alarm.is_result_image && result) {
      defaultType = 'result'
    } else if (!alarm.is_result_image && original) {
      defaultType = 'original'
    } else if (result) {
      defaultType = 'result'
    } else if (original) {
      defaultType = 'original'
    } else {
      defaultType = 'result' // fallback
    }
    
    console.log('Modal: 设置默认图像类型为:', defaultType)
    setCurrentImageType(defaultType)
  }, [alarm, allAlarms])

  if (!alarm) return null

  const currentImage = currentImageType === 'original' ? relatedImages.original : relatedImages.result
  const hasOriginal = !!relatedImages.original
  const hasResult = !!relatedImages.result

  const handleDownload = async () => {
    if (!currentImage) return

    setLoading(true)
    try {
      // 使用动态API地址
      const apiBaseUrl = typeof window !== 'undefined' 
        ? `http://${window.location.hostname}:8000` 
        : 'http://localhost:8000'
      const downloadUrl = `${apiBaseUrl}/api/alarms/download-image-by-url?file_url=${encodeURIComponent(currentImage.file_url)}`
      
      // 创建隐藏的下载链接
      const link = document.createElement('a')
      link.href = downloadUrl
      link.target = '_blank'
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
    } catch (error) {
      console.error('下载失败:', error)
    } finally {
      setLoading(false)
    }
  }

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-w-4xl max-h-[90vh] p-0">
        <DialogHeader className="p-4 border-b">
          <div className="flex items-center gap-3">
            <DialogTitle className="text-lg font-semibold">
              {getAlgorithmDisplayName(alarm.algorithm_id)} - 报警详情
            </DialogTitle>
            <Badge variant={currentImageType === 'original' ? 'secondary' : 'default'}>
              {currentImageType === 'original' ? '原图' : '结果图'}
            </Badge>
          </div>
          
          {/* 图像类型切换按钮 */}
          <div className="flex items-center gap-2 mt-3">
            <Button
              variant={currentImageType === 'original' ? 'default' : 'outline'}
              size="sm"
              onClick={() => {
                console.log('Modal: 点击切换到原图')
                console.log('Modal: hasOriginal:', hasOriginal)
                if (hasOriginal) {
                  setCurrentImageType('original')
                }
              }}
              disabled={!hasOriginal}
              className={`flex items-center gap-2 ${!hasOriginal ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer hover:bg-gray-100'}`}
            >
              <ImageIcon className="h-4 w-4" />
              原图 {!hasOriginal && '(不可用)'}
            </Button>
            <Button
              variant={currentImageType === 'result' ? 'default' : 'outline'}
              size="sm"
              onClick={() => {
                console.log('Modal: 点击切换到结果图')
                console.log('Modal: hasResult:', hasResult)
                if (hasResult) {
                  setCurrentImageType('result')
                }
              }}
              disabled={!hasResult}
              className={`flex items-center gap-2 ${!hasResult ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer hover:bg-gray-100'}`}
            >
              <ImageIcon className="h-4 w-4" />
              结果图 {!hasResult && '(不可用)'}
            </Button>
            <div className="flex-1" />
            <Button
              variant="outline"
              size="sm"
              onClick={handleDownload}
              disabled={!currentImage || loading}
              className="flex items-center gap-2"
            >
              <Download className="h-4 w-4" />
              {loading ? '下载中...' : '下载图片'}
            </Button>
          </div>
        </DialogHeader>

        {/* 图像显示区域 - 改为左右布局 */}
        <div className="flex-1 p-4 overflow-auto">
          {currentImage ? (
            <div className="flex gap-4 h-full">
              {/* 左侧：图像显示 */}
              <div className="flex-1 flex items-center justify-center relative">
                {imageLoading && (
                  <div className="absolute inset-0 flex items-center justify-center bg-gray-100 rounded-lg">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
                  </div>
                )}
                <img
                  src={currentImage.file_exists ? (
                    // 如果是实时报警（负数ID），直接使用file_url
                    currentImage.id < 0
                      ? currentImage.file_url
                      : getOptimizedImageUrl(currentImage.id, 'large', 90)
                  ) : '/placeholder.svg'}
                  alt={`${getAlgorithmDisplayName(currentImage.algorithm_id)} - ${currentImageType === 'original' ? '原图' : '结果图'}`}
                  className="max-w-full max-h-[70vh] object-contain rounded-lg shadow-lg transition-opacity duration-300"
                  style={{ opacity: imageLoading ? 0 : 1 }}
                  onLoad={() => setImageLoading(false)}
                  onLoadStart={() => setImageLoading(true)}
                  onError={(e) => {
                    const target = e.target as HTMLImageElement
                    target.src = '/placeholder.svg'
                    setImageLoading(false)
                  }}
                />
              </div>
              
              {/* 右侧：图像信息 */}
              <div className="w-72 flex-shrink-0">
                <div className="p-4 bg-gray-50 rounded-lg h-fit sticky top-0">
                  <h3 className="font-semibold text-gray-800 mb-3">详细信息</h3>
                  <div className="space-y-3 text-sm">
                    <div className="border-b border-gray-200 pb-2">
                      <div className="text-gray-500 text-xs mb-1">摄像头</div>
                      <div className="font-medium text-gray-800">{currentImage.camera_name}</div>
                    </div>
                    <div className="border-b border-gray-200 pb-2">
                      <div className="text-gray-500 text-xs mb-1">检测算法</div>
                      <div className="font-medium text-gray-800">{getAlgorithmDisplayName(currentImage.algorithm_id)}</div>
                    </div>
                    <div className="border-b border-gray-200 pb-2">
                      <div className="text-gray-500 text-xs mb-1">报警时间</div>
                      <div className="font-medium text-gray-800">{formatDateTime(currentImage.alarm_time || currentImage.created_at)}</div>
                    </div>
                    <div className="border-b border-gray-200 pb-2">
                      <div className="text-gray-500 text-xs mb-1">图像类型</div>
                      <div className="font-medium text-gray-800">
                        <Badge variant={currentImageType === 'original' ? 'secondary' : 'default'}>
                          {currentImageType === 'original' ? '原图' : '结果图'}
                        </Badge>
                      </div>
                    </div>
                    <div className="border-b border-gray-200 pb-2">
                      <div className="text-gray-500 text-xs mb-1">文件大小</div>
                      <div className="font-medium text-gray-800">{(currentImage.file_size / 1024).toFixed(1)} KB</div>
                    </div>
                    <div>
                      <div className="text-gray-500 text-xs mb-1">报警ID</div>
                      <div className="font-mono text-xs text-gray-600 break-all">{currentImage.alarm_id}</div>
                    </div>
                  </div>
                  
                  {/* 切换提示 */}
                  <div className="mt-4 p-3 bg-blue-50 rounded-lg">
                    <div className="text-xs text-blue-600 mb-2">可用图像类型：</div>
                    <div className="flex gap-2">
                      {hasOriginal && (
                        <span className="text-xs px-2 py-1 bg-white rounded border text-gray-600">原图</span>
                      )}
                      {hasResult && (
                        <span className="text-xs px-2 py-1 bg-white rounded border text-gray-600">结果图</span>
                      )}
                    </div>
                    {(!hasOriginal || !hasResult) && (
                      <div className="text-xs text-gray-500 mt-1">
                        {!hasOriginal && '原图不可用'} {!hasResult && '结果图不可用'}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div className="flex items-center justify-center h-64 text-gray-500">
              <div className="text-center">
                <ImageIcon className="h-12 w-12 mx-auto mb-2 text-gray-300" />
                <div>该类型图像不存在</div>
              </div>
            </div>
          )}
        </div>
      </DialogContent>
    </Dialog>
  )
}