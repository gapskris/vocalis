"use client";

import React, { useState } from "react";

export default function ToolsSandbox() {
    const [result, setResult] = useState<string | null>(null);
    const [loading, setLoading] = useState(false);

    const simulateTool = async (toolName: string, kwargs: dict) => {
        setLoading(true);
        setResult(null);
        try {
            const response = await fetch("http://localhost:8000/api/tools/simulate", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ tool_name: toolName, kwargs })
            });
            const data = await response.json();
            setResult(data.result || JSON.stringify(data));
        } catch (error) {
            setResult("Error invoking tool: " + String(error));
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="p-8 max-w-6xl mx-auto dark:bg-slate-900 min-h-screen text-slate-100 font-sans">
            <h1 className="text-3xl font-bold mb-2">Vocalis Institutional-Elite: Tool Sandbox</h1>
            <p className="text-slate-400 mb-8 border-b border-slate-700 pb-4">
                Execute and verify the isolated &quot;Doer&quot; tools explicitly, bypassing the LLM LangGraph reasoning loop.
                Action Bus tools (Dangerous) vs Direct Invoke (Safe) are separated by domain.
            </p>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
            
                {/* HITL Tools */}
                <div className="bg-slate-800 p-6 rounded border border-slate-700">
                    <h2 className="text-xl font-bold mb-4 text-emerald-400">A. HITL Escalation</h2>
                    <button 
                        disabled={loading}
                        onClick={() => simulateTool("escalate_to_human_sync", { reason: "User asked for help", transcript_summary: "Wants to talk to human" })}
                        className="w-full bg-emerald-600 hover:bg-emerald-500 text-white p-2 rounded mb-2 transition"
                    >
                        [Sync] Create Minor Ticket
                    </button>
                    <button 
                        disabled={loading}
                        onClick={() => simulateTool("escalate_to_human_async", { reason: "Angry customer", transcript_summary: "Swearing and demanding manager" })}
                        className="w-full bg-red-600 hover:bg-red-500 text-white p-2 rounded transition"
                    >
                        [Async Action Bus] Trigger PagerDuty Lock
                    </button>
                </div>

                {/* Calendar Tools */}
                <div className="bg-slate-800 p-6 rounded border border-slate-700">
                    <h2 className="text-xl font-bold mb-4 text-blue-400">B. Calendaring & Scheduling</h2>
                    <button 
                        disabled={loading}
                        onClick={() => simulateTool("check_calendar_availability", { date: "Next Friday", attendees: ["ceo@vocalis.ai"] })}
                        className="w-full bg-blue-600 hover:bg-blue-500 text-white p-2 rounded mb-2 transition"
                    >
                        Check Calendar Availability
                    </button>
                    <button 
                        disabled={loading}
                        onClick={() => simulateTool("create_calendar_invite", { title: "Urgent Sync", date: "Next Friday", time: "10:00 AM", attendees: ["ceo@vocalis.ai"] })}
                        className="w-full bg-blue-600 hover:bg-blue-500 text-white p-2 rounded transition"
                    >
                        Push Google Meet Invite
                    </button>
                </div>

                {/* Web Search */}
                <div className="bg-slate-800 p-6 rounded border border-slate-700">
                    <h2 className="text-xl font-bold mb-4 text-purple-400">C. Web Exploration</h2>
                    <button 
                        disabled={loading}
                        onClick={() => simulateTool("search_the_web", { query: "Latest enterprise AI news" })}
                        className="w-full bg-purple-600 hover:bg-purple-500 text-white p-2 rounded transition"
                    >
                        Query Live SERP Data
                    </button>
                </div>

                {/* Cloud Ops */}
                <div className="bg-slate-800 p-6 rounded border border-slate-700 border-l-4 border-l-red-500">
                    <h2 className="text-xl font-bold mb-4 text-red-500">D. Cloud Provisioning (Dangerous)</h2>
                    <button 
                        disabled={loading}
                        onClick={() => simulateTool("provision_cloud_resource", { cloud_provider: "AWS", resource_type: "EC2 t3.large", region: "us-east-1" })}
                        className="w-full bg-red-600 hover:bg-red-500 text-white p-2 rounded transition"
                    >
                        [Action Bus] Spin up AWS Node
                    </button>
                </div>

                {/* Data Viz */}
                <div className="bg-slate-800 p-6 rounded border border-slate-700 md:col-span-2">
                    <h2 className="text-xl font-bold mb-4 text-yellow-400">E. Executive Data Viz</h2>
                    <button 
                        disabled={loading}
                        onClick={() => simulateTool("generate_analytics_chart", { metric_name: "Refund Volume", date_range: "Last 30 Days" })}
                        className="w-full bg-yellow-600 hover:bg-yellow-500 text-black font-bold p-2 rounded transition"
                    >
                        Generate Embedded Metabase Chart
                    </button>
                </div>

            </div>

            {/* Output Panel */}
            <div className="bg-black p-6 rounded font-mono text-sm border border-slate-700">
                <h3 className="text-slate-500 mb-2">// Sandbox Terminal Output</h3>
                {loading && <p className="text-slate-300 animate-pulse">Invoking tool...</p>}
                {!loading && result && <p className="text-green-400 whitespace-pre-wrap">{result}</p>}
                {!loading && !result && <p className="text-slate-600">Waiting for trigger...</p>}
            </div>

        </div>
    );
}
