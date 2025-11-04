"use client"

import { useState } from "react"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { ChevronLeft, ChevronRight, Download, Eye, Settings, User, Database, Folder, Play } from "lucide-react"

export default function Component() {
  const [selectedItems, setSelectedItems] = useState<number[]>([])
  const [selectAll, setSelectAll] = useState(false)

  const cameraData = Array.from({ length: 28 }, (_, i) => ({
    id: i + 1,
    name: `摄像头入口${i + 1}`,
    timestamp: "2025-06-06 9:35:11",
    image: "/placeholder.svg?height=120&width=160",
  }))

  const handleSelectAll = (checked: boolean) => {
    setSelectAll(checked)
    if (checked) {
      setSelectedItems(cameraData.map((item) => item.id))
    } else {
      setSelectedItems([])
    }
  }

  const handleItemSelect = (id: number, checked: boolean) => {
    if (checked) {
      setSelectedItems([...selectedItems, id])
    } else {
      setSelectedItems(selectedItems.filter((item) => item !== id))
      setSelectAll(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center">
              <Eye className="w-4 h-4 text-white" />
            </div>
            <span className="text-lg font-medium text-gray-800">机器视觉推理平台</span>
          </div>
          <nav className="flex items-center gap-6">
            <a href="#" className="text-gray-600 hover:text-gray-800 flex items-center gap-1">
              主界面
            </a>
            <a href="#" className="text-gray-600 hover:text-gray-800 flex items-center gap-1">
              <Settings className="w-4 h-4" />
              讲媒体管理
            </a>
            <a href="#" className="text-gray-600 hover:text-gray-800 flex items-center gap-1">
              <Folder className="w-4 h-4" />
              算法管理
            </a>
            <a href="#" className="text-blue-600 font-medium flex items-center gap-1">
              <Database className="w-4 h-4" />
              数据管理
            </a>
            <div className="w-8 h-8 bg-gray-200 rounded-full flex items-center justify-center">
              <User className="w-4 h-4 text-gray-600" />
            </div>
          </nav>
        </div>
      </header>

      {/* Main Content */}
      <main className="p-6">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-800 mb-2">数据管理</h1>
          <p className="text-gray-600">查看并管理摄像头运行结果图像</p>
        </div>

        {/* Filters */}
        <div className="bg-white rounded-lg p-6 mb-6 shadow-sm">
          <div className="flex items-center gap-4 mb-4">
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-600">共计</span>
              <span className="bg-yellow-100 text-yellow-800 px-2 py-1 rounded text-sm font-medium">200</span>
              <span className="text-sm text-gray-600">条</span>
              <button className="text-blue-600 text-sm hover:underline ml-2">展示结果图</button>
            </div>
          </div>

          <div className="flex items-center gap-4 flex-wrap">
            <Select defaultValue="all-cameras">
              <SelectTrigger className="w-48">
                <SelectValue placeholder="全部摄像头" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all-cameras">全部摄像头</SelectItem>
                <SelectItem value="camera-1">摄像头1</SelectItem>
                <SelectItem value="camera-2">摄像头2</SelectItem>
              </SelectContent>
            </Select>

            <Select defaultValue="all-results">
              <SelectTrigger className="w-48">
                <SelectValue placeholder="所有算法结果" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all-results">所有算法结果</SelectItem>
                <SelectItem value="result-1">结果1</SelectItem>
                <SelectItem value="result-2">结果2</SelectItem>
              </SelectContent>
            </Select>

            <div className="flex items-center gap-2">
              <div className="relative">
                <Input type="datetime-local" className="w-48" defaultValue="2025-06-06T09:35" />
                <div className="absolute right-3 top-1/2 transform -translate-y-1/2 bg-yellow-100 text-yellow-800 px-1 py-0.5 rounded text-xs">
                  17
                </div>
              </div>
              <span className="text-gray-400">-</span>
              <Input type="datetime-local" className="w-48" defaultValue="2025-06-06T21:35" />
            </div>

            <Button className="bg-blue-600 hover:bg-blue-700 text-white px-6">查询</Button>

            <div className="ml-auto flex items-center gap-2">
              <Button variant="outline" className="bg-gray-500 text-white hover:bg-gray-600 border-gray-500">
                <Download className="w-4 h-4 mr-1" />
                下载
                <span className="bg-yellow-100 text-yellow-800 px-1 py-0.5 rounded text-xs ml-1">10</span>
              </Button>
              <Button variant="outline" className="text-red-600 border-red-200 hover:bg-red-50">
                删除
              </Button>
              <div className="flex items-center gap-2 ml-2">
                <Checkbox id="select-all" checked={selectAll} onCheckedChange={handleSelectAll} />
                <label htmlFor="select-all" className="text-sm text-gray-600">
                  全选
                </label>
              </div>
            </div>
          </div>
        </div>

        {/* Camera Grid */}
        <div className="grid grid-cols-7 gap-4 mb-6">
          {cameraData.map((camera) => (
            <Card key={camera.id} className="relative overflow-hidden hover:shadow-md transition-shadow">
              <div className="relative">
                <img
                  src="/placeholder.svg?height=120&width=160"
                  alt={camera.name}
                  className="w-full h-24 object-cover"
                />
                <div className="absolute top-2 left-2">
                  <Checkbox
                    checked={selectedItems.includes(camera.id)}
                    onCheckedChange={(checked) => handleItemSelect(camera.id, checked as boolean)}
                    className="bg-white/80"
                  />
                </div>
                <div className="absolute top-2 right-2">
                  <div className="w-6 h-6 bg-orange-500 rounded flex items-center justify-center">
                    <Folder className="w-3 h-3 text-white" />
                  </div>
                </div>
                <div className="absolute bottom-0 left-0 right-0 bg-black/60 text-white p-2">
                  <div className="flex items-center justify-between text-xs">
                    <span className="flex items-center gap-1">
                      <Play className="w-3 h-3" />
                      {camera.name}
                    </span>
                    <span>{camera.timestamp}</span>
                  </div>
                </div>
              </div>
            </Card>
          ))}
        </div>

        {/* Pagination */}
        <div className="flex items-center justify-center gap-4">
          <span className="text-sm text-gray-600">共200条</span>
          <div className="flex items-center gap-1">
            <Button variant="ghost" size="sm" className="w-8 h-8 p-0">
              <ChevronLeft className="w-4 h-4" />
            </Button>
            <Button variant="ghost" size="sm" className="w-8 h-8 p-0 bg-blue-600 text-white hover:bg-blue-700">
              1
            </Button>
            <Button variant="ghost" size="sm" className="w-8 h-8 p-0">
              2
            </Button>
            <Button variant="ghost" size="sm" className="w-8 h-8 p-0">
              3
            </Button>
            <Button variant="ghost" size="sm" className="w-8 h-8 p-0">
              4
            </Button>
            <Button variant="ghost" size="sm" className="w-8 h-8 p-0">
              5
            </Button>
            <span className="text-gray-400">...</span>
            <Button variant="ghost" size="sm" className="w-8 h-8 p-0">
              20
            </Button>
            <Button variant="ghost" size="sm" className="w-8 h-8 p-0">
              <ChevronRight className="w-4 h-4" />
            </Button>
          </div>
          <Select defaultValue="20">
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
          <Input className="w-16 h-8" />
          <span className="text-sm text-gray-600">页</span>
        </div>
      </main>
    </div>
  )
}
