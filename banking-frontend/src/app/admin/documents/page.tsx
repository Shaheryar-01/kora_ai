"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import DocumentManager from "@/app/components/DocumentManager";
import { FaLock, FaArrowLeft } from "react-icons/fa";

export default function AdminDocumentsPage() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const router = useRouter();

  // Simple password protection (change this password!)
  const ADMIN_PASSWORD = "kora2025";

  const handleLogin = (e: React.FormEvent) => {
    e.preventDefault();
    
    if (password === ADMIN_PASSWORD) {
      setIsAuthenticated(true);
      setError("");
      // Store in session
      sessionStorage.setItem("admin_auth", "true");
    } else {
      setError("Incorrect password");
      setPassword("");
    }
  };

  // Check if already authenticated
  useEffect(() => {
    const authStatus = sessionStorage.getItem("admin_auth");
    if (authStatus === "true") {
      setIsAuthenticated(true);
    }
  }, []);

  const handleLogout = () => {
    setIsAuthenticated(false);
    sessionStorage.removeItem("admin_auth");
    setPassword("");
  };

  if (!isAuthenticated) {
    return (
      <div className="min-h-screen bg-gray-100 flex items-center justify-center p-4">
        <div className="max-w-md w-full">
          {/* Back to Chat Button */}
          <button
            onClick={() => router.push("/")}
            className="mb-4 flex items-center gap-2 text-gray-600 hover:text-gray-800 transition-colors"
          >
            <FaArrowLeft />
            <span>Back to Chat</span>
          </button>

          {/* Login Card */}
          <div className="bg-white rounded-lg shadow-lg p-8">
            <div className="flex items-center justify-center mb-6">
              <div className="w-16 h-16 bg-gray-700 rounded-full flex items-center justify-center">
                <FaLock className="w-8 h-8 text-white" />
              </div>
            </div>

            <h1 className="text-2xl font-bold text-center text-gray-800 mb-2">
              Admin Access
            </h1>
            <p className="text-center text-gray-600 mb-6">
              Document Management Portal
            </p>

            <form onSubmit={handleLogin}>
              <div className="mb-4">
                <label
                  htmlFor="password"
                  className="block text-sm font-medium text-gray-700 mb-2"
                >
                  Password
                </label>
                <input
  type="password"
  id="password"
  value={password}
  onChange={(e) => setPassword(e.target.value)}
  className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-gray-500 focus:border-transparent outline-none transition-all text-gray-900"
  placeholder="Enter admin password"
  autoFocus
/>
              </div>

              {error && (
                <div className="mb-4 p-3 bg-red-100 border border-red-300 text-red-800 rounded-lg text-sm">
                  {error}
                </div>
              )}

              <button
                type="submit"
                className="w-full bg-gray-700 text-white py-3 rounded-lg font-medium hover:bg-gray-800 transition-colors"
              >
                Login
              </button>
            </form>

            <div className="mt-6 p-4 bg-gray-50 rounded-lg">
              <p className="text-xs text-gray-600 text-center">
                <strong>Default Password:</strong> kora2025<br />
                <span className="text-gray-500">
                  (Change this in the code!)
                </span>
              </p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-100 p-4">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="mb-6 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <button
              onClick={() => router.push("/")}
              className="flex items-center gap-2 px-4 py-2 bg-white text-gray-700 rounded-lg hover:bg-gray-50 transition-colors shadow"
            >
              <FaArrowLeft />
              <span>Back to Chat</span>
            </button>

            <h1 className="text-2xl font-bold text-gray-800">
              Document Management
            </h1>
          </div>

          <button
            onClick={handleLogout}
            className="px-4 py-2 bg-red-500 text-white rounded-lg hover:bg-red-600 transition-colors shadow"
          >
            Logout
          </button>
        </div>

        {/* Document Manager */}
        <div className="bg-white rounded-lg shadow-lg p-6">
          <DocumentManager />
        </div>

        {/* Info Box */}
        <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
          <h3 className="font-semibold text-blue-900 mb-2">ℹ️ Admin Features</h3>
          <ul className="text-sm text-blue-800 space-y-1">
            <li>• Upload new policy documents (PDF only, max 10MB)</li>
            <li>• Delete outdated documents</li>
            <li>• Reinitialize RAG agent after changes</li>
            <li>• Changes take effect immediately for all users</li>
          </ul>
        </div>
      </div>
    </div>
  );
}