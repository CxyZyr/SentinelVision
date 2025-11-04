"use client"

import { useState, useEffect, useMemo } from "react"
import { ProtectedLayout } from "@/components/protected-layout"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogDescription } from "@/components/ui/dialog"
import { Badge } from "@/components/ui/badge"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Textarea } from "@/components/ui/textarea"
import { Search, Plus, Settings, Edit, Trash2, Upload, RotateCcw, ChevronLeft, ChevronRight } from "lucide-react"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Slider } from "@/components/ui/slider"
import { Switch } from "@/components/ui/switch"
import { toast } from "sonner"
import { AlgorithmAPI, Algorithm, AlgorithmDetail, AlgorithmParam } from "@/lib/api"

export default function AlgorithmsPage() {
  // 状态管理
  const [algorithms, setAlgorithms] = useState<Algorithm[]>([])
  const [loading, setLoading] = useState(true)
  const [searchTerm, setSearchTerm] = useState("")
  
  // 对话框状态
  const [editDialogOpen, setEditDialogOpen] = useState(false)
  const [addDialogOpen, setAddDialogOpen] = useState(false)
  const [paramsDialogOpen, setParamsDialogOpen] = useState(false)
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false)
  
  // 选中的算法
  const [selectedAlgorithm, setSelectedAlgorithm] = useState<Algorithm | null>(null)
  const [selectedAlgorithmParams, setSelectedAlgorithmParams] = useState<AlgorithmParam[]>([])
  const [paramsLoading, setParamsLoading] = useState(false)
  
  // 表单数据
  const [editForm, setEditForm] = useState({
    name: "",
    description: "",
    version: ""
  })
  
  const [addForm, setAddForm] = useState({
    name: "",
    description: "",
    version: "",
    file: null as File | null
  })
  
  // 参数修改状态
  const [modifiedParams, setModifiedParams] = useState<Record<string, any>>({})
  const [originalParams, setOriginalParams] = useState<Record<string, any>>({})

  // 分页状态
  const [currentPage, setCurrentPage] = useState(1)
  const [pageSize] = useState(10)
  const [totalPages, setTotalPages] = useState(1)

  // 添加确认对话框状态
  const [confirmDialogOpen, setConfirmDialogOpen] = useState(false)
  const [algorithmToToggle, setAlgorithmToToggle] = useState<{algorithm: Algorithm, newStatus: boolean} | null>(null)

  // 获取算法列表
  const fetchAlgorithms = async () => {
    try {
      setLoading(true)
      const response = await AlgorithmAPI.getAlgorithmsList()
      if (response.success) {
        setAlgorithms(response.data)
      } else {
        toast.error(`获取算法列表失败: ${response.message}`)
      }
    } catch (error) {
      toast.error('获取算法列表失败')
    } finally {
      setLoading(false)
    }
  }

  // 获取算法参数
  const fetchAlgorithmParams = async (algorithmId: string) => {
    try {
      setParamsLoading(true)
      const response = await AlgorithmAPI.getAlgorithmCurrentParams(algorithmId)
      if (response.success) {
        setSelectedAlgorithmParams(response.data)
        const currentParams = response.data.reduce((acc: Record<string, any>, param: AlgorithmParam) => ({
          ...acc,
          [param.param_name]: param.param_value
        }), {})
        setOriginalParams(currentParams)
        setModifiedParams(currentParams)
      } else {
        toast.error(`获取算法参数失败: ${response.message}`)
      }
    } catch (error) {
      toast.error('获取算法参数失败')
    } finally {
      setParamsLoading(false)
    }
  }

  // 保存参数配置
  const handleSaveParams = async () => {
    if (!selectedAlgorithm) return
    
    try {
      const response = await AlgorithmAPI.updateAlgorithmCurrentParams(
        selectedAlgorithm.id, 
        modifiedParams
      )
      if (response.success) {
        toast.success('算法参数保存成功')
        setOriginalParams(modifiedParams)
        setParamsDialogOpen(false)
        fetchAlgorithms() // 刷新列表
      } else {
        toast.error(`保存参数失败: ${response.message}`)
      }
    } catch (error) {
      toast.error('保存参数失败')
    }
  }

  // 恢复默认参数
  const handleResetToDefault = async () => {
    if (!selectedAlgorithm) return
    
    try {
      const response = await AlgorithmAPI.resetAlgorithmToDefault(selectedAlgorithm.id)
      if (response.success) {
        toast.success('参数已恢复为默认值')
        // 重新获取参数
        await fetchAlgorithmParams(selectedAlgorithm.id)
      } else {
        toast.error(`恢复默认失败: ${response.message}`)
      }
    } catch (error) {
      toast.error('恢复默认失败')
    }
  }

  // 修改状态切换处理函数
  const handleToggleAlgorithmStatus = async (algorithm: Algorithm, newStatus: boolean) => {
    // 如果是要禁用算法，先检查是否有摄像头在使用
    if (!newStatus) {
      try {
        const response = await AlgorithmAPI.getAlgorithmUsage(algorithm.id)
        if (response.success && response.data.in_use) {
          // 如果有摄像头在使用，显示确认对话框
          setAlgorithmToToggle({ algorithm, newStatus })
          setConfirmDialogOpen(true)
          return
        }
      } catch (error) {
        console.error('检查算法使用情况失败:', error)
        toast.error('检查算法使用情况失败')
        return
      }
    }

    // 直接切换状态
    await toggleAlgorithmStatus(algorithm, newStatus)
  }

  // 实际执行状态切换
  const toggleAlgorithmStatus = async (algorithm: Algorithm, newStatus: boolean) => {
    try {
      const response = await AlgorithmAPI.toggleAlgorithmStatus(algorithm.id, newStatus)
      if (response.success) {
        setAlgorithms(prevAlgorithms =>
          prevAlgorithms.map(a =>
            a.id === algorithm.id ? { ...a, status: newStatus } : a
          )
        )
        toast.success(newStatus ? '算法已启用' : '算法已禁用')
      } else {
        toast.error(response.message || '操作失败')
      }
    } catch (error) {
      console.error('更新算法状态失败:', error)
      toast.error('更新算法状态失败')
    }
  }

  // 确认对话框处理函数
  const handleConfirmDisable = async () => {
    if (algorithmToToggle) {
      await toggleAlgorithmStatus(algorithmToToggle.algorithm, algorithmToToggle.newStatus)
      setConfirmDialogOpen(false)
      setAlgorithmToToggle(null)
    }
  }

  // 编辑算法信息
  const handleEditAlgorithm = async () => {
    if (!selectedAlgorithm) return
    
    try {
      const response = await AlgorithmAPI.updateAlgorithm(selectedAlgorithm.id, editForm)
      if (response.success) {
        toast.success('算法信息更新成功')
        setEditDialogOpen(false)
        fetchAlgorithms()
        resetEditForm()
      } else {
        toast.error(`更新失败: ${response.message}`)
      }
    } catch (error) {
      toast.error('更新失败')
    }
  }

  // 删除算法
  const handleDeleteAlgorithm = async () => {
    if (!selectedAlgorithm) return
    
    try {
      const response = await AlgorithmAPI.deleteAlgorithm(selectedAlgorithm.id)
      if (response.success) {
        toast.success('算法删除成功')
        setDeleteDialogOpen(false)
        fetchAlgorithms()
        setSelectedAlgorithm(null)
      } else {
        toast.error(`删除失败: ${response.message}`)
      }
    } catch (error) {
      toast.error('删除失败')
    }
  }

  // 添加算法
  const handleAddAlgorithm = async () => {
    if (!addForm.file) {
      toast.error('请选择算法文件')
      return
    }
    
    try {
      const formData = new FormData()
      formData.append('file', addForm.file)
      formData.append('name', addForm.name)
      formData.append('description', addForm.description)
      formData.append('version', addForm.version)
      
      const response = await AlgorithmAPI.addAlgorithm(formData)
      if (response.success) {
        toast.success('算法添加成功')
        setAddDialogOpen(false)
        fetchAlgorithms()
        resetAddForm()
      } else {
        toast.error(`添加失败: ${response.message}`)
      }
    } catch (error) {
      toast.error('添加失败')
    }
  }

  // 重置表单
  const resetEditForm = () => {
    setEditForm({ name: "", description: "", version: "" })
  }

  const resetAddForm = () => {
    setAddForm({ name: "", description: "", version: "", file: null })
  }

  // 打开编辑对话框
  const openEditDialog = (algorithm: Algorithm) => {
    setSelectedAlgorithm(algorithm)
    setEditForm({
      name: algorithm.name,
      description: algorithm.description,
      version: algorithm.version
    })
    setEditDialogOpen(true)
  }

  // 打开参数对话框
  const openParamsDialog = (algorithm: Algorithm) => {
    setSelectedAlgorithm(algorithm)
    setParamsDialogOpen(true)
    fetchAlgorithmParams(algorithm.id)
  }

  // 打开删除对话框
  const openDeleteDialog = (algorithm: Algorithm) => {
    setSelectedAlgorithm(algorithm)
    setDeleteDialogOpen(true)
  }

  // 只渲染关键参数（与主界面配置面板一致）
  const renderKeyParametersOnly = () => {
    // 筛选出三个关键参数
    const keyParamNames = ['sensitivity', 'cooldown_time', 'active_schedule']
    const keyParams = selectedAlgorithmParams.filter(param => 
      keyParamNames.includes(param.param_name)
    )

    const daysOfWeek = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
    const daysMapping = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']

    return keyParams.map((param) => {
      const value = modifiedParams[param.param_name]

      if (param.param_name === 'sensitivity') {
        // 算法灵敏度（滑块）
        const sensitivity = parseFloat(value || param.default_value || '0.3') * 100
        return (
          <div key={param.param_name}>
            <label className="block text-sm font-medium mb-4">
              算法灵敏度（%）
            </label>
            <div className="px-3 relative">
              <Slider
                value={[sensitivity]}
                onValueChange={(value: number[]) => setModifiedParams(prev => ({
                  ...prev,
                  [param.param_name]: value[0] / 100
                }))}
                max={100}
                step={1}
                className="w-full"
              />
              <div className="flex justify-between text-sm text-gray-500 mt-1">
                <span>0%</span>
                <span className="bg-blue-100 text-blue-800 px-2 py-1 rounded text-xs">{Math.round(sensitivity)}%</span>
                <span>100%</span>
              </div>
            </div>
            <p className="text-xs text-muted-foreground mt-2">
              {param.param_description}
            </p>
          </div>
        )
      } else if (param.param_name === 'cooldown_time') {
        // 报警冷却时间
        return (
          <div key={param.param_name}>
            <label className="block text-sm font-medium mb-2">报警冷却时间（秒）</label>
            <div className="max-w-md">
              <Input
                type="number"
                value={value || param.default_value}
                onChange={(e) => setModifiedParams(prev => ({
                  ...prev,
                  [param.param_name]: parseInt(e.target.value) || 0
                }))}
                min={param.min_value}
                max={param.max_value}
              />
            </div>
            <p className="text-xs text-muted-foreground mt-2">
              {param.param_description}
            </p>
          </div>
        )
      } else if (param.param_name === 'active_schedule') {
        // 算法运行时间段（横向布局）
        let scheduleData
        try {
          scheduleData = typeof value === 'object' ? value : 
                        typeof value === 'string' ? JSON.parse(value) : 
                        JSON.parse(param.default_value || '{}')
        } catch {
          scheduleData = {}
        }

        // 转换为小时级别的布尔值数组
        const hourlySchedule: Record<string, boolean[]> = {}
        daysMapping.forEach(day => {
          hourlySchedule[day] = new Array(24).fill(false)
          const dayData = scheduleData[day]
          if (dayData) {
            if (Array.isArray(dayData)) {
              // 新格式：时间点数组 [0, 8, 18]
              dayData.forEach((hour: number) => {
                if (hour >= 0 && hour < 24) {
                  hourlySchedule[day][hour] = true
                }
              })
            } else if (dayData.start !== undefined && dayData.end !== undefined) {
              // 旧格式：连续时间段 {start: 0, end: 23}
              if (dayData.start !== 0 || dayData.end !== 0) {
                for (let hour = dayData.start; hour <= dayData.end; hour++) {
                  if (hour >= 0 && hour < 24) {
                    hourlySchedule[day][hour] = true
                  }
                }
              }
            }
          }
        })

        const toggleSchedule = (dayKey: string, hourIndex: number) => {
          const newHourlySchedule = { ...hourlySchedule }
          newHourlySchedule[dayKey][hourIndex] = !newHourlySchedule[dayKey][hourIndex]
          
          // 转换为时间点数组格式
          const newScheduleData: Record<string, any> = {}
          daysMapping.forEach(day => {
            const activeHours = newHourlySchedule[day]
              .map((active, hour) => active ? hour : -1)
              .filter(hour => hour !== -1)
            
            if (activeHours.length > 0) {
              newScheduleData[day] = activeHours
            }
          })

          setModifiedParams(prev => ({
            ...prev,
            [param.param_name]: newScheduleData
          }))
        }

        return (
          <div key={param.param_name}>
            <label className="block text-sm font-medium mb-4">算法运行时间段</label>
            <div className="border border-gray-200 rounded-lg overflow-hidden inline-block bg-white">
              {/* 时间表头 - x轴（横向显示时间） */}
              <div className="grid grid-cols-[80px_repeat(24,32px)] gap-0 bg-gray-50">
                <div className="h-8 border-r border-gray-200 border-b border-gray-200 flex items-center justify-center text-xs font-medium text-gray-600">
                  时间
                </div>
                {Array.from({ length: 24 }, (_, hourIndex) => (
                  <div
                    key={hourIndex}
                    className="h-8 border-r border-gray-200 border-b border-gray-200 last:border-r-0 flex items-center justify-center text-xs text-gray-600"
                  >
                    {hourIndex.toString().padStart(2, '0')}
                  </div>
                ))}
              </div>

              {/* 星期格子 - y轴（纵向为星期，横向为时间） */}
              {daysMapping.map((dayKey, dayIndex) => (
                <div key={dayKey} className="grid grid-cols-[80px_repeat(24,32px)] gap-0 border-b border-gray-200 last:border-b-0">
                  <div className="h-8 bg-gray-50 border-r border-gray-200 flex items-center justify-center text-xs font-medium text-gray-600">
                    {daysOfWeek[dayIndex]}
                  </div>
                  {Array.from({ length: 24 }, (_, hourIndex) => (
                    <div
                      key={`${dayKey}-${hourIndex}`}
                      className="relative border-r border-gray-200 last:border-r-0"
                      style={{ height: "32px", width: "32px" }}
                    >
                      <button
                        className={`absolute inset-0 w-full h-full block transition-colors border-0 outline-none ${
                          hourlySchedule[dayKey][hourIndex] 
                            ? "bg-green-500 hover:bg-green-600" 
                            : "bg-white hover:bg-gray-100"
                        }`}
                        style={{ margin: 0, padding: 0, borderRadius: 0 }}
                        onClick={() => toggleSchedule(dayKey, hourIndex)}
                        title={`${daysOfWeek[dayIndex]} ${hourIndex.toString().padStart(2, '0')}:00-${(hourIndex + 1).toString().padStart(2, '0')}:00`}
                      />
                    </div>
                  ))}
                </div>
              ))}
            </div>
            <p className="text-sm text-gray-500 mt-2">点击方格设置每周每小时是否运行算法</p>
          </div>
        )
      }

      return null
    }).filter(Boolean)
  }

  // 渲染参数输入框
  const renderParamInput = (param: AlgorithmParam) => {
    const value = modifiedParams[param.param_name]
    
    switch (param.param_type) {
      case 'INTEGER':
        return (
          <Input
            type="number"
            value={value || param.default_value}
            onChange={(e) => {
              const inputValue = e.target.value
              
              // 允许空值输入
              if (inputValue === '') {
                setModifiedParams(prev => ({
                  ...prev,
                  [param.param_name]: 0
                }))
                return
              }
              
              // 解析数字值
              const numValue = parseInt(inputValue)
              
              // 验证范围，但允许用户输入过程中的临时值
              if (!isNaN(numValue)) {
                const minVal = param.min_value || 0
                const maxVal = param.max_value || Number.MAX_SAFE_INTEGER
                const finalValue = Math.min(Math.max(numValue, minVal), maxVal)
                
                setModifiedParams(prev => ({
                  ...prev,
                  [param.param_name]: finalValue
                }))
              }
            }}
            placeholder={`输入范围：${param.min_value || 0}-${param.max_value || '无限制'}`}
          />
        )
      
      case 'FLOAT':
        return (
          <Input
            type="number"
            step="0.1"
            value={value || param.default_value}
            onChange={(e) => {
              const inputValue = e.target.value
              
              // 允许空值输入
              if (inputValue === '') {
                setModifiedParams(prev => ({
                  ...prev,
                  [param.param_name]: 0
                }))
                return
              }
              
              // 解析数字值
              const numValue = parseFloat(inputValue)
              
              // 验证范围，但允许用户输入过程中的临时值
              if (!isNaN(numValue)) {
                const minVal = param.min_value || 0
                const maxVal = param.max_value || Number.MAX_SAFE_INTEGER
                const finalValue = Math.min(Math.max(numValue, minVal), maxVal)
                
                setModifiedParams(prev => ({
                  ...prev,
                  [param.param_name]: finalValue
                }))
              }
            }}
            placeholder={`输入范围：${param.min_value || 0}-${param.max_value || '无限制'}`}
          />
        )
      
      case 'SELECT':
        return (
          <Select
            value={value || param.default_value}
            onValueChange={(newValue) => setModifiedParams(prev => ({
              ...prev,
              [param.param_name]: newValue
            }))}
          >
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {param.select_options?.map((option) => (
                <SelectItem key={option} value={option}>
                  {option}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        )
      
      case 'JSON':
        return (
          <Textarea
            value={typeof value === 'object' ? JSON.stringify(value, null, 2) : value || param.default_value}
            onChange={(e) => {
              try {
                const parsed = JSON.parse(e.target.value)
                setModifiedParams(prev => ({
                  ...prev,
                  [param.param_name]: parsed
                }))
              } catch {
                setModifiedParams(prev => ({
                  ...prev,
                  [param.param_name]: e.target.value
                }))
              }
            }}
            placeholder="JSON格式"
            rows={4}
          />
        )
      
      default:
        return (
          <Input
            value={value || param.default_value}
            onChange={(e) => setModifiedParams(prev => ({
              ...prev,
              [param.param_name]: e.target.value
            }))}
          />
        )
    }
  }

  // 筛选算法
  const filteredAlgorithms = algorithms.filter(algorithm =>
    algorithm.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    algorithm.description.toLowerCase().includes(searchTerm.toLowerCase())
  )

  // 计算当前页的数据
  const paginatedAlgorithms = useMemo(() => {
    const startIndex = (currentPage - 1) * pageSize
    const endIndex = startIndex + pageSize
    return filteredAlgorithms.slice(startIndex, endIndex)
  }, [filteredAlgorithms, currentPage, pageSize])

  // 更新总页数
  useEffect(() => {
    setTotalPages(Math.ceil(filteredAlgorithms.length / pageSize))
  }, [filteredAlgorithms, pageSize])

  // 搜索词改变时重置到第一页
  useEffect(() => {
    setCurrentPage(1)
  }, [searchTerm])

  // 页码变化处理
  const handlePageChange = (page: number) => {
    setCurrentPage(page)
  }

  // 状态显示
  const getStatusDisplay = (status: boolean) => {
    return status ? '就绪' : '禁用'
  }

  const getStatusBadge = (status: boolean) => {
    return (
      <Badge
        variant={status ? "default" : "destructive"}
        className={`${
          status 
            ? "bg-green-100 text-green-800 hover:bg-green-200" 
            : "bg-red-100 text-red-800 hover:bg-red-200"
        }`}
      >
        {status ? "就绪" : "禁用"}
      </Badge>
    )
  }

  useEffect(() => {
    fetchAlgorithms()
  }, [])

  return (
    <ProtectedLayout>
      <main className="p-6">
        <div className="space-y-6">
          {/* 页面标题和操作 */}
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold">算法管理</h1>
              <p className="text-muted-foreground">管理视觉推理算法和参数配置</p>
            </div>
            
            <Dialog open={addDialogOpen} onOpenChange={setAddDialogOpen}>
              <DialogTrigger asChild>
                <Button className="bg-blue-600 hover:bg-blue-700 text-white">
                  <Plus className="mr-2 h-4 w-4" />
                  添加算法
                </Button>
              </DialogTrigger>
              <DialogContent>
                <DialogHeader>
                  <DialogTitle>添加新算法</DialogTitle>
                </DialogHeader>
                <div className="space-y-4">
                  <div>
                    <label className="text-sm font-medium">算法名称</label>
                    <Input
                      value={addForm.name}
                      onChange={(e) => setAddForm(prev => ({ ...prev, name: e.target.value }))}
                      placeholder="输入算法名称"
                    />
                  </div>
                  <div>
                    <label className="text-sm font-medium">算法描述</label>
                    <Textarea
                      value={addForm.description}
                      onChange={(e) => setAddForm(prev => ({ ...prev, description: e.target.value }))}
                      placeholder="输入算法描述"
                    />
                  </div>
                  <div>
                    <label className="text-sm font-medium">版本号</label>
                    <Input
                      value={addForm.version}
                      onChange={(e) => setAddForm(prev => ({ ...prev, version: e.target.value }))}
                      placeholder="输入版本号"
                    />
                  </div>
                  <div>
                    <label className="text-sm font-medium">算法文件</label>
                    <Input
                      type="file"
                      accept=".py"
                      onChange={(e) => setAddForm(prev => ({ 
                        ...prev, 
                        file: e.target.files?.[0] || null 
                      }))}
                    />
                  </div>
                  <div className="flex justify-end space-x-2">
                    <Button variant="outline" onClick={() => setAddDialogOpen(false)}>
                      取消
                    </Button>
                    <Button 
                      className="bg-blue-600 hover:bg-blue-700 text-white"
                      onClick={handleAddAlgorithm}
                    >
                      添加
                    </Button>
                  </div>
                </div>
              </DialogContent>
            </Dialog>
          </div>

          {/* 搜索栏 */}
          <div className="flex items-center space-x-4">
            <div className="relative flex-1 max-w-md">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground h-4 w-4" />
              <Input
                placeholder="搜索算法名称或描述..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10"
              />
            </div>
          </div>

          {/* 算法列表 */}
          <div className="rounded-md border mt-6">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>算法名称</TableHead>
                  <TableHead>描述</TableHead>
                  <TableHead>版本</TableHead>
                  <TableHead>状态</TableHead>
                  <TableHead>全局开关</TableHead>
                  <TableHead className="text-left pl-4">操作</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {loading ? (
                  <TableRow>
                    <TableCell colSpan={6} className="text-center py-8">
                      <div className="flex items-center justify-center">
                        <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary"></div>
                        <span className="ml-2">加载中...</span>
                      </div>
                    </TableCell>
                  </TableRow>
                ) : paginatedAlgorithms.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={6} className="text-center py-8 text-muted-foreground">
                      {searchTerm ? `未找到包含 "${searchTerm}" 的算法` : '暂无算法数据'}
                    </TableCell>
                  </TableRow>
                ) : (
                  paginatedAlgorithms.map((algorithm) => (
                    <TableRow key={algorithm.id}>
                      <TableCell className="font-medium">
                        {algorithm.name}
                      </TableCell>
                      <TableCell className="max-w-md">
                        <div className="truncate" title={algorithm.description}>
                          {algorithm.description}
                        </div>
                      </TableCell>
                      <TableCell>
                        <Badge variant="outline">{algorithm.version}</Badge>
                      </TableCell>
                      <TableCell>
                        {getStatusBadge(algorithm.status)}
                      </TableCell>
                      <TableCell>
                        <Switch
                          checked={algorithm.status}
                          onCheckedChange={(checked) => handleToggleAlgorithmStatus(algorithm, checked)}
                        />
                      </TableCell>
                      <TableCell className="text-left pl-4">
                        <div className="flex items-center justify-start space-x-2">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => openParamsDialog(algorithm)}
                          >
                            <Settings className="h-4 w-4" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => openEditDialog(algorithm)}
                          >
                            <Edit className="h-4 w-4" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            className="text-red-600 hover:text-red-800 hover:bg-red-50"
                            onClick={() => openDeleteDialog(algorithm)}
                          >
                            <Trash2 className="w-4 h-4" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </div>

          {/* 分页控制 */}
          <div className="flex items-center justify-center gap-4 mt-4">
            <span className="text-sm text-gray-600">
              共 {filteredAlgorithms.length} 条
              {searchTerm && filteredAlgorithms.length !== algorithms.length && 
                <span className="text-gray-400">（筛选自 {algorithms.length} 条）</span>
              }
            </span>
            <div className="flex items-center gap-1">
              <Button
                variant="ghost"
                size="sm"
                className="w-8 h-8 p-0"
                onClick={() => handlePageChange(1)}
                disabled={currentPage === 1}
              >
                <ChevronLeft className="w-4 h-4" />
              </Button>
              {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
                const pageNum = i + 1
                return (
                  <Button
                    key={pageNum}
                    variant="ghost"
                    size="sm"
                    className={`w-8 h-8 p-0 ${
                      currentPage === pageNum ? 'bg-blue-600 text-white hover:bg-blue-700' : ''
                    }`}
                    onClick={() => handlePageChange(pageNum)}
                  >
                    {pageNum}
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
                    onClick={() => handlePageChange(totalPages)}
                  >
                    {totalPages}
                  </Button>
                </>
              )}
              <Button
                variant="ghost"
                size="sm"
                className="w-8 h-8 p-0"
                onClick={() => handlePageChange(currentPage + 1)}
                disabled={currentPage === totalPages}
              >
                <ChevronRight className="w-4 h-4" />
              </Button>
            </div>
            <Select defaultValue={pageSize.toString()}>
              <SelectTrigger className="w-24">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="10">10条/页</SelectItem>
                <SelectItem value="20">20条/页</SelectItem>
                <SelectItem value="50">50条/页</SelectItem>
              </SelectContent>
            </Select>
            <span className="text-sm text-gray-600">跳至</span>
            <Input
              className="w-16 h-8"
              type="number"
              min={1}
              max={totalPages}
              value={currentPage}
              onChange={(e) => {
                const page = parseInt(e.target.value)
                if (page >= 1 && page <= totalPages) {
                  handlePageChange(page)
                }
              }}
            />
            <span className="text-sm text-gray-600">页</span>
          </div>
        </div>
      </main>

      {/* 参数管理对话框 */}
      <Dialog open={paramsDialogOpen} onOpenChange={setParamsDialogOpen}>
        <DialogContent className="max-w-2xl max-h-[80vh] flex flex-col">
          <DialogHeader>
            <DialogTitle>
              {selectedAlgorithm?.name} - 参数配置
            </DialogTitle>
          </DialogHeader>
          
          <div className="flex-1 overflow-y-auto">
            {paramsLoading ? (
              <div className="flex items-center justify-center py-8">
                <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary"></div>
                <span className="ml-2">加载参数中...</span>
              </div>
            ) : (
              <div className="space-y-6">
                {renderKeyParametersOnly()}
              </div>
            )}
          </div>
          
          <div className="flex justify-between pt-4 border-t">
            <Button
              variant="outline"
              onClick={handleResetToDefault}
              disabled={paramsLoading}
            >
              <RotateCcw className="mr-2 h-4 w-4" />
              恢复默认
            </Button>
            <div className="flex space-x-2">
              <Button variant="outline" onClick={() => setParamsDialogOpen(false)}>
                取消
              </Button>
              <Button 
                className="bg-blue-600 hover:bg-blue-700 text-white"
                onClick={handleSaveParams} 
                disabled={paramsLoading}
              >
                保存配置
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* 编辑算法对话框 */}
      <Dialog open={editDialogOpen} onOpenChange={setEditDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>编辑算法信息</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <div>
              <label className="text-sm font-medium">算法名称</label>
              <Input
                value={editForm.name}
                onChange={(e) => setEditForm(prev => ({ ...prev, name: e.target.value }))}
                placeholder="输入算法名称"
              />
            </div>
            <div>
              <label className="text-sm font-medium">算法描述</label>
              <Textarea
                value={editForm.description}
                onChange={(e) => setEditForm(prev => ({ ...prev, description: e.target.value }))}
                placeholder="输入算法描述"
              />
            </div>
            <div>
              <label className="text-sm font-medium">版本号</label>
              <Input
                value={editForm.version}
                onChange={(e) => setEditForm(prev => ({ ...prev, version: e.target.value }))}
                placeholder="输入版本号"
              />
            </div>
            <div className="flex justify-end space-x-2">
              <Button variant="outline" onClick={() => setEditDialogOpen(false)}>
                取消
              </Button>
              <Button 
                className="bg-blue-600 hover:bg-blue-700 text-white"
                onClick={handleEditAlgorithm}
              >
                保存
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* 删除确认对话框 */}
      <Dialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>确认删除</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <p>确定要删除算法 "{selectedAlgorithm?.name}" 吗？</p>
            <p className="text-sm text-muted-foreground">
              此操作不可逆，删除后相关配置和数据将无法恢复。
            </p>
            <div className="flex justify-end space-x-2">
              <Button variant="outline" onClick={() => setDeleteDialogOpen(false)}>
                取消
              </Button>
              <Button variant="destructive" onClick={handleDeleteAlgorithm}>
                确认删除
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* 确认禁用对话框 */}
      <Dialog open={confirmDialogOpen} onOpenChange={setConfirmDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>确认禁用算法</DialogTitle>
            <DialogDescription>
              当前有摄像头正在使用该算法，禁用后将关闭所有相关的摄像头算法配置。是否继续？
            </DialogDescription>
          </DialogHeader>
          <div className="flex justify-end gap-4 mt-6">
            <Button
              variant="outline"
              onClick={() => {
                setConfirmDialogOpen(false)
                setAlgorithmToToggle(null)
              }}
            >
              取消
            </Button>
            <Button
              variant="destructive"
              onClick={handleConfirmDisable}
            >
              确认禁用
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </ProtectedLayout>
  )
}
