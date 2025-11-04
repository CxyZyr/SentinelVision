"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { ProtectedLayout } from "@/components/protected-layout"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog"
import { Badge } from "@/components/ui/badge"
import { Textarea } from "@/components/ui/textarea"
import { useToast } from "@/hooks/use-toast"
import { Camera, Plus, Edit, Trash2, RefreshCw, Wifi, WifiOff, AlertTriangle } from "lucide-react"
import { CameraAPI, Camera as CameraType, mapApiStatusToDisplay, AddCameraRequest, UpdateCameraRequest } from "@/lib/api"

export default function CamerasPage() {
  const router = useRouter()
  const [cameras, setCameras] = useState<CameraType[]>([])
  const [loading, setLoading] = useState(false)
  const [isAddDialogOpen, setIsAddDialogOpen] = useState(false)
  const [isEditDialogOpen, setIsEditDialogOpen] = useState(false)
  const [isDeleteDialogOpen, setIsDeleteDialogOpen] = useState(false)
  const [editingCamera, setEditingCamera] = useState<CameraType | null>(null)
  const [deletingCamera, setDeletingCamera] = useState<CameraType | null>(null)
  const [newCamera, setNewCamera] = useState<AddCameraRequest>({ name: "", description: "", rtsp_url: "" })
  const { toast } = useToast()

  // 获取摄像头列表
  const fetchCameras = async () => {
    setLoading(true)
    try {
      const response = await CameraAPI.getCameraList()
      if (response.success) {
        setCameras(response.data)
        console.log("摄像头列表加载成功:", response.data)
      } else {
        toast({
          title: "错误",
          description: response.message || "获取摄像头列表失败",
          variant: "destructive",
        })
      }
    } catch (error) {
      console.error("获取摄像头列表失败:", error)
      toast({
        title: "错误",
        description: "网络连接失败，请检查后端服务是否启动",
        variant: "destructive",
      })
    } finally {
      setLoading(false)
    }
  }

  // 页面加载时获取摄像头列表
  useEffect(() => {
    fetchCameras()
  }, [])

  // 添加摄像头
  const handleAddCamera = async () => {
    if (!newCamera.name || !newCamera.rtsp_url) {
      toast({
        title: "提示",
        description: "请填写摄像头名称和RTSP地址",
        variant: "default",
      })
      return
    }

    setLoading(true)
    try {
      const response = await CameraAPI.addCamera(newCamera)
      if (response.success) {
        toast({
          title: "成功",
          description: response.message || "摄像头添加成功",
        })
        setNewCamera({ name: "", description: "", rtsp_url: "" })
      setIsAddDialogOpen(false)
        fetchCameras() // 重新获取列表
      } else {
        toast({
          title: "错误",
          description: response.message || "添加摄像头失败",
          variant: "destructive",
        })
      }
    } catch (error) {
      console.error("添加摄像头失败:", error)
      toast({
        title: "错误",
        description: "网络连接失败",
        variant: "destructive",
      })
    } finally {
      setLoading(false)
    }
  }

  // 编辑摄像头
  const handleEditCamera = (camera: CameraType) => {
    setEditingCamera({ ...camera })
    setIsEditDialogOpen(true)
  }

  // 更新摄像头
  const handleUpdateCamera = async () => {
    if (!editingCamera) return

    const updateData: UpdateCameraRequest = {
      name: editingCamera.name,
      description: editingCamera.description,
      rtsp_url: editingCamera.rtsp_url,
    }

    setLoading(true)
    try {
      const response = await CameraAPI.updateCamera(editingCamera.id, updateData)
      if (response.success) {
        toast({
          title: "成功",
          description: response.message || "摄像头更新成功",
        })
        setIsEditDialogOpen(false)
        setEditingCamera(null)
        fetchCameras() // 重新获取列表
      } else {
        toast({
          title: "错误",
          description: response.message || "更新摄像头失败",
          variant: "destructive",
        })
      }
    } catch (error) {
      console.error("更新摄像头失败:", error)
      toast({
        title: "错误",
        description: "网络连接失败",
        variant: "destructive",
      })
    } finally {
      setLoading(false)
    }
  }

  // 删除摄像头
  const handleDeleteCamera = (camera: CameraType) => {
    setDeletingCamera(camera)
    setIsDeleteDialogOpen(true)
  }

  // 确认删除摄像头
  const confirmDeleteCamera = async () => {
    if (!deletingCamera) return

    setLoading(true)
    try {
      const response = await CameraAPI.deleteCamera(deletingCamera.id)
      if (response.success) {
        toast({
          title: "成功",
          description: response.message || "摄像头删除成功",
        })
        setIsDeleteDialogOpen(false)
        setDeletingCamera(null)
        fetchCameras() // 重新获取列表
      } else {
        toast({
          title: "错误",
          description: response.message || "删除摄像头失败",
          variant: "destructive",
        })
      }
    } catch (error) {
      console.error("删除摄像头失败:", error)
      toast({
        title: "错误",
        description: "网络连接失败",
        variant: "destructive",
      })
    } finally {
      setLoading(false)
    }
  }

  // 测试摄像头连接
  const handleTestConnection = async (camera: CameraType) => {
    setLoading(true)
    try {
      const response = await CameraAPI.testConnection(camera.id)
      if (response.success) {
        toast({
          title: "连接测试完成",
          description: `${camera.name}: ${response.data.status}`,
        })
        fetchCameras() // 重新获取列表以更新状态
      } else {
        toast({
          title: "测试失败",
          description: response.message || "连接测试失败",
          variant: "destructive",
        })
      }
    } catch (error) {
      console.error("测试连接失败:", error)
      toast({
        title: "错误",
        description: "网络连接失败",
        variant: "destructive",
      })
    } finally {
      setLoading(false)
    }
  }

  // 批量测试连接
  const handleBatchTest = async () => {
    setLoading(true)
    try {
      const response = await CameraAPI.batchTestConnections()
      if (response.success) {
        toast({
          title: "批量测试完成",
          description: response.message,
        })
        fetchCameras() // 重新获取列表以更新状态
      } else {
        toast({
          title: "测试失败",
          description: response.message || "批量测试失败",
          variant: "destructive",
        })
      }
    } catch (error) {
      console.error("批量测试失败:", error)
      toast({
        title: "错误",
        description: "网络连接失败",
        variant: "destructive",
      })
    } finally {
      setLoading(false)
    }
  }

  // 获取状态颜色
  const getStatusColor = (status: string) => {
    switch (status.toLowerCase()) {
      case "online":
      case "在线":
        return "bg-green-100 text-green-800"
      case "offline":
      case "离线":
        return "bg-red-100 text-red-800"
      case "error":
      case "异常":
        return "bg-yellow-100 text-yellow-800"
      default:
        return "bg-gray-100 text-gray-800"
    }
  }

  // 获取状态图标
  const getStatusIcon = (status: string) => {
    switch (status.toLowerCase()) {
      case "online":
      case "在线":
        return <Wifi className="w-3 h-3" />
      case "offline":
      case "离线":
        return <WifiOff className="w-3 h-3" />
      case "error":
      case "异常":
        return <AlertTriangle className="w-3 h-3" />
      default:
        return <WifiOff className="w-3 h-3" />
    }
  }

  // 跳转到主界面并选择指定摄像头
  const handleGoToMainPage = (cameraId: string) => {
    // 使用URL参数传递摄像头ID
    router.push(`/?camera=${cameraId}`)
  }

  return (
    <ProtectedLayout>
      <main className="p-6">
        <div className="flex items-center justify-between mb-6">
          <div>
          <h1 className="text-2xl font-bold text-gray-800">摄像头管理</h1>
            <p className="text-sm text-gray-600 mt-1">
              共 {cameras.length} 个摄像头，在线 {cameras.filter(c => c.status === 'online').length} 个
            </p>
          </div>
          <div className="flex gap-2">
            <Button 
              variant="outline" 
              onClick={handleBatchTest}
              disabled={loading || cameras.length === 0}
            >
              <RefreshCw className={`w-4 h-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
              批量测试
            </Button>
            <Button 
              variant="outline" 
              onClick={fetchCameras}
              disabled={loading}
            >
              <RefreshCw className={`w-4 h-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
              刷新
            </Button>
          <Dialog open={isAddDialogOpen} onOpenChange={setIsAddDialogOpen}>
            <DialogTrigger asChild>
              <Button className="bg-blue-600 hover:bg-blue-700">
                <Plus className="w-4 h-4 mr-2" />
                添加设备
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>添加设备</DialogTitle>
              </DialogHeader>
              <div className="space-y-4">
                <div>
                    <label className="block text-sm font-medium mb-2">设备名称 *</label>
                  <Input
                    placeholder="输入设备名称"
                    value={newCamera.name}
                    onChange={(e) => setNewCamera({ ...newCamera, name: e.target.value })}
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-2">设备描述</label>
                  <Textarea
                    placeholder="输入设备描述"
                      value={newCamera.description || ""}
                    onChange={(e) => setNewCamera({ ...newCamera, description: e.target.value })}
                    className="min-h-[80px]"
                  />
                </div>
                <div>
                    <label className="block text-sm font-medium mb-2">RTSP地址 *</label>
                  <Input
                    placeholder="rtsp://192.168.1.100:554/stream"
                      value={newCamera.rtsp_url}
                      onChange={(e) => setNewCamera({ ...newCamera, rtsp_url: e.target.value })}
                  />
                </div>
                <div className="flex gap-2 pt-4">
                    <Button variant="outline" onClick={() => setIsAddDialogOpen(false)} disabled={loading}>
                    取消
                  </Button>
                    <Button onClick={handleAddCamera} className="bg-blue-600 hover:bg-blue-700" disabled={loading}>
                      {loading ? "添加中..." : "添加"}
                  </Button>
                </div>
              </div>
            </DialogContent>
          </Dialog>
          </div>
        </div>

        {loading && cameras.length === 0 ? (
          <div className="text-center py-12">
            <RefreshCw className="w-8 h-8 animate-spin mx-auto mb-4 text-gray-400" />
            <p className="text-gray-500">正在加载摄像头列表...</p>
          </div>
        ) : cameras.length === 0 ? (
          <div className="text-center py-12">
            <Camera className="w-12 h-12 mx-auto mb-4 text-gray-400" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">暂无摄像头设备</h3>
            <p className="text-gray-500 mb-4">点击"添加设备"按钮开始添加第一个摄像头</p>
          </div>
        ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {cameras.map((camera) => (
                          <Card key={camera.id} className="overflow-hidden">
                <div 
                  className="relative cursor-pointer hover:bg-gray-50 transition-colors"
                  onClick={() => handleGoToMainPage(camera.id)}
                  title="点击跳转到主界面监控此摄像头"
                >
                  <div className="w-full h-48 bg-gray-200 flex items-center justify-center">
                    <Camera className="w-12 h-12 text-gray-400" />
                  </div>
                  <div className="absolute top-3 left-3 flex items-center gap-2">
                    <div className="bg-black bg-opacity-50 rounded px-2 py-1 flex items-center gap-1">
                      <Camera className="w-3 h-3 text-white" />
                      <span className="text-white text-xs font-medium">{camera.name}</span>
                    </div>
                  </div>
                  <div className="absolute top-3 right-3">
                    <Badge className={getStatusColor(camera.status)}>
                      {getStatusIcon(camera.status)}
                      <span className="ml-1">{mapApiStatusToDisplay(camera.status)}</span>
                    </Badge>
                  </div>
                  {/* 添加视觉提示 */}
                  <div className="absolute inset-0 bg-blue-500 bg-opacity-0 hover:bg-opacity-10 transition-all duration-200 flex items-center justify-center opacity-0 hover:opacity-100">
                    <div className="bg-white bg-opacity-90 rounded-full px-3 py-1 text-sm font-medium text-blue-600">
                      点击监控
                    </div>
                  </div>
                </div>
              <div className="p-4">
                <div className="mb-3">
                    <p className="text-sm text-gray-600 line-clamp-2">
                      {camera.description || "暂无描述"}
                    </p>
                  </div>
                  <div className="text-xs text-gray-500 mb-3">
                    <div>地址: {camera.rtsp_url}</div>
                    <div>算法数: {camera.algorithms_count}</div>
                    <div>创建时间: {new Date(camera.created_at).toLocaleString()}</div>
                </div>
                  <div className="flex gap-2">
                    <Button 
                      variant="outline" 
                      size="sm" 
                      onClick={() => handleTestConnection(camera)}
                      disabled={loading}
                      className="flex-1"
                    >
                      <RefreshCw className={`w-3 h-3 mr-1 ${loading ? 'animate-spin' : ''}`} />
                      测试
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => handleEditCamera(camera)}>
                      <Edit className="w-3 h-3" />
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      className="text-red-600 hover:text-red-700"
                      onClick={() => handleDeleteCamera(camera)}
                    >
                      <Trash2 className="w-3 h-3" />
                    </Button>
                </div>
              </div>
            </Card>
          ))}
        </div>
        )}
      </main>

      {/* Edit Dialog */}
      <Dialog open={isEditDialogOpen} onOpenChange={setIsEditDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>编辑设备</DialogTitle>
          </DialogHeader>
          {editingCamera && (
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-2">设备名称 *</label>
                <Input
                  placeholder="输入设备名称"
                  value={editingCamera.name}
                  onChange={(e) => setEditingCamera({ ...editingCamera, name: e.target.value })}
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-2">设备描述</label>
                <Textarea
                  placeholder="输入设备描述"
                  value={editingCamera.description || ""}
                  onChange={(e) => setEditingCamera({ ...editingCamera, description: e.target.value })}
                  className="min-h-[80px]"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-2">RTSP地址 *</label>
                <Input
                  placeholder="rtsp://192.168.1.100:554/stream"
                  value={editingCamera.rtsp_url}
                  onChange={(e) => setEditingCamera({ ...editingCamera, rtsp_url: e.target.value })}
                />
              </div>
              <div className="flex gap-2 pt-4">
                <Button variant="outline" onClick={() => setIsEditDialogOpen(false)} disabled={loading}>
                  取消
                </Button>
                <Button onClick={handleUpdateCamera} className="bg-blue-600 hover:bg-blue-700" disabled={loading}>
                  {loading ? "更新中..." : "更新"}
                </Button>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* Delete Confirmation Dialog */}
      <Dialog open={isDeleteDialogOpen} onOpenChange={setIsDeleteDialogOpen}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>删除确认</DialogTitle>
          </DialogHeader>
          <div className="py-4">
            <p className="text-gray-600">
              您确定要删除摄像头 <strong>{deletingCamera?.name}</strong> 吗？
            </p>
            <p className="text-sm text-red-600 mt-2">此操作不可撤销！</p>
          </div>
          <div className="flex gap-2 justify-end">
            <Button variant="outline" onClick={() => setIsDeleteDialogOpen(false)} disabled={loading}>
              取消
            </Button>
            <Button 
              onClick={confirmDeleteCamera} 
              className="bg-red-600 hover:bg-red-700" 
              disabled={loading}
            >
              {loading ? "删除中..." : "确认删除"}
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </ProtectedLayout>
  )
}
