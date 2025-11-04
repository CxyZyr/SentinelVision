"use client"

import { useState } from "react"
import { Header } from "@/components/header"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Slider } from "@/components/ui/slider"
import { ChevronLeft } from "lucide-react"
import Link from "next/link"

export default function AlgorithmDetailPage({ params }: { params: { id: string } }) {
  const algorithmId = Number.parseInt(params.id)

  const algorithmNames: Record<number, string> = {
    1: "行人检测",
    2: "火焰检测",
  }

  const algorithmDescriptions: Record<number, string> = {
    1: "用于检测视频中的行人目标。",
    2: "用于检测火灾和烟雾。",
  }

  const [threshold, setThreshold] = useState([50])
  const [alertTime, setAlertTime] = useState([30])
  const [schedule, setSchedule] = useState<boolean[][]>(
    Array(7)
      .fill(null)
      .map(() => Array(24).fill(false)),
  )

  const toggleScheduleCell = (day: number, hour: number) => {
    const newSchedule = [...schedule]
    newSchedule[day][hour] = !newSchedule[day][hour]
    setSchedule(newSchedule)
  }

  const handleReset = () => {
    setThreshold([50])
    setAlertTime([30])
    setSchedule(
      Array(7)
        .fill(null)
        .map(() => Array(24).fill(false)),
    )
  }

  const dayNames = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
  const algorithmName = algorithmNames[algorithmId] || "未知算法"
  const algorithmDescription = algorithmDescriptions[algorithmId] || "算法描述"

  return (
    <div className="min-h-screen bg-gray-50">
      <Header />

      {/* 添加左右边距 */}
      <main className="p-6 max-w-7xl mx-auto">
        <div className="mb-6">
          <div className="flex items-center gap-2 mb-4">
            <Link href="/algorithms" className="flex items-center gap-2 text-gray-600 hover:text-gray-800">
              <ChevronLeft className="w-4 h-4" />
              返回
            </Link>
            <span className="text-gray-400">/</span>
            <span className="text-gray-600">算法列表</span>
            <span className="text-gray-400">/</span>
            <span className="text-gray-800">{algorithmName}参数设置</span>
          </div>
          <h1 className="text-2xl font-bold text-gray-800">{algorithmName}</h1>
          <p className="text-gray-600 mt-2">{algorithmDescription}</p>
        </div>

        {/* 使用与主界面一致的配置面板 */}
        <div className="bg-white rounded-lg p-6 mb-8">
          <div className="space-y-8">
            {/* Algorithm Sensitivity */}
            <div>
              <label className="block text-sm font-medium mb-4">
                {algorithmId === 1 ? "检测灵敏度（%）" : "火焰检测灵敏度（%）"}
              </label>
              <div className="px-3 relative">
                <Slider value={threshold} onValueChange={setThreshold} max={100} step={1} className="w-full" />
                <div className="flex justify-between text-sm text-gray-500 mt-1">
                  <span>0%</span>
                  <span className="bg-blue-100 text-blue-800 px-2 py-1 rounded text-xs">{threshold[0]}%</span>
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
                  value={alertTime[0]}
                  onChange={(e) => setAlertTime([Number.parseInt(e.target.value) || 0])}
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
                    {schedule.map((day, dayIndex) => (
                      <tr key={dayIndex} className="border-t border-gray-200">
                        <td className="w-16 h-8 p-2 text-sm text-gray-600 bg-gray-50 border-r border-gray-200">
                          {dayNames[dayIndex]}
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
                              onClick={() => toggleScheduleCell(dayIndex, hourIndex)}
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

          {/* Action Buttons */}
          <div className="flex gap-4 mt-8">
            <Button variant="outline" className="bg-gray-500 text-white hover:bg-gray-600" onClick={handleReset}>
              恢复默认
            </Button>
            <Button className="bg-blue-600 hover:bg-blue-700">保存配置</Button>
          </div>
        </div>
      </main>
    </div>
  )
}
