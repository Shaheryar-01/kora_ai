"use client";

import { useState, useEffect } from "react";
import axios from "axios";
import { FaFilePdf, FaTrash, FaSync, FaUpload } from "react-icons/fa";

interface Document {
  filename: string;
  upload_date: string;
  size: number;
}

export default function DocumentManager() {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  useEffect(() => {
    fetchDocuments();
  }, []);

  const fetchDocuments = async () => {
  try {
    const response = await axios.get("http://localhost:8001/list_policy_documents");
    setDocuments(response.data.documents || []);
  } catch (error) {
    console.error("Error fetching documents:", error);
    showMessage("error", "Failed to fetch documents");
  } finally {
    setLoading(false);
  }
};

  const showMessage = (type: "success" | "error", text: string) => {
    setMessage({ type, text });
    setTimeout(() => setMessage(null), 5000);
  };

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      if (file.type !== "application/pdf") {
        showMessage("error", "Only PDF files are allowed");
        return;
      }
      if (file.size > 10 * 1024 * 1024) {
        showMessage("error", "File size must be less than 10MB");
        return;
      }
      setSelectedFile(file);
    }
  };

  const handleUpload = async () => {
  if (!selectedFile) return;

  setUploading(true);
  const formData = new FormData();
  formData.append("file", selectedFile);

  try {
    await axios.post("http://localhost:8001/upload_policy_document", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    showMessage("success", "Document uploaded successfully!");
    setSelectedFile(null);
    fetchDocuments();
  } catch (error: any) {
    showMessage("error", error.response?.data?.message || "Upload failed");
  } finally {
    setUploading(false);
  }
};

  const handleDelete = async (filename: string) => {
  if (!confirm(`Delete ${filename}?`)) return;

  try {
    await axios.delete(`http://localhost:8001/delete_policy_document/${filename}`);
    showMessage("success", "Document deleted successfully!");
    fetchDocuments();
  } catch (error: any) {
    showMessage("error", error.response?.data?.message || "Delete failed");
  }
};

const handleReinitialize = async () => {
  if (!confirm("Reinitialize RAG agent? This will reload all documents.")) return;

  try {
    await axios.post("http://localhost:8001/reinitialize_rag");
    showMessage("success", "RAG agent reinitialized successfully!");
  } catch (error: any) {
    showMessage("error", error.response?.data?.message || "Reinitialization failed");
  }
};


const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(2) + " KB";
    return (bytes / (1024 * 1024)).toFixed(2) + " MB";
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center p-8">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-gray-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Message Alert */}
      {message && (
        <div
          className={`p-4 rounded-lg ${
            message.type === "success"
              ? "bg-green-100 border border-green-300 text-green-800"
              : "bg-red-100 border border-red-300 text-red-800"
          }`}
        >
          {message.text}
        </div>
      )}

      {/* Upload Section */}
      <div className="border-2 border-dashed border-gray-300 rounded-lg p-6">
        <h3 className="text-lg font-semibold text-gray-800 mb-4">
          Upload New Document
        </h3>
        <div className="space-y-4">
          <input
            type="file"
            accept=".pdf"
            onChange={handleFileSelect}
            className="block w-full text-sm text-gray-600
              file:mr-4 file:py-2 file:px-4
              file:rounded-lg file:border-0
              file:text-sm file:font-semibold
              file:bg-gray-100 file:text-gray-700
              hover:file:bg-gray-200 cursor-pointer"
          />
          
          {selectedFile && (
            <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
              <span className="text-sm text-gray-700">{selectedFile.name}</span>
              <button
                onClick={handleUpload}
                disabled={uploading}
                className="flex items-center gap-2 px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:bg-gray-400 disabled:cursor-not-allowed"
              >
                <FaUpload />
                {uploading ? "Uploading..." : "Upload"}
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Documents List */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-800">
            Uploaded Documents ({documents.length})
          </h3>
          <button
            onClick={fetchDocuments}
            className="p-2 text-gray-600 hover:text-gray-800 hover:bg-gray-100 rounded-full"
            title="Refresh"
          >
            <FaSync />
          </button>
        </div>

        {documents.length === 0 ? (
          <div className="text-center p-8 bg-gray-50 rounded-lg">
            <FaFilePdf className="w-16 h-16 text-gray-300 mx-auto mb-4" />
            <p className="text-gray-500">No documents uploaded yet</p>
          </div>
        ) : (
          <div className="space-y-3">
            {documents.map((doc, index) => (
              <div
                key={index}
                className="flex items-center justify-between p-4 bg-gray-50 hover:bg-gray-100 rounded-lg border border-gray-200"
              >
                <div className="flex items-center gap-3 flex-1 min-w-0">
                  <FaFilePdf className="w-6 h-6 text-red-500 flex-shrink-0" />
                  <div className="flex-1 min-w-0">
                    <h4 className="font-medium text-gray-800 truncate">
                      {doc.filename}
                    </h4>
                    <div className="flex items-center gap-3 text-xs text-gray-500 mt-1">
                      <span>{formatFileSize(doc.size)}</span>
                      <span>•</span>
                      <span>{new Date(doc.upload_date).toLocaleDateString()}</span>
                    </div>
                  </div>
                </div>
                <button
                  onClick={() => handleDelete(doc.filename)}
                  className="p-2 text-red-500 hover:bg-red-50 rounded-lg transition-colors"
                  title="Delete"
                >
                  <FaTrash />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Reinitialize Button */}
      <div className="pt-4 border-t border-gray-200">
        <button
          onClick={handleReinitialize}
          className="w-full px-4 py-3 bg-gray-700 text-white rounded-lg hover:bg-gray-800 transition-colors font-medium"
        >
          Reinitialize RAG Agent
        </button>
        <p className="text-xs text-gray-500 mt-2 text-center">
          Click this after uploading/deleting documents to update the AI knowledge base
        </p>
      </div>
    </div>
  );
}