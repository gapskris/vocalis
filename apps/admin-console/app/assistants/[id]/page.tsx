"use client";

import { useEffect, useState, use } from "react";
import { useRouter } from "next/navigation";
import { 
  Settings, 
  Mic, 
  Volume2, 
  Save, 
  ArrowLeft, 
  Play, 
  Cpu, 
  Zap,
  Info
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";

interface Assistant {
  id: number;
  name: string;
  description: string;
  system_prompt: string;
  stt_vad_threshold: number;
  stt_vad_min_speech_ms: number;
  voice_barge_in_enabled: boolean;
  tts_provider: string;
  tts_voice_id: string;
}

export default function AssistantDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const resolvedParams = use(params);
  const assistantId = resolvedParams.id;
  const router = useRouter();
  const [assistant, setAssistant] = useState<Assistant | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [activeTab, setActiveTab] = useState("general");
  const [previewLoading, setPreviewLoading] = useState(false);
  const [hardwareStatus, setHardwareStatus] = useState<"gpu" | "cpu" | "loading">("loading");

  const BFF = process.env.NEXT_PUBLIC_BFF_URL ?? "http://localhost:8003";

  useEffect(() => {
    async function fetchData() {
      try {
        const [botRes, healthRes] = await Promise.all([
          fetch(`${BFF}/api/bots/${assistantId}`),
          fetch(`${BFF}/api/voice/health`)
        ]);
        
        if (botRes.ok) {
          const data = await botRes.json();
          setAssistant(data);
        }

        if (healthRes.ok) {
          const health = await healthRes.json();
          setHardwareStatus(health.stt?.device === "cuda" || health.tts?.device === "cuda" ? "gpu" : "cpu");
        }
      } catch (error) {
        console.error("Failed to fetch assistant data:", error);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, [assistantId, BFF]);

  const handleSave = async () => {
    if (!assistant) return;
    setSaving(true);
    try {
      const res = await fetch(`${BFF}/api/bots/${assistantId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(assistant),
      });
      if (res.ok) {
        // Show success toast or notification
      }
    } finally {
      setSaving(false);
    }
  };

  const handleTestVoice = async () => {
    setPreviewLoading(true);
    try {
      const res = await fetch(`${BFF}/api/voice/greeting?bot_id=${assistantId}`);
      if (res.ok) {
        const data = await res.json();
        if (data.audio) {
          const audio = new Audio(`data:audio/wav;base64,${data.audio}`);
          audio.play();
        }
      }
    } finally {
      setPreviewLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-gray-50/50">
        <div className="animate-pulse flex flex-col items-center">
          <div className="h-12 w-12 bg-blue-100 rounded-full mb-4" />
          <div className="h-4 w-32 bg-gray-200 rounded" />
        </div>
      </div>
    );
  }

  if (!assistant) return <div>Assistant not found.</div>;

  return (
    <div className="max-w-5xl mx-auto p-6 space-y-8 animate-in fade-in duration-500">
      {/* Header Area */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" onClick={() => router.push("/assistants")}>
            <ArrowLeft className="h-5 w-5" />
          </Button>
          <div>
            <h1 className="text-3xl font-bold tracking-tight text-gray-900">{assistant.name}</h1>
            <p className="text-gray-500">Configure your voice intelligence and AI settings</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <div className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium border ${
            hardwareStatus === "gpu" ? "bg-indigo-50 text-indigo-700 border-indigo-200" : "bg-orange-50 text-orange-700 border-orange-200"
          }`}>
            {hardwareStatus === "gpu" ? <Zap className="h-3 w-3 fill-current" /> : <Cpu className="h-3 w-3" />}
            {hardwareStatus === "gpu" ? "GPU Accelerated" : "CPU Fallback"}
          </div>
          <Button onClick={handleSave} disabled={saving} className="bg-blue-600 hover:bg-blue-700 text-white shadow-lg shadow-blue-200 px-6 transform transition active:scale-95">
            {saving ? "Saving..." : "Save Changes"}
            <Save className="ml-2 h-4 w-4" />
          </Button>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div className="flex border-b border-gray-200 bg-white/50 backdrop-blur-sm sticky top-0 z-10">
        <button
          onClick={() => setActiveTab("general")}
          className={`px-6 py-4 text-sm font-medium transition-all relative ${
            activeTab === "general" ? "text-blue-600" : "text-gray-500 hover:text-gray-700"
          }`}
        >
          <div className="flex items-center gap-2">
            <Settings className="h-4 w-4" />
            General
          </div>
          {activeTab === "general" && <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-blue-600 rounded-full" />}
        </button>
        <button
          onClick={() => setActiveTab("voice")}
          className={`px-6 py-4 text-sm font-medium transition-all relative ${
            activeTab === "voice" ? "text-blue-600" : "text-gray-500 hover:text-gray-700"
          }`}
        >
          <div className="flex items-center gap-2">
            <Mic className="h-4 w-4" />
            Voice & STT
          </div>
          {activeTab === "voice" && <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-blue-600 rounded-full" />}
        </button>
        <button
          onClick={() => setActiveTab("tts")}
          className={`px-6 py-4 text-sm font-medium transition-all relative ${
            activeTab === "tts" ? "text-blue-600" : "text-gray-500 hover:text-gray-700"
          }`}
        >
          <div className="flex items-center gap-2">
            <Volume2 className="h-4 w-4" />
            Text-to-Speech
          </div>
          {activeTab === "tts" && <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-blue-600 rounded-full" />}
        </button>
      </div>

      <div className="grid gap-6">
        {activeTab === "general" && (
          <Card className="border-gray-200 shadow-sm overflow-hidden border-0 bg-white ring-1 ring-gray-100">
            <CardHeader className="bg-gray-50/50">
              <CardTitle>Core Assistant Identity</CardTitle>
              <CardDescription>Update name and system-level prompt behaviors.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4 pt-6">
              <div className="space-y-2">
                <Label htmlFor="name">Assistant Name</Label>
                <Input
                  id="name"
                  value={assistant.name}
                  onChange={(e) => setAssistant({ ...assistant, name: e.target.value })}
                  placeholder="e.g. Patient Care Agent"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="description">Description (Internal)</Label>
                <Input
                  id="description"
                  value={assistant.description}
                  onChange={(e) => setAssistant({ ...assistant, description: e.target.value })}
                  placeholder="Briefly describe what this bot does..."
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="prompt">System Prompt</Label>
                <textarea
                  id="prompt"
                  className="flex min-h-[160px] w-full rounded-md border border-gray-200 bg-transparent px-3 py-2 text-sm shadow-sm placeholder:text-gray-500 focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-blue-500"
                  value={assistant.system_prompt}
                  onChange={(e) => setAssistant({ ...assistant, system_prompt: e.target.value })}
                />
              </div>
            </CardContent>
          </Card>
        )}

        {activeTab === "voice" && (
          <div className="grid md:grid-cols-2 gap-6">
            <Card className="border-gray-200 shadow-sm border-0 bg-white ring-1 ring-gray-100">
              <CardHeader className="bg-gray-50/50">
                <CardTitle>VAD Thresholds</CardTitle>
                <CardDescription>Sensitivity settings for Voice Activity Detection.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-6 pt-6">
                <div className="space-y-4">
                  <div className="flex justify-between items-center text-sm font-medium">
                    <Label>Sensitivity (Threshold)</Label>
                    <span className="text-blue-600 bg-blue-50 px-2 py-0.5 rounded">{assistant.stt_vad_threshold}</span>
                  </div>
                  <input
                    type="range"
                    min="0.1"
                    max="0.9"
                    step="0.05"
                    className="w-full h-1.5 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
                    value={assistant.stt_vad_threshold}
                    onChange={(e) => setAssistant({ ...assistant, stt_vad_threshold: parseFloat(e.target.value) })}
                  />
                  <p className="text-[11px] text-gray-400">Lower values make the bot more sensitive to quiet voices. Higher values ignore background noise.</p>
                </div>

                <div className="space-y-4">
                  <div className="flex justify-between items-center text-sm font-medium">
                    <Label>Minimum Speech (ms)</Label>
                    <span className="text-blue-600 bg-blue-50 px-2 py-0.5 rounded">{assistant.stt_vad_min_speech_ms}ms</span>
                  </div>
                  <input
                    type="range"
                    min="100"
                    max="1000"
                    step="50"
                    className="w-full h-1.5 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
                    value={assistant.stt_vad_min_speech_ms}
                    onChange={(e) => setAssistant({ ...assistant, stt_vad_min_speech_ms: parseInt(e.target.value) })}
                  />
                  <p className="text-[11px] text-gray-400">Filtering out coughs or short noises. Default is 250ms.</p>
                </div>
              </CardContent>
            </Card>

            <Card className="border-gray-200 shadow-sm border-0 bg-white ring-1 ring-gray-100">
              <CardHeader className="bg-gray-50/50">
                <CardTitle>Barge-In Behavior</CardTitle>
                <CardDescription>Determine how the bot reacts when interrupted.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4 pt-6">
                <div className="flex items-center justify-between p-4 rounded-lg bg-gray-50 border border-gray-100">
                  <div className="space-y-0.5">
                    <Label className="text-base">Enable Barge-In</Label>
                    <p className="text-sm text-gray-500">Allow users to interrupt the AI response.</p>
                  </div>
                  <div 
                    onClick={() => setAssistant({ ...assistant, voice_barge_in_enabled: !assistant.voice_barge_in_enabled })}
                    className={`w-12 h-6 flex items-center rounded-full p-1 cursor-pointer transition-colors ${
                      assistant.voice_barge_in_enabled ? "bg-blue-600" : "bg-gray-300"
                    }`}
                  >
                    <div className={`bg-white w-4 h-4 rounded-full shadow-md transform transition-transform ${
                      assistant.voice_barge_in_enabled ? "translate-x-6" : "translate-x-0"
                    }`} />
                  </div>
                </div>
                <div className="p-4 rounded-lg border border-orange-100 bg-orange-50/30 flex gap-4">
                  <Info className="h-5 w-5 text-orange-500 shrink-0" />
                  <p className="text-xs text-orange-700 leading-relaxed">
                    Barge-in requires high STT performance. If running on CPU Fallback, interruptions might feel delayed.
                  </p>
                </div>
              </CardContent>
            </Card>
          </div>
        )}

        {activeTab === "tts" && (
          <div className="grid md:grid-cols-3 gap-6">
            <Card className="md:col-span-2 border-gray-200 shadow-sm border-0 bg-white ring-1 ring-gray-100">
              <CardHeader className="bg-gray-50/50">
                <CardTitle>Speech Engine Configuration</CardTitle>
                <CardDescription>Select the underlying synthesis technology.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-6 pt-6">
                <div className="grid grid-cols-2 gap-4">
                  <div 
                    onClick={() => setAssistant({ ...assistant, tts_provider: "piper" })}
                    className={`p-4 rounded-xl border-2 cursor-pointer transition-all ${
                      assistant.tts_provider === "piper" ? "border-blue-500 bg-blue-50/50" : "border-gray-100 hover:border-gray-200 grayscale opacity-60"
                    }`}
                  >
                    <div className="font-bold text-lg mb-1">Piper (Fast)</div>
                    <p className="text-xs text-gray-500">Ultra-low latency, reliable, great for standard agents.</p>
                  </div>
                  <div 
                    onClick={() => setAssistant({ ...assistant, tts_provider: "xtts" })}
                    className={`p-4 rounded-xl border-2 cursor-pointer transition-all ${
                      assistant.tts_provider === "xtts" ? "border-indigo-500 bg-indigo-50/50" : "border-gray-100 hover:border-gray-200 grayscale opacity-60"
                    }`}
                  >
                    <div className="font-bold text-lg mb-1 flex items-center gap-2">
                      Coqui XTTS v2
                      <span className="text-[10px] bg-indigo-600 text-white px-1.5 py-0.5 rounded">GPU</span>
                    </div>
                    <p className="text-xs text-gray-500">Highest quality, emotion, clone support. Requires GPU.</p>
                  </div>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="voice_id">Voice ID / Speaker Name</Label>
                  <Input 
                    id="voice_id" 
                    value={assistant.tts_voice_id || ""} 
                    onChange={(e) => setAssistant({ ...assistant, tts_voice_id: e.target.value })}
                    placeholder="e.g. en_US-lessac-medium or lucy_cloned"
                  />
                  <p className="text-xs text-gray-400 italic">Enter a valid voice identifier recognized by the selected provider.</p>
                </div>
              </CardContent>
            </Card>

            <Card className="border-gray-200 shadow-sm bg-gradient-to-br from-blue-600 to-indigo-700 text-white border-0">
              <CardHeader>
                <CardTitle className="text-white">Live Preview</CardTitle>
                <CardDescription className="text-blue-100">Hear your assistant's actual voice.</CardDescription>
              </CardHeader>
              <CardContent className="flex flex-col items-center justify-center py-8 space-y-4">
                <div className={`h-24 w-24 rounded-full bg-white/20 flex items-center justify-center ring-4 ring-white/10 ${previewLoading ? "animate-pulse" : ""}`}>
                  <Volume2 className="h-10 w-10 text-white" />
                </div>
                <Button 
                  onClick={handleTestVoice} 
                  disabled={previewLoading || !assistant.tts_voice_id}
                  className="bg-white text-blue-700 hover:bg-blue-50 font-bold px-8 shadow-xl"
                >
                  {previewLoading ? "Synthesizing..." : "Test Voice"}
                  {!previewLoading && <Play className="ml-2 h-4 w-4 fill-current" />}
                </Button>
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </div>
  );
}
