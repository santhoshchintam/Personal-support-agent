"use client";

import React, { useState, useEffect, useRef } from "react";

interface Message {
  role: "user" | "assistant";
  content: string;
  escalated?: boolean;
  handoff_summary?: string;
}

interface Chunk {
  text: string;
  source: string;
  score: number;
}

interface Diagnostics {
  persona: string;
  confidence: number;
  reasoning: string;
  escalated: boolean;
  escalation_reason: string;
  handoff_summary?: string;
  retrieved_chunks: Chunk[];
}

interface DBStatus {
  status: string;
  chunks_count: number;
  error?: string;
}

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [threshold, setThreshold] = useState(0.40);
  const [topK, setTopK] = useState(3);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [dbStatus, setDbStatus] = useState<DBStatus | null>(null);
  
  const [diagnostics, setDiagnostics] = useState<Diagnostics | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Load API Key from local storage on mount
  useEffect(() => {
    const savedKey = localStorage.getItem("gemini_api_key");
    if (savedKey) {
      setApiKey(savedKey);
    }
    fetchDBStatus();
  }, []);

  // Sync API Key to local storage
  const handleApiKeyChange = (val: string) => {
    setApiKey(val);
    localStorage.setItem("gemini_api_key", val);
  };

  // Fetch db stats
  const fetchDBStatus = async () => {
    try {
      const res = await fetch("/api/status");
      const data = await res.json();
      setDbStatus(data);
    } catch (e) {
      console.error("Failed to fetch database status", e);
    }
  };

  // Scroll to bottom of chat
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    setErrorMsg("");
    const query = input;
    setInput("");

    // Append user message
    const userMsg: Message = { role: "user", content: query };
    setMessages((prev) => [...prev, userMsg]);
    setLoading(true);

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          query,
          api_key: apiKey || undefined,
          threshold,
          top_k: topK,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Failed to fetch response from API.");
      }

      // Add assistant message
      const assistantMsg: Message = {
        role: "assistant",
        content: data.response,
        escalated: data.escalated,
        handoff_summary: data.handoff_summary,
      };

      setMessages((prev) => [...prev, assistantMsg]);

      // Set diagnostics
      setDiagnostics({
        persona: data.persona,
        confidence: data.confidence,
        reasoning: data.reasoning,
        escalated: data.escalated,
        escalation_reason: data.escalation_reason,
        handoff_summary: data.handoff_summary,
        retrieved_chunks: data.retrieved_chunks,
      });

    } catch (err: any) {
      const errMsg = err.message || "An unknown error occurred.";
      setErrorMsg(errMsg);
      
      // Check if it looks like an API key error
      if (
        errMsg.includes("API key not valid") || 
        errMsg.includes("API_KEY_INVALID") || 
        errMsg.includes("INVALID_ARGUMENT") ||
        errMsg.includes("400")
      ) {
        setErrorMsg(
          "Invalid API Key: The Google Gemini API key is not valid. Please check that you copied the correct key from Google AI Studio and pasted it in the sidebar settings."
        );
      }
    } finally {
      setLoading(false);
      fetchDBStatus(); // update chunk counters
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100vh", padding: "15px" }}>
      <header>
        <h1 className="gradient-title">🤖 Persona-Adaptive Customer Support Agent</h1>
      </header>

      <div style={{ display: "grid", gridTemplateColumns: "300px 1fr 380px", gap: "15px", flex: 1, minHeight: 0 }}>
        
        {/* LEFT COLUMN: SETTINGS */}
        <aside className="glass-panel" style={{ display: "flex", flexDirection: "column", gap: "20px", overflowY: "auto" }}>
          <div>
            <h3 style={{ color: "var(--accent-blue)", marginBottom: "15px", fontSize: "1.1rem" }}>Settings & Configuration</h3>
            
            <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
              <label style={{ fontSize: "0.85rem", color: "var(--text-muted)", fontWeight: "bold" }}>
                GEMINI API KEY
              </label>
              <input
                type="password"
                placeholder="Paste Gemini API Key (AIzaSy...)"
                value={apiKey}
                onChange={(e) => handleApiKeyChange(e.target.value)}
                style={{
                  width: "100%",
                  padding: "10px",
                  borderRadius: "6px",
                  border: "1px solid var(--border-color)",
                  backgroundColor: "#0d1117",
                  color: "var(--text-main)",
                  outline: "none",
                }}
              />
              <p style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
                Key is stored locally in your browser. Get a free key at <a href="https://aistudio.google.com/" target="_blank" rel="noreferrer" style={{ color: "var(--accent-blue)" }}>Google AI Studio</a>.
              </p>
            </div>
          </div>

          <hr style={{ border: "0", borderTop: "1px solid var(--border-color)" }} />

          <div>
            <h4 style={{ fontSize: "0.9rem", color: "var(--text-bright)", marginBottom: "12px" }}>Threshold Limits</h4>
            
            <div style={{ display: "flex", flexDirection: "column", gap: "15px" }}>
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.8rem", marginBottom: "5px" }}>
                  <span>Escalation Threshold</span>
                  <span style={{ color: "var(--accent-blue)" }}>{threshold.toFixed(2)}</span>
                </div>
                <input
                  type="range"
                  min="0.0"
                  max="1.0"
                  step="0.05"
                  value={threshold}
                  onChange={(e) => setThreshold(parseFloat(e.target.value))}
                  style={{ width: "100%", accentColor: "var(--accent-blue)" }}
                />
              </div>

              <div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.8rem", marginBottom: "5px" }}>
                  <span>Top K retrieved chunks</span>
                  <span style={{ color: "var(--accent-purple)" }}>{topK}</span>
                </div>
                <input
                  type="range"
                  min="1"
                  max="6"
                  step="1"
                  value={topK}
                  onChange={(e) => setTopK(parseInt(e.target.value))}
                  style={{ width: "100%", accentColor: "var(--accent-purple)" }}
                />
              </div>
            </div>
          </div>

          <hr style={{ border: "0", borderTop: "1px solid var(--border-color)" }} />

          <div>
            <h4 style={{ fontSize: "0.9rem", color: "var(--text-bright)", marginBottom: "10px" }}>RAG Database Stats</h4>
            <div style={{ fontSize: "0.85rem", backgroundColor: "rgba(110, 118, 129, 0.05)", padding: "10px", borderRadius: "6px", border: "1px solid var(--border-color)" }}>
              {dbStatus ? (
                <div>
                  <p style={{ marginBottom: "5px" }}>
                    Status: <span style={{ color: dbStatus.status === "healthy" ? "#56d364" : "#ff7b72", fontWeight: "bold" }}>{dbStatus.status.toUpperCase()}</span>
                  </p>
                  <p>Indexed Chunks: <strong style={{ color: "var(--accent-blue)", fontSize: "1.1rem" }}>{dbStatus.chunks_count}</strong></p>
                </div>
              ) : (
                <p style={{ color: "var(--text-muted)" }}>Loading DB stats...</p>
              )}
            </div>
            <p style={{ fontSize: "0.75rem", color: "var(--text-muted)", marginTop: "8px" }}>
              ChromaDB index is pre-loaded on deployment to Vercel.
            </p>
          </div>
        </aside>

        {/* CENTER COLUMN: CHAT PANEL */}
        <main className="glass-panel" style={{ display: "flex", flexDirection: "column", minHeight: 0 }}>
          <h3 style={{ color: "var(--text-bright)", borderBottom: "1px solid var(--border-color)", paddingBottom: "10px", marginBottom: "15px" }}>
            Customer Support Console
          </h3>

          {/* Messages Log */}
          <div style={{ flex: 1, overflowY: "auto", display: "flex", flexDirection: "column", gap: "15px", paddingRight: "5px", marginBottom: "15px" }}>
            {messages.length === 0 ? (
              <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", height: "100%", color: "var(--text-muted)", textAlign: "center", padding: "20px" }}>
                <span style={{ fontSize: "3rem", marginBottom: "10px" }}>💬</span>
                <h4>Welcome to Support Chat</h4>
                <p style={{ fontSize: "0.85rem", marginTop: "5px", maxWidth: "400px" }}>
                  Submit queries in the input below. The agent will adapt its response tone dynamically based on your classification.
                </p>
              </div>
            ) : (
              messages.map((msg, i) => (
                <div
                  key={i}
                  style={{
                    alignSelf: msg.role === "user" ? "flex-end" : "flex-start",
                    maxWidth: "85%",
                    backgroundColor: msg.role === "user" ? "#1f6feb" : "#161b22",
                    color: "white",
                    padding: "12px 16px",
                    borderRadius: "12px",
                    border: msg.role === "user" ? "none" : "1px solid var(--border-color)",
                    boxShadow: "0 2px 8px rgba(0,0,0,0.1)",
                  }}
                >
                  <div style={{ fontWeight: "bold", fontSize: "0.75rem", color: msg.role === "user" ? "rgba(255,255,255,0.7)" : "var(--accent-blue)", marginBottom: "4px" }}>
                    {msg.role === "user" ? "CUSTOMER" : "SUPPORT AGENT"}
                  </div>
                  <div style={{ fontSize: "0.95rem", lineHeight: "1.5", whiteSpace: "pre-wrap" }}>{msg.content}</div>
                  
                  {msg.escalated && (
                    <div style={{ marginTop: "12px", padding: "10px", backgroundColor: "rgba(248, 81, 73, 0.15)", border: "1px solid var(--persona-frustrated-border)", borderRadius: "6px" }}>
                      <span style={{ color: "#ff7b72", fontWeight: "bold", fontSize: "0.8rem", display: "block", marginBottom: "5px" }}>
                        🚨 TICKET ESCALATED TO HUMAN SPECIALIST
                      </span>
                      {msg.handoff_summary && (
                        <pre style={{ fontSize: "0.75rem", backgroundColor: "#0d1117", marginTop: "5px", color: "#c9d1d9" }}>
                          <code>{msg.handoff_summary}</code>
                        </pre>
                      )}
                    </div>
                  )}
                </div>
              ))
            )}

            {loading && (
              <div style={{ alignSelf: "flex-start", backgroundColor: "#161b22", padding: "12px 16px", borderRadius: "12px", border: "1px solid var(--border-color)" }}>
                <span style={{ color: "var(--accent-blue)", fontSize: "0.9rem" }}>🤖 System analyzing and generating response...</span>
              </div>
            )}

            {errorMsg && (
              <div style={{ padding: "12px", backgroundColor: "rgba(248, 81, 73, 0.1)", border: "1px solid rgba(248, 81, 73, 0.3)", borderRadius: "6px", color: "#ff7b72", fontSize: "0.85rem" }}>
                <strong>Error:</strong> {errorMsg}
              </div>
            )}
            
            <div ref={messagesEndRef} />
          </div>

          {/* Input Form */}
          <form onSubmit={handleSubmit} style={{ display: "flex", gap: "10px" }}>
            <input
              type="text"
              placeholder="Type your support inquiry..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={loading}
              style={{
                flex: 1,
                padding: "12px",
                borderRadius: "6px",
                border: "1px solid var(--border-color)",
                backgroundColor: "#161b22",
                color: "var(--text-main)",
                outline: "none",
              }}
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              style={{
                padding: "0 24px",
                borderRadius: "6px",
                border: "none",
                backgroundColor: loading || !input.trim() ? "#21262d" : "#238636",
                color: loading || !input.trim() ? "var(--text-muted)" : "white",
                fontWeight: "bold",
                cursor: loading || !input.trim() ? "not-allowed" : "pointer",
                transition: "0.2s",
              }}
            >
              SEND
            </button>
          </form>
        </main>

        {/* RIGHT COLUMN: DIAGNOSTICS */}
        <section className="glass-panel" style={{ display: "flex", flexDirection: "column", gap: "15px", overflowY: "auto" }}>
          <h3 style={{ color: "var(--accent-purple)", borderBottom: "1px solid var(--border-color)", paddingBottom: "10px", marginBottom: "5px", fontSize: "1.1rem" }}>
            Real-time Diagnostics
          </h3>

          {diagnostics ? (
            <div style={{ display: "flex", flexDirection: "column", gap: "15px" }}>
              
              {/* Persona Classification Result */}
              <div style={{ border: "1px solid var(--border-color)", padding: "12px", borderRadius: "8px", backgroundColor: "rgba(110, 118, 129, 0.03)" }}>
                <h4 style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginBottom: "8px" }}>1. PERSONA CLASSIFICATION</h4>
                
                <div style={{ marginBottom: "10px" }}>
                  {diagnostics.persona === "Technical Expert" && (
                    <span className="badge badge-tech">Technical Expert</span>
                  )}
                  {diagnostics.persona === "Frustrated User" && (
                    <span className="badge badge-frustrated">Frustrated User</span>
                  )}
                  {diagnostics.persona === "Business Executive" && (
                    <span className="badge badge-exec">Business Executive</span>
                  )}
                </div>
                
                <p style={{ fontSize: "0.85rem", marginBottom: "8px" }}>
                  Confidence: <strong>{(diagnostics.confidence * 100).toFixed(0)}%</strong>
                </p>
                <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", lineHeight: "1.4" }}>
                  <strong>Reasoning:</strong> {diagnostics.reasoning}
                </p>
              </div>

              {/* RAG Context Retrieval Details */}
              <div style={{ border: "1px solid var(--border-color)", padding: "12px", borderRadius: "8px", backgroundColor: "rgba(110, 118, 129, 0.03)" }}>
                <h4 style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginBottom: "8px" }}>2. SEMANTIC SEARCH GROUNDING</h4>
                
                {diagnostics.retrieved_chunks.length > 0 ? (
                  <div>
                    <p style={{ fontSize: "0.85rem", marginBottom: "10px" }}>
                      Max Cosine Similarity: <strong style={{ color: "var(--accent-blue)", fontSize: "1rem" }}>
                        {diagnostics.retrieved_chunks[0].score.toFixed(4)}
                      </strong>
                    </p>
                    
                    <div style={{ display: "flex", flexDirection: "column", gap: "8px", maxHeight: "200px", overflowY: "auto", paddingRight: "3px" }}>
                      {diagnostics.retrieved_chunks.map((c, idx) => (
                        <div key={idx} style={{ padding: "8px", backgroundColor: "#0d1117", border: "1px solid var(--border-color)", borderRadius: "4px", fontSize: "0.75rem" }}>
                          <div style={{ display: "flex", justifyContent: "space-between", color: "var(--accent-purple)", marginBottom: "4px", fontWeight: "bold" }}>
                            <span>Source: {c.source}</span>
                            <span>Score: {c.score.toFixed(4)}</span>
                          </div>
                          <div style={{ color: "var(--text-main)", lineHeight: "1.3" }}>
                            {c.text}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ) : (
                  <p style={{ fontSize: "0.8rem", color: "#ff7b72" }}>No document context chunks were retrieved.</p>
                )}
              </div>

              {/* Escalation Ticket Details */}
              <div style={{ border: "1px solid var(--border-color)", padding: "12px", borderRadius: "8px", backgroundColor: "rgba(110, 118, 129, 0.03)" }}>
                <h4 style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginBottom: "8px" }}>3. ESCALATION STATUS</h4>
                
                {diagnostics.escalated ? (
                  <div>
                    <div style={{ padding: "8px", backgroundColor: "rgba(248, 81, 73, 0.1)", border: "1px solid rgba(248, 81, 73, 0.3)", borderRadius: "4px", color: "#ff7b72", fontSize: "0.8rem", marginBottom: "8px", fontWeight: "bold" }}>
                      🚨 ESCALATED TO HUMAN SPECIALIST
                    </div>
                    <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginBottom: "8px" }}>
                      <strong>Reason:</strong> {diagnostics.escalation_reason}
                    </p>
                  </div>
                ) : (
                  <div style={{ padding: "8px", backgroundColor: "rgba(86, 211, 100, 0.1)", border: "1px solid rgba(86, 211, 100, 0.3)", borderRadius: "4px", color: "#56d364", fontSize: "0.8rem", fontWeight: "bold" }}>
                    ✓ AUTONOMOUS PROCESSING
                  </div>
                )}
              </div>

            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", height: "80%", color: "var(--text-muted)", textAlign: "center", padding: "10px" }}>
              <span style={{ fontSize: "2rem", marginBottom: "8px" }}>📊</span>
              <p style={{ fontSize: "0.8rem" }}>
                Submit a customer query to inspect real-time classification, similarity vectors, and grounding contexts.
              </p>
            </div>
          )}
        </section>

      </div>
    </div>
  );
}
