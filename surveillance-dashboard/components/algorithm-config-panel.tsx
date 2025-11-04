"use client"

import { useState } from "react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Slider } from "@/components/ui/slider"
import { ChevronLeft } from "lucide-react"

interface AlgorithmConfig {
  threshold: number
  alertTime: number
  schedule: boolean[][]
}

interface AlgorithmConfigPanelProps {
  algorithmId: number
  config: AlgorithmConfig
  onConfigChange: (config: AlgorithmConfig) => void
  onClose: () => void
}

const algorithmNames: Record<number, string> = {
  1: "行人检测",
  2: "火焰检测",
}

const algorithmDescriptions: Record<number, string> = {
  1: "用于检测视频中的行人目标。",
  2: "用于检测火灾和烟雾。",
}

const daysOfWeek = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

export default function AlgorithmConfigPanelComponent({
  algorithmId,
  config,
  onConfigChange,
  onClose,
}: AlgorithmConfigPanelProps) {
  const [localConfig, setLocalConfig] = useState<AlgorithmConfig>(config)

  const algorithmName = algorithmNames[algorithmId] || "未知算法"
  const algorithmDescription = algorithmDescriptions[algorithmId] || "算法描述"

  const updateConfig = (updates: Partial<AlgorithmConfig>) => {
    const newConfig = { ...localConfig, ...updates }
    setLocalConfig(newConfig)
  }

  const handleSave = () => {
    onConfigChange(localConfig)
    onClose()
  }

  const handleReset = () => {
    const defaultConfig: AlgorithmConfig = {
      threshold: 50,
      alertTime: 30,
      schedule: Array(7)
        .fill(null)
        .map(() => Array(24).fill(false)),
    }
    setLocalConfig(defaultConfig)
  }

  const toggleSchedule = (dayIndex: number, hourIndex: number) => {
    const newSchedule = localConfig.schedule.map((day, i) =>
      i === dayIndex ? day.map((hour, j) => (j === hourIndex ? !hour : hour)) : day,
    )
    updateConfig({ schedule: newSchedule })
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
        <p className="text-gray-600">{algorithmDescription}</p>
      </div>

      {/* Single Configuration Panel */}
      <div className="bg-white rounded-lg p-6 mb-8">
        <div className="space-y-8">
          {/* Algorithm Sensitivity */}
          <div>
            <label className="block text-sm font-medium mb-4">
              {algorithmId === 1 ? "检测灵敏度（%）" : "火焰检测灵敏度（%）"}
            </label>
            <div className="px-3 relative">
              <Slider
                value={[localConfig.threshold]}
                onValueChange={(value) => updateConfig({ threshold: value[0] })}
                max={100}
                step={1}
                className="w-full"
              />
              <div className="flex justify-between text-sm text-gray-500 mt-1">
                <span>0%</span>
                <span className="bg-blue-100 text-blue-800 px-2 py-1 rounded text-xs">{localConfig.threshold}%</span>
                <span>100%</span>
              </div>
            </div>
          </div>

          {/* Alert Cooldown Time */}
          <div>
            <label className="block text-sm font-medium mb-2">报警冷却时间（秒）</label>
            <div className="max-w-md">
              <Input
                type="number"
                value={localConfig.alertTime}
                onChange={(e) => updateConfig({ alertTime: Number.parseInt(e.target.value) || 0 })}
              />
            </div>
          </div>

          {/* Algorithm Runtime Schedule */}
          <div>
            <label className="block text-sm font-medium mb-4">算法运行时间段</label>
            <div className="border border-gray-200 rounded-lg overflow-hidden inline-block">
              <table className="border-collapse">
                <thead>
                  <tr className="bg-gray-50">
                    <th className="w-16 h-10 p-2 text-left text-sm font-medium text-gray-600 border-r border-gray-200"></th>
                    {Array.from({ length: 24 }, (_, i) => (
                      <th
                        key={i}
                        className="h-10 p-0 text-center text-xs text-gray-600 border-r border-gray-200 last:border-r-0"
                        style={{ width: "32px", minWidth: "32px", maxWidth: "32px" }}
                      >
                        {i}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {localConfig.schedule.map((day, dayIndex) => (
                    <tr key={dayIndex} className="border-t border-gray-200">
                      <td className="w-16 h-8 p-2 text-sm text-gray-600 bg-gray-50 border-r border-gray-200">
                        {daysOfWeek[dayIndex]}
                      </td>
                      {day.map((hour, hourIndex) => (
                        <td
                          key={hourIndex}
                          className="p-0 border-r border-gray-200 last:border-r-0"
                          style={{ width: "32px", height: "32px", minWidth: "32px", maxWidth: "32px" }}
                        >
                          <button
                            className={`w-full h-full block transition-colors ${
                              hour ? "bg-blue-500 hover:bg-blue-600" : "bg-white hover:bg-gray-100"
                            }`}
                            style={{ width: "32px", height: "32px" }}
                            onClick={() => toggleSchedule(dayIndex, hourIndex)}
                          />
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="text-sm text-gray-500 mt-2">点击方格设置每周每小时是否运行算法</p>
          </div>
        </div>

        {/* Action Buttons - Aligned with parameters */}
        <div className="flex gap-4 mt-8">
          <Button variant="outline" className="bg-gray-500 text-white hover:bg-gray-600" onClick={handleReset}>
            恢复默认
          </Button>
          <Button className="bg-blue-600 hover:bg-blue-700" onClick={handleSave}>
            保存配置
          </Button>
        </div>
      </div>
    </div>
  )
}
