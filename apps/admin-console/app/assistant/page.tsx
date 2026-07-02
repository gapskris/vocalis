"use client";
import { useState, useRef, useEffect } from "react";
import { useRouter } from "next/navigation";

interface Message {
  sender: string;
  text: string;
}

export default function AssistantPage() {
  const router = useRouter();
  const LOCAL_KEY = "vocalis:assistant:convos";
  
  const [messages, setMessages] = useState<Message[]>(() => {
    if (typeof window !== "undefined") {
      try {
        const raw = localStorage.getItem(LOCAL_KEY);
        if (raw) return JSON.parse(raw);
      } catch {}
    }
    return [{ sender: "bot", text: "Hi! I am Vocalis AI. How can I help you today?" }];
  });

  const [input, setInput] = useState("");
  const [uploadUrl, setUploadUrl] = useState("");
  const [uploading, setUploading] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [deidentifyActive, setDeidentifyActive] = useState(true);
  const [showComplianceBadge, setShowComplianceBadge] = useState(false);
  
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (messagesEndRef.current) {
      messagesEndRef.current.scrollIntoView({ behavior: "smooth" });
    }
    if (typeof window !== "undefined") {
      try {
        localStorage.setItem(LOCAL_KEY, JSON.stringify(messages));
      } catch {}
    }
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim()) return;
    const userMsg = { sender: "user", text: input };
    setMessages((msgs: Message[]) => [...msgs, userMsg]);
    setInput("");
    try {
      const res = await fetch("/api/rag_llm", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: input }),
      });
      const data = await res.json();
      let answer = "(No response)";
      if (data && typeof data.answer === "string") {
        answer = data.answer;
      } else if (typeof data === "string" && data.trim().startsWith('{')) {
        try {
          const parsed = JSON.parse(data);
          if (parsed && typeof parsed.answer === 'string') {
            answer = parsed.answer;
          } else {
            answer = data;
          }
        } catch {
          answer = data;
        }
      } else if (typeof data === "string") {
        answer = data;
      }
      if (typeof answer === "string") {
        answer = answer.replace(/^\s*answer\s*:?\s*/i, "");
      }
      setMessages((msgs: Message[]) => [
        ...msgs,
        { sender: "bot", text: answer },
      ]);
    } catch {
      setMessages((msgs: Message[]) => [
        ...msgs,
        { sender: "bot", text: "Sorry, there was an error." },
      ]);
    }
  };

  const handleUploadUrl = async () => {
    if (!uploadUrl.trim()) return;
    setUploading(true);
    const form = new FormData();
    form.append("url", uploadUrl);
    form.append("bot_id", "1");
    try {
      const res = await fetch("/api/upload", {
        method: "POST",
        body: form,
      });
      const data = await res.json();
      setMessages((msgs: Message[]) => [
        ...msgs,
        { sender: "bot", text: data.message || "Upload complete." },
      ]);
    } catch {
      setMessages((msgs: Message[]) => [
        ...msgs,
        { sender: "bot", text: "Upload failed." },
      ]);
    }
    setUploading(false);
    setUploadUrl("");
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || files.length === 0) {
      setSelectedFile(null);
      setShowComplianceBadge(false);
      return;
    }
    const file = files[0];
    setSelectedFile(file);
    
    const ext = file.name.substring(file.name.lastIndexOf(".")).toLowerCase();
    if (ext === ".dcm" || ext === ".dicom" || ext === ".png" || ext === ".jpg" || ext === ".jpeg") {
      setShowComplianceBadge(true);
    } else {
      setShowComplianceBadge(false);
    }
  };

  const isMedicalFile = selectedFile && (() => {
    const ext = selectedFile.name.substring(selectedFile.name.lastIndexOf(".")).toLowerCase();
    return ext === ".dcm" || ext === ".dicom" || ext === ".png" || ext === ".jpg" || ext === ".jpeg";
  })();

  const handleUploadFile = async () => {
    if (!selectedFile) return;
    setUploading(true);
    const form = new FormData();
    form.append("file", selectedFile);
    form.append("bot_id", "1");
    form.append("deidentify_pixels", deidentifyActive ? "true" : "false");
    
    const uploadStartText = isMedicalFile
      ? `🛡️ [HIPAA Compliance] Starting de-identification pipeline for medical image "${selectedFile.name}"... Redacting patient tags and pixel headers.`
      : `Uploading file "${selectedFile.name}"...`;
      
    setMessages((msgs) => [...msgs, { sender: "bot", text: uploadStartText }]);
    
    try {
      const res = await fetch("/api/upload", {
        method: "POST",
        body: form,
      });
      const data = await res.json();
      let msgText = "";
      if (res.ok && data.status === "success") {
        const fileResult = data.results && data.results[0];
        msgText = fileResult?.status === "processing" 
          ? `Ingestion task successfully spawned! Patient metadata and pixel arrays are secured. Task ID: ${fileResult.task_id}`
          : `File upload complete! Data indexed successfully.`;
      } else {
        msgText = `File upload failed: ${data.detail || data.error || "Unknown error"}`;
      }
      setMessages((msgs) => [
        ...msgs,
        { sender: "bot", text: msgText },
      ]);
    } catch {
      setMessages((msgs) => [
        ...msgs,
        { sender: "bot", text: "File upload failed." },
      ]);
    }
    setUploading(false);
    setSelectedFile(null);
    setShowComplianceBadge(false);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const clearChatHistory = () => {
    setMessages([{ sender: "bot", text: "Hi! Chat history cleared. How can I assist you?" }]);
    if (typeof window !== "undefined") {
      try {
        localStorage.removeItem(LOCAL_KEY);
      } catch {}
    }
  };

  return (
    <div style={{
      width: '100%',
      minHeight: '100vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      background: 'linear-gradient(135deg, #0F172A 0%, #1E1B4B 50%, #0F172A 100%)',
      padding: '24px',
      fontFamily: 'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
    }}>
      <div style={{
        width: '100%',
        maxWidth: '960px',
        background: 'rgba(30, 41, 59, 0.7)',
        backdropFilter: 'blur(16px)',
        border: '1px solid rgba(255, 255, 255, 0.08)',
        borderRadius: '24px',
        boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.5), 0 0 40px rgba(99, 102, 241, 0.1)',
        padding: '32px',
        display: 'flex',
        flexDirection: 'column',
        gap: '24px'
      }}>
        {/* Header */}
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", borderBottom: '1px solid rgba(255, 255, 255, 0.08)', paddingBottom: '20px' }}>
          <div style={{ display: "flex", alignItems: "center", gap: '16px' }}>
            <button
              onClick={() => router.push("/")}
              style={{
                background: "rgba(255, 255, 255, 0.05)",
                color: "#E2E8F0",
                border: "1px solid rgba(255, 255, 255, 0.1)",
                borderRadius: "12px",
                padding: "8px 16px",
                fontSize: "14px",
                fontWeight: 600,
                cursor: "pointer",
                transition: "all 0.2s ease"
              }}
              onMouseOver={(e) => { e.currentTarget.style.background = 'rgba(255, 255, 255, 0.1)'; }}
              onMouseOut={(e) => { e.currentTarget.style.background = 'rgba(255, 255, 255, 0.05)'; }}
            >
              ← Back
            </button>
            <div style={{ display: 'flex', flexDirection: 'column' }}>
              <div style={{ fontSize: '24px', fontWeight: 800, letterSpacing: '-0.025em', color: '#FFF', display: 'flex', alignItems: 'center', gap: '8px' }}>
                Vocalis AI <span style={{ fontSize: '11px', background: 'linear-gradient(90deg, #4F46E5, #06B6D4)', padding: '2px 8px', borderRadius: '20px', color: '#FFF', fontWeight: 600, textTransform: 'uppercase' }}>V2</span>
              </div>
              <div style={{ fontSize: '13px', color: '#94A3B8' }}>AI Assistant Console & Medical De-identification Hub</div>
            </div>
          </div>
          <button
            onClick={clearChatHistory}
            style={{
              background: "transparent",
              color: "#94A3B8",
              border: "1px solid rgba(255, 255, 255, 0.08)",
              borderRadius: "12px",
              padding: "8px 16px",
              fontSize: "13px",
              cursor: "pointer",
              transition: "all 0.2s ease"
            }}
            onMouseOver={(e) => { e.currentTarget.style.color = '#F1F5F9'; e.currentTarget.style.background = 'rgba(239, 68, 68, 0.1)'; e.currentTarget.style.borderColor = 'rgba(239, 68, 68, 0.2)'; }}
            onMouseOut={(e) => { e.currentTarget.style.color = '#94A3B8'; e.currentTarget.style.background = 'transparent'; e.currentTarget.style.borderColor = 'rgba(255, 255, 255, 0.08)'; }}
          >
            Clear History
          </button>
        </div>

        {/* Content Grid */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.2fr', gap: '24px', minHeight: '480px' }}>
          
          {/* Left Panel: Upload Controllers */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
            
            {/* Link Crawler Section */}
            <div style={{
              background: 'rgba(15, 23, 42, 0.4)',
              border: '1px solid rgba(255, 255, 255, 0.05)',
              borderRadius: '16px',
              padding: '20px',
              display: 'flex',
              flexDirection: 'column',
              gap: '12px'
            }}>
              <div style={{ fontSize: '14px', fontWeight: 600, color: '#F1F5F9' }}>Web Knowledge Crawler</div>
              <div style={{ display: 'flex', gap: '8px' }}>
                <input
                  type="text"
                  placeholder="Paste URL (e.g. medical-wiki.org)"
                  value={uploadUrl}
                  onChange={e => setUploadUrl(e.target.value)}
                  style={{
                    flex: 1,
                    background: 'rgba(15, 23, 42, 0.6)',
                    border: '1px solid rgba(255, 255, 255, 0.1)',
                    borderRadius: '10px',
                    padding: '10px 12px',
                    fontSize: '14px',
                    color: '#FFF',
                    outline: 'none'
                  }}
                  disabled={uploading}
                />
                <button
                  onClick={handleUploadUrl}
                  style={{
                    background: 'linear-gradient(135deg, #059669 0%, #10B981 100%)',
                    color: '#fff',
                    border: 'none',
                    borderRadius: '10px',
                    padding: '0 16px',
                    fontSize: '14px',
                    fontWeight: 600,
                    cursor: 'pointer',
                    opacity: uploading ? 0.6 : 1
                  }}
                  disabled={uploading}
                >
                  Index
                </button>
              </div>
            </div>

            {/* Document / Medical Scan Upload Section */}
            <div style={{
              background: 'rgba(15, 23, 42, 0.4)',
              border: '1px solid rgba(255, 255, 255, 0.05)',
              borderRadius: '16px',
              padding: '20px',
              display: 'flex',
              flexDirection: 'column',
              gap: '16px'
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div style={{ fontSize: '14px', fontWeight: 600, color: '#F1F5F9' }}>Upload Scan or Document</div>
                <span style={{ fontSize: '11px', color: '#64748B' }}>Supports PDF, DICOM, PNG, JPG</span>
              </div>

              {/* Styled Custom File Uploader */}
              <div 
                onClick={() => !uploading && fileInputRef.current?.click()}
                style={{
                  border: selectedFile ? '2px solid #6366F1' : '2px dashed rgba(255, 255, 255, 0.15)',
                  borderRadius: '12px',
                  padding: '24px 16px',
                  textAlign: 'center',
                  cursor: uploading ? 'not-allowed' : 'pointer',
                  background: selectedFile ? 'rgba(99, 102, 241, 0.04)' : 'rgba(15, 23, 42, 0.2)',
                  transition: 'all 0.2s ease',
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  gap: '8px'
                }}
                onMouseOver={(e) => { if(!selectedFile && !uploading) e.currentTarget.style.borderColor = 'rgba(255, 255, 255, 0.3)'; }}
                onMouseOut={(e) => { if(!selectedFile && !uploading) e.currentTarget.style.borderColor = 'rgba(255, 255, 255, 0.15)'; }}
              >
                <div style={{ fontSize: '28px' }}>{selectedFile ? '📄' : '📁'}</div>
                <div style={{ fontSize: '13px', fontWeight: 500, color: selectedFile ? '#E2E8F0' : '#94A3B8' }}>
                  {selectedFile ? selectedFile.name : 'Select file to ingest'}
                </div>
                {selectedFile && (
                  <div style={{ fontSize: '11px', color: '#64748B' }}>
                    {(selectedFile.size / 1024).toFixed(1)} KB
                  </div>
                )}
                <input
                  type="file"
                  ref={fileInputRef}
                  onChange={handleFileChange}
                  disabled={uploading}
                  style={{ display: 'none' }}
                />
              </div>

              {/* Dynamic HIPAA Compliance Shield */}
              {showComplianceBadge && (
                <div style={{
                  background: 'rgba(99, 102, 241, 0.08)',
                  border: '1px solid rgba(99, 102, 241, 0.25)',
                  borderRadius: '12px',
                  padding: '16px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '12px',
                  animation: 'pulse 2s infinite ease-in-out'
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#818CF8', fontSize: '13px', fontWeight: 600 }}>
                    <span style={{ fontSize: '16px' }}>🛡️</span> HIPAA Safe Harbor Shield Active
                  </div>
                  <div style={{ fontSize: '11px', color: '#94A3B8', lineHeight: 1.4 }}>
                    Medical file detected. Safe Harbor strips all clinical metadata and hashes Patient ID.
                  </div>
                  
                  {/* Pixel Redaction Toggle */}
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderTop: '1px solid rgba(255, 255, 255, 0.05)', paddingTop: '10px', marginTop: '4px' }}>
                    <span style={{ fontSize: '11px', color: '#CBD5E1', fontWeight: 500 }}>AI Pixel-Level Redaction (OCR)</span>
                    <button
                      onClick={() => setDeidentifyActive(!deidentifyActive)}
                      style={{
                        width: '42px',
                        height: '22px',
                        borderRadius: '20px',
                        background: deidentifyActive ? '#4F46E5' : '#475569',
                        border: 'none',
                        cursor: 'pointer',
                        position: 'relative',
                        transition: 'background-color 0.2s',
                        padding: 0
                      }}
                      title="Toggle AI Pixel-Level Redaction"
                      placeholder="Toggle AI Pixel-Level Redaction"
                    >
                      <div style={{
                        width: '16px',
                        height: '16px',
                        borderRadius: '50%',
                        background: '#FFF',
                        position: 'absolute',
                        top: '3px',
                        left: deidentifyActive ? '23px' : '3px',
                        transition: 'left 0.2s'
                      }} />
                    </button>
                  </div>
                </div>
              )}

              {/* Upload trigger button */}
              {selectedFile && (
                <button
                  onClick={handleUploadFile}
                  disabled={uploading}
                  style={{
                    background: 'linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%)',
                    color: '#fff',
                    border: 'none',
                    borderRadius: '10px',
                    padding: '12px 16px',
                    fontSize: '14px',
                    fontWeight: 600,
                    cursor: 'pointer',
                    boxShadow: '0 4px 12px rgba(99, 102, 241, 0.25)',
                    opacity: uploading ? 0.6 : 1,
                    transition: 'all 0.2s'
                  }}
                  onMouseOver={(e) => { if (!uploading) e.currentTarget.style.transform = 'translateY(-1px)'; }}
                  onMouseOut={(e) => { if (!uploading) e.currentTarget.style.transform = 'translateY(0)'; }}
                >
                  {uploading ? 'Processing File...' : 'Upload & Process Ingestion'}
                </button>
              )}
            </div>
          </div>

          {/* Right Panel: Chat Area */}
          <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
            {/* Messages container */}
            <div style={{
              flex: 1,
              background: 'rgba(15, 23, 42, 0.3)',
              border: '1px solid rgba(255, 255, 255, 0.05)',
              borderRadius: '16px',
              padding: '20px',
              display: 'flex',
              flexDirection: 'column',
              gap: '12px',
              overflowY: 'auto',
              maxHeight: '400px',
              minHeight: '400px'
            }}>
              {messages.map((msg, i) => (
                <div key={i} style={{
                  display: 'flex',
                  justifyContent: msg.sender === 'user' ? 'flex-end' : 'flex-start',
                  width: '100%'
                }}>
                  <div style={{
                    maxWidth: '85%',
                    padding: '10px 16px',
                    borderRadius: '12px',
                    fontSize: '14px',
                    lineHeight: '1.5',
                    wordBreak: 'break-word',
                    background: msg.sender === 'user' 
                      ? 'linear-gradient(135deg, #4F46E5 0%, #3B82F6 100%)' 
                      : 'rgba(255, 255, 255, 0.05)',
                    color: msg.sender === 'user' ? '#FFF' : '#E2E8F0',
                    border: msg.sender === 'user' ? 'none' : '1px solid rgba(255, 255, 255, 0.05)'
                  }}>
                    {msg.text}
                  </div>
                </div>
              ))}
              <div ref={messagesEndRef} />
            </div>

            {/* Input Form */}
            <div style={{ display: 'flex', gap: '8px', marginTop: '16px' }}>
              <textarea
                value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                rows={2}
                placeholder="Ask Vocalis AI about indexed scans or procedures..."
                style={{
                  flex: 1,
                  resize: 'none',
                  background: 'rgba(15, 23, 42, 0.6)',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  borderRadius: '12px',
                  padding: '12px',
                  fontSize: '14px',
                  color: '#FFF',
                  outline: 'none',
                  lineHeight: '1.4'
                }}
              />
              <button
                onClick={handleSend}
                style={{
                  background: 'linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%)',
                  color: '#fff',
                  border: 'none',
                  borderRadius: '12px',
                  padding: '0 24px',
                  fontSize: '14px',
                  fontWeight: 600,
                  cursor: 'pointer',
                  boxShadow: '0 4px 12px rgba(99, 102, 241, 0.25)'
                }}
              >
                Send
              </button>
            </div>
          </div>

        </div>
      </div>
    </div>
  );
}
