"use client"

import { ProtectedRoute } from "@/lib/auth"
import { Header } from "./header"

export function ProtectedLayout({ children }: { children: React.ReactNode }) {
  return (
    <ProtectedRoute>
      <div className="min-h-screen bg-gray-50">
        <Header />
        {children}
      </div>
    </ProtectedRoute>
  )
} 