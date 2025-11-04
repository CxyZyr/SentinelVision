"use client"

import { useState, useEffect } from "react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Slider } from "@/components/ui/slider"
import { ChevronLeft, Loader2 } from "lucide-react"
import { useToast } from "@/hooks/use-toast"
import { CameraAPI, getAlgorithmDisplayName } from "@/lib/api"
import { Label } from "@/components/ui/label"
import React from "react"

interface RealAlgorithmConfigPanelProps {
  cameraId: string
  algorithmId: string
  onClose: () => void
}

interface TimeRange {
  start: number
  end: number
}

interface AlgorithmParams {
  sensitivity: number
  cooldown_time: number
  schedule: boolean[][]  // 修改为二维数组格式
}

interface AlgorithmResponse {
  success: boolean
  message?: string
  data: {
    algorithm_name: string
    camera_name: string
    runtime_params: {
      sensitivity: number
      cooldown_time: number
      active_schedule: { [key: string]: TimeRange }
    }
    default_params: {
      sensitivity: number
      cooldown_time: number
      active_schedule: { [key: string]: TimeRange }
    }
  }
}

const daysOfWeek = [
  { key: "monday", label: "周一" },
  { key: "tuesday", label: "周二" },
  { key: "wednesday", label: "周三" },
  { key: "thursday", label: "周四" },
  { key: "friday", label: "周五" },
  { key: "saturday", label: "周六" },
  { key: "sunday", label: "周日" }
]

export default function RealAlgorithmConfigPanelComponent({
  cameraId,
  algorithmId,
  onClose,
}: RealAlgorithmConfigPanelProps) {
  const { toast } = useToast()
  
  // 状态管理
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [algorithmName, setAlgorithmName] = useState("")
  const [cameraName, setCameraName] = useState("")
  const [currentParams, setCurrentParams] = useState<AlgorithmParams>({
    sensitivity: 0.3,
    cooldown_time: 30,
    schedule: Array(7).fill(null).map(() => Array(24).fill(false))
  })
  const [defaultParams, setDefaultParams] = useState<AlgorithmParams>({
    sensitivity: 0.3,
    cooldown_time: 30,
    schedule: Array(7).fill(null).map(() => Array(24).fill(false))
  })
  const [selectedDay, setSelectedDay] = useState(0)

  // 加载算法参数
  useEffect(() => {
    loadAlgorithmParams()
  }, [cameraId, algorithmId])

  const loadAlgorithmParams = async () => {
    try {
      setLoading(true)
      const response = await CameraAPI.getAlgorithmParams(cameraId, algorithmId) as AlgorithmResponse
      
      if (response.success) {
        const data = response.data
        setAlgorithmName(data.algorithm_name)
        setCameraName(data.camera_name)
        
        // 将后端的时间点数组格式转换为格子格式
        const schedule = Array(7).fill(null).map(() => Array(24).fill(false))
        Object.entries(data.runtime_params.active_schedule).forEach(([day, timePoints]) => {
          const dayIndex = daysOfWeek.findIndex(d => d.key === day)
          if (dayIndex !== -1) {
            if (Array.isArray(timePoints)) {
              // 新格式：时间点数组 [0, 8, 18]
              timePoints.forEach((hour: number) => {
                if (hour >= 0 && hour < 24) {
                  schedule[dayIndex][hour] = true
                }
              })
            } else if (timePoints && typeof timePoints === 'object' && 'start' in timePoints && 'end' in timePoints) {
              // 旧格式兼容：连续时间段 {start: 0, end: 23}
              for (let hour = timePoints.start; hour <= timePoints.end; hour++) {
                if (hour >= 0 && hour < 24) {
                  schedule[dayIndex][hour] = true
                }
              }
            }
          }
        })
        
        setCurrentParams({
          ...data.runtime_params,
          schedule
        })
        
        // 同样转换默认参数
        const defaultSchedule = Array(7).fill(null).map(() => Array(24).fill(false))
        Object.entries(data.default_params.active_schedule).forEach(([day, timePoints]) => {
          const dayIndex = daysOfWeek.findIndex(d => d.key === day)
          if (dayIndex !== -1) {
            if (Array.isArray(timePoints)) {
              // 新格式：时间点数组
              timePoints.forEach((hour: number) => {
                if (hour >= 0 && hour < 24) {
                  defaultSchedule[dayIndex][hour] = true
                }
              })
            } else if (timePoints && typeof timePoints === 'object' && 'start' in timePoints && 'end' in timePoints) {
              // 旧格式兼容
              for (let hour = timePoints.start; hour <= timePoints.end; hour++) {
                if (hour >= 0 && hour < 24) {
                  defaultSchedule[dayIndex][hour] = true
                }
              }
            }
          }
        })
        
        setDefaultParams({
          ...data.default_params,
          schedule: defaultSchedule
        })
      } else {
        toast({
          title: "加载失败",
          description: response.message,
          variant: "destructive",
        })
      }
    } catch (error) {
      console.error('加载算法参数失败:', error)
      toast({
        title: "加载失败",
        description: "无法连接到服务器",
        variant: "destructive",
      })
    } finally {
      setLoading(false)
    }
  }

  const updateParam = (key: keyof AlgorithmParams, value: any) => {
    setCurrentParams(prev => ({
      ...prev,
      [key]: value
    }))
  }

  const toggleSchedule = (dayIndex: number, hourIndex: number) => {
    setCurrentParams(prev => {
      const newSchedule = prev.schedule.map((day, i) =>
        i === dayIndex ? day.map((hour, j) => 
          j === hourIndex ? !hour : hour
        ) : day
      )
      return {
        ...prev,
        schedule: newSchedule
      }
    })
  }

  const handleSave = async () => {
    try {
      setSaving(true)
      
      // 将格子格式转换为后端的时间点数组格式
      const active_schedule: {[key: string]: number[]} = {}
      
      currentParams.schedule.forEach((day, dayIndex) => {
        const activeHours: number[] = []
        
        // 收集所有选中的小时点
        day.forEach((isActive, hour) => {
          if (isActive) {
            activeHours.push(hour)
          }
        })
        
        // 如果有选中的时间点，添加到配置中
        if (activeHours.length > 0) {
          active_schedule[daysOfWeek[dayIndex].key] = activeHours
        }
      })
      
      // 只发送后端需要的参数，不包含前端特有的schedule数组
      const paramsToSend = {
        sensitivity: currentParams.sensitivity,
        cooldown_time: currentParams.cooldown_time,
        active_schedule
      }
      
      console.log('🔧 发送参数到后端:', paramsToSend)
      
      const response = await CameraAPI.updateAlgorithmParams(cameraId, algorithmId, paramsToSend)
      
      if (response.success) {
        toast({
          title: "保存成功",
          description: "算法参数已更新",
        })
        onClose()
      } else {
        toast({
          title: "保存失败",
          description: response.message,
          variant: "destructive",
        })
      }
    } catch (error) {
      console.error('保存算法参数失败:', error)
      toast({
        title: "保存失败",
        description: "无法连接到服务器",
        variant: "destructive",
      })
    } finally {
      setSaving(false)
    }
  }

  const handleReset = async () => {
    try {
      setSaving(true)
      
      const response = await CameraAPI.resetAlgorithmParams(cameraId, algorithmId)
      
      if (response.success) {
        // 重新加载参数以获取最新的原始默认值
        await loadAlgorithmParams()
        toast({
          title: "重置成功",
          description: "参数已恢复为原始默认值",
        })
      } else {
        toast({
          title: "重置失败",
          description: response.message,
          variant: "destructive",
        })
      }
    } catch (error) {
      console.error('重置算法参数失败:', error)
      toast({
        title: "重置失败",
        description: "无法连接到服务器",
        variant: "destructive",
      })
    } finally {
      setSaving(false)
    }
  }

  const handleSensitivityChange = async (value: number[]) => {
    const newSensitivity = value[0] / 100
    updateParam('sensitivity', newSensitivity)
    
    // 自动保存敏感度参数
    try {
      const paramsToSend = {
        sensitivity: newSensitivity,
        cooldown_time: currentParams.cooldown_time,
        active_schedule: await getCurrentActiveSchedule()
      }
      
      console.log('🔧 自动保存敏感度参数:', paramsToSend)
      
      const response = await CameraAPI.updateAlgorithmParams(cameraId, algorithmId, paramsToSend)
      
      if (!response.success) {
        console.error('敏感度自动保存失败:', response.message)
      } else {
        console.log('✅ 敏感度参数自动保存成功')
      }
    } catch (error) {
      console.error('敏感度自动保存异常:', error)
    }
  }

  const handleCooldownTimeChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const inputValue = e.target.value
    
    // 允许空值输入
    if (inputValue === '') {
      updateParam('cooldown_time', 0)
      return
    }
    
    // 解析数字值
    const newCooldownTime = Number(inputValue)
    
    // 验证范围，但允许用户输入过程中的临时值
    if (!isNaN(newCooldownTime) && newCooldownTime >= 0) {
      updateParam('cooldown_time', Math.min(Math.max(newCooldownTime, 0), 3600))
      
      // 自动保存冷却时间参数（仅当值有效时）
      if (newCooldownTime > 0) {
        try {
          const paramsToSend = {
            sensitivity: currentParams.sensitivity,
            cooldown_time: newCooldownTime,
            active_schedule: await getCurrentActiveSchedule()
          }
          
          console.log('🔧 自动保存冷却时间参数:', paramsToSend)
          
          const response = await CameraAPI.updateAlgorithmParams(cameraId, algorithmId, paramsToSend)
          
          if (!response.success) {
            console.error('冷却时间自动保存失败:', response.message)
          } else {
            console.log('✅ 冷却时间参数自动保存成功')
          }
        } catch (error) {
          console.error('冷却时间自动保存异常:', error)
        }
      }
    }
  }

  // 获取当前时间段配置的辅助函数
  const getCurrentActiveSchedule = async () => {
    const active_schedule: {[key: string]: number[]} = {}
    
    currentParams.schedule.forEach((day, dayIndex) => {
      const activeHours: number[] = []
      
      // 收集所有选中的小时点
      day.forEach((isActive, hour) => {
        if (isActive) {
          activeHours.push(hour)
        }
      })
      
      // 如果有选中的时间点，添加到配置中
      if (activeHours.length > 0) {
        active_schedule[daysOfWeek[dayIndex].key] = activeHours
      }
    })
    
    return active_schedule
  }

  const handleScheduleClick = async (dayIndex: number, hourIndex: number) => {
    // 先更新本地状态
    const newSchedule = currentParams.schedule.map((day, i) =>
      i === dayIndex ? day.map((hour, j) => 
        j === hourIndex ? !hour : hour
      ) : day
    )
    
    const newParams = {
      ...currentParams,
      schedule: newSchedule
    }
    
    setCurrentParams(newParams)
    
    // 自动保存到后端
    try {
      // 将格子格式转换为后端的时间点数组格式
      const active_schedule: {[key: string]: number[]} = {}
      
      newSchedule.forEach((day, dayIdx) => {
        const activeHours: number[] = []
        
        // 收集所有选中的小时点
        day.forEach((isActive, hour) => {
          if (isActive) {
            activeHours.push(hour)
          }
        })
        
        // 如果有选中的时间点，添加到配置中
        if (activeHours.length > 0) {
          active_schedule[daysOfWeek[dayIdx].key] = activeHours
        }
      })
      
      // 只发送后端需要的参数
      const paramsToSend = {
        sensitivity: newParams.sensitivity,
        cooldown_time: newParams.cooldown_time,
        active_schedule
      }
      
      console.log('🔧 自动保存时间段参数:', paramsToSend)
      
      const response = await CameraAPI.updateAlgorithmParams(cameraId, algorithmId, paramsToSend)
      
      if (!response.success) {
        console.error('自动保存失败:', response.message)
        toast({
          title: "自动保存失败",
          description: response.message,
          variant: "destructive",
        })
      } else {
        console.log('✅ 时间段参数自动保存成功')
      }
    } catch (error) {
      console.error('自动保存异常:', error)
    }
  }

  const handleResetToOriginal = async () => {
    try {
      setSaving(true)
      
      const response = await CameraAPI.resetAlgorithmParams(cameraId, algorithmId)
      
      if (response.success) {
        // 重新加载参数以获取最新的原始默认值
        await loadAlgorithmParams()
        toast({
          title: "重置成功",
          description: "参数已恢复为原始默认值",
        })
      } else {
        toast({
          title: "重置失败",
          description: response.message,
          variant: "destructive",
        })
      }
    } catch (error) {
      console.error('重置算法参数失败:', error)
      toast({
        title: "重置失败",
        description: "无法连接到服务器",
        variant: "destructive",
      })
    } finally {
      setSaving(false)
    }
  }

  const handleSaveParams = async () => {
    try {
      setSaving(true)
      
      // 将格子格式转换为后端的时间点数组格式
      const active_schedule: {[key: string]: number[]} = {}
      
      currentParams.schedule.forEach((day, dayIndex) => {
        const activeHours: number[] = []
        
        // 收集所有选中的小时点
        day.forEach((isActive, hour) => {
          if (isActive) {
            activeHours.push(hour)
          }
        })
        
        // 如果有选中的时间点，添加到配置中
        if (activeHours.length > 0) {
          active_schedule[daysOfWeek[dayIndex].key] = activeHours
        }
      })
      
      // 只发送后端需要的参数，不包含前端特有的schedule数组
      const paramsToSend = {
        sensitivity: currentParams.sensitivity,
        cooldown_time: currentParams.cooldown_time,
        active_schedule
      }
      
      console.log('🔧 发送参数到后端:', paramsToSend)
      
      const response = await CameraAPI.updateAlgorithmParams(cameraId, algorithmId, paramsToSend)
      
      if (response.success) {
        toast({
          title: "保存成功",
          description: "算法参数已更新",
        })
        // 重新加载参数以获取最新状态
        await loadAlgorithmParams()
      } else {
        toast({
          title: "保存失败",
          description: response.message,
          variant: "destructive",
        })
      }
    } catch (error) {
      console.error('保存算法参数失败:', error)
      toast({
        title: "保存失败",
        description: "无法连接到服务器",
        variant: "destructive",
      })
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return (
      <div className="h-full p-6 flex items-center justify-center">
        <div className="flex items-center gap-2">
          <Loader2 className="w-4 h-4 animate-spin" />
          <span>加载中...</span>
        </div>
      </div>
    )
  }

  return (
    <div className="h-full p-6 bg-gray-50">
      {/* Header */}
      <div className="flex items-center gap-2 mb-6">
        <Button variant="ghost" size="sm" className="h-6 w-6 p-0" onClick={onClose}>
          <ChevronLeft className="w-4 h-4 text-gray-400" />
        </Button>
        <span className="text-gray-400">返回</span>
      </div>

      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-800 mb-2">{algorithmName}</h1>
        <p className="text-gray-600">配置 {cameraName} 的算法参数</p>
      </div>

      {/* Configuration Panel */}
      <div className="bg-white rounded-lg p-6 mb-8">
        <div className="space-y-6">
          {/* 算法灵敏度设置 */}
          <div className="space-y-2">
            <Label>算法灵敏度</Label>
            <Slider
              value={[currentParams.sensitivity * 100]}
              onValueChange={handleSensitivityChange}
              max={100}
              step={1}
              className="w-full"
            />
            <div className="text-right text-sm text-muted-foreground">
              {Math.round(currentParams.sensitivity * 100)}%
            </div>
          </div>

          {/* 冷却时间设置 */}
          <div className="space-y-2">
            <Label>报警冷却时间（秒）</Label>
            <Input
              type="number"
              value={currentParams.cooldown_time}
              onChange={handleCooldownTimeChange}
              placeholder="输入冷却时间（0-3600秒）"
            />
            <div className="text-xs text-gray-500">
              范围：0-3600秒，0表示无冷却时间
            </div>
          </div>

          {/* 时间段设置 */}
          <div className="space-y-2">
            <Label>算法运行时间段</Label>
            
            {/* 时间表格容器 */}
            <div className="border border-gray-300 rounded-lg overflow-hidden">
              {/* 时间段表头 */}
              <div className="grid grid-cols-[80px_repeat(24,1fr)] bg-gray-50">
                <div className="h-8 flex items-center justify-center text-xs font-medium text-gray-700 border-r border-gray-300 border-b border-gray-300">
                  时间
                </div>
                {Array(24).fill(null).map((_, hour) => (
                  <div
                    key={hour}
                    className="h-8 flex items-center justify-center text-xs text-gray-600 font-mono border-r border-gray-200 border-b border-gray-300 last:border-r-0"
                  >
                    {hour.toString().padStart(2, '0')}
                  </div>
                ))}
              </div>

              {/* 时间段网格 */}
              <div className="grid grid-cols-[80px_repeat(24,1fr)]">
                {daysOfWeek.map((day, dayIndex) => (
                  <React.Fragment key={day.key}>
                    <div className="h-8 flex items-center justify-center text-sm text-gray-700 font-medium bg-gray-50 border-r border-gray-300 border-b border-gray-200">
                      {day.label}
                    </div>
                    {Array(24).fill(null).map((_, hour) => (
                      <div
                        key={`${day.key}-${hour}`}
                        className={`h-8 w-full flex items-center justify-center cursor-pointer border-r border-b border-gray-200 last:border-r-0 transition-colors ${
                          currentParams.schedule[dayIndex][hour]
                            ? 'bg-green-500 hover:bg-green-600 text-white'
                            : 'bg-white hover:bg-gray-100'
                        }`}
                        onClick={() => handleScheduleClick(dayIndex, hour)}
                        title={`${day.label} ${hour.toString().padStart(2, '0')}:00-${(hour + 1).toString().padStart(2, '0')}:00`}
                      />
                    ))}
                  </React.Fragment>
                ))}
              </div>
            </div>
            
            <div className="text-xs text-gray-500 mt-2">
              点击方格设置每周每小时是否运行算法
            </div>
          </div>

          {/* 操作按钮 */}
          <div className="flex space-x-2 mt-4">
            <Button
              variant="outline"
              size="sm"
              onClick={handleResetToOriginal}
              disabled={saving}
            >
              恢复默认
            </Button>
            <Button
              size="sm"
              className="bg-blue-600 hover:bg-blue-700 text-white"
              onClick={handleSaveParams}
              disabled={saving}
            >
              {saving ? "保存中..." : "保存配置"}
            </Button>
          </div>
        </div>
      </div>
    </div>
  )
} 