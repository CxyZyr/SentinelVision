"use client"

import React, { createContext, useContext, useEffect, useState } from "react"
import { useRouter } from "next/navigation"

interface User {
  username: string
  role: string
}

interface AuthContextType {
  isLoggedIn: boolean
  user: User | null
  login: (username: string, password: string) => Promise<boolean>
  logout: () => void
  loading: boolean
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

// 安全的localStorage访问
const safeLocalStorage = {
  getItem: (key: string): string | null => {
    if (typeof window === 'undefined') return null
    try {
      return localStorage.getItem(key)
    } catch {
      return null
    }
  },
  setItem: (key: string, value: string): void => {
    if (typeof window === 'undefined') return
    try {
      localStorage.setItem(key, value)
    } catch {
      // 忽略错误
    }
  },
  removeItem: (key: string): void => {
    if (typeof window === 'undefined') return
    try {
      localStorage.removeItem(key)
    } catch {
      // 忽略错误
    }
  }
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  // 初始状态设为false，避免SSR/客户端差异
  const [isLoggedIn, setIsLoggedIn] = useState(false)
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const router = useRouter()

  useEffect(() => {
    // 客户端挂载后检查认证状态
    const checkAuth = () => {
      const loginStatus = safeLocalStorage.getItem("isLoggedIn")
      const userData = safeLocalStorage.getItem("user")
      
      if (loginStatus === "true" && userData) {
        try {
          const parsedUser = JSON.parse(userData)
          setIsLoggedIn(true)
          setUser(parsedUser)
        } catch (error) {
          // 如果解析失败，清除无效数据
          safeLocalStorage.removeItem("isLoggedIn")
          safeLocalStorage.removeItem("user")
        }
      }
      setLoading(false)
    }

    // 延迟检查，确保客户端完全加载
    const timer = setTimeout(checkAuth, 100)
    return () => clearTimeout(timer)
  }, [])

  const login = async (username: string, password: string): Promise<boolean> => {
    // 验证预置账号
    if (username === "admin" && password === "xxsz668") {
      const userData = { username: "admin", role: "管理员" }
      
      safeLocalStorage.setItem("isLoggedIn", "true")
      safeLocalStorage.setItem("user", JSON.stringify(userData))
      
      setIsLoggedIn(true)
      setUser(userData)
      
      return true
    }
    
    return false
  }

  const logout = () => {
    safeLocalStorage.removeItem("isLoggedIn")
    safeLocalStorage.removeItem("user")
    setIsLoggedIn(false)
    setUser(null)
    router.push("/login")
  }

  return (
    <AuthContext.Provider value={{ isLoggedIn, user, login, logout, loading }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider")
  }
  return context
}

// 路由保护组件
export function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isLoggedIn, loading } = useAuth()
  const router = useRouter()

  useEffect(() => {
    // 只在加载完成且未登录时跳转
    if (!loading && !isLoggedIn) {
      router.push("/login")
    }
  }, [isLoggedIn, loading, router])

  // 加载时显示加载状态
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">正在加载...</p>
        </div>
      </div>
    )
  }

  // 未登录时显示加载状态（等待重定向）
  if (!isLoggedIn) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">正在跳转到登录页面...</p>
        </div>
      </div>
    )
  }

  return <>{children}</>
} 