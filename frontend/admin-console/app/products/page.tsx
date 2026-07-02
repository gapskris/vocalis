"use client";
import { useState, useRef, useEffect } from 'react';
import { Upload, FileText, CheckCircle2, AlertCircle, ShoppingBag, Trash2, ArrowRight } from 'lucide-react';
import { fetchWithAuth } from '@/lib/api';
import { useDesignSystem } from '../context/DesignSystemContext';

export default function ProductsPage() {
  const { designMode, theme } = useDesignSystem();
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [status, setStatus] = useState<{ type: 'success' | 'error'; message: string } | null>(null);
  const [assistants, setAssistants] = useState<{ id: string; name: string }[]>([]);
  const [selectedAssistant, setSelectedAssistant] = useState('');
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    // Fetch assistants for the dropdown
    async function fetchAssistants() {
      try {
        const res = await fetchWithAuth('/api/proxy/api/tenant/bots');
        if (res.ok) {
          const data = await res.json();
          setAssistants(data.map((b: any) => ({ id: b.id.toString(), name: b.name })));
          if (data.length > 0) setSelectedAssistant(data[0].id.toString());
        }
      } catch (err) {
        console.error("Failed to fetch assistants", err);
      }
    }
    fetchAssistants();
  }, []);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const selected = e.target.files[0];
      if (selected.name.endsWith('.csv') || selected.name.endsWith('.json')) {
        setFile(selected);
        setStatus(null);
      } else {
        setStatus({ type: 'error', message: 'Please upload a .csv or .json file.' });
      }
    }
  };

  const handleUpload = async () => {
    if (!file || !selectedAssistant) return;
    setUploading(true);
    setStatus(null);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('tenant_id', selectedAssistant);

    try {
      // In a real environment, this would call the RAG Service /ingest_products endpoint
      const response = await fetchWithAuth('/api/proxy/api/ingest_products', {
        method: 'POST',
        body: formData,
      });

      if (response.ok) {
        setStatus({ type: 'success', message: `Catalog '${file.name}' uploaded successfully and is being indexed.` });
        setFile(null);
        if (fileInputRef.current) fileInputRef.current.value = '';
      } else {
        const err = await response.json();
        setStatus({ type: 'error', message: err.message || 'Upload failed.' });
      }
    } catch (error) {
      setStatus({ type: 'error', message: 'Failed to connect to the ingestion service.' });
    } finally {
      setUploading(false);
    }
  };

  const cardCls = `p-8 rounded-3xl border transition-all duration-300 ${
    theme === 'dark' 
      ? 'bg-slate-900/50 border-white/10 shadow-2xl shadow-blue-500/5' 
      : 'bg-white border-slate-200 shadow-xl shadow-slate-200/50'
  }`;

  return (
    <div className={`p-8 min-h-screen ${theme === 'dark' ? 'bg-slate-950 text-white' : 'bg-slate-50 text-slate-900'}`}>
      <div className="max-w-4xl mx-auto">
        <header className="mb-12">
          <div className="flex items-center gap-4 mb-3">
            <div className="p-3 bg-blue-600 rounded-2xl shadow-lg shadow-blue-600/20 text-white">
              <ShoppingBag size={24} />
            </div>
            <h1 className="text-3xl font-black tracking-tight uppercase">Inventory Catalog</h1>
          </div>
          <p className="text-slate-500 font-medium">Sync your product feed to enable AI-powered product discovery and sales.</p>
        </header>

        <div className="grid grid-cols-1 gap-8">
          {/* Upload Card */}
          <div className={cardCls}>
            <div className="flex items-center justify-between mb-8">
                <h2 className="text-lg font-bold flex items-center gap-2">
                    <ArrowRight size={18} className="text-blue-500" />
                    Ingest Product Feed
                </h2>
                <div className="flex items-center gap-2 text-[10px] uppercase font-black tracking-widest text-slate-400">
                    <span className="w-2 h-2 rounded-full bg-emerald-500"></span> Live Status
                </div>
            </div>

            <div className="space-y-6">
               <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="space-y-2">
                        <label className="text-xs font-bold uppercase tracking-widest text-slate-500 ml-1">Target Assistant</label>
                        <select 
                            value={selectedAssistant}
                            onChange={(e) => setSelectedAssistant(e.target.value)}
                            className={`w-full px-4 py-3 rounded-xl border outline-none transition-all ${
                                theme === 'dark' ? 'bg-slate-800 border-white/5 text-white focus:border-blue-500' : 'bg-slate-50 border-slate-200 text-slate-900 focus:border-blue-500'
                            }`}
                        >
                            {assistants.map(a => <option key={a.id} value={a.id}>{a.name}</option>)}
                        </select>
                    </div>

                    <div className="p-4 rounded-2xl bg-blue-50/50 border border-blue-100 flex items-start gap-3">
                        <AlertCircle size={18} className="text-blue-500 shrink-0 mt-0.5" />
                        <p className="text-[11px] leading-relaxed text-blue-700/80 font-medium">
                            Ensure your CSV includes columns for <strong>product_id, name, description, price, and image_url</strong> for high-conversion rendering.
                        </p>
                    </div>
               </div>

                {/* Dropzone */}
                <div 
                    onClick={() => fileInputRef.current?.click()}
                    className={`border-2 border-dashed rounded-3xl p-12 text-center cursor-pointer transition-all group ${
                        file 
                            ? (theme === 'dark' ? 'border-emerald-500/50 bg-emerald-500/5' : 'border-emerald-200 bg-emerald-50') 
                            : (theme === 'dark' ? 'border-white/10 hover:border-blue-500/50 hover:bg-white/5' : 'border-slate-200 hover:border-blue-500 hover:bg-slate-50')
                    }`}
                >
                    <input type="file" ref={fileInputRef} onChange={handleFileChange} hidden accept=".csv,.json" />
                    <div className="flex flex-col items-center gap-4">
                        <div className={`p-5 rounded-2xl transition-all duration-300 ${
                            file 
                                ? (theme === 'dark' ? 'bg-emerald-500 text-white shadow-xl shadow-emerald-500/20' : 'bg-emerald-500 text-white shadow-xl shadow-emerald-500/10')
                                : (theme === 'dark' ? 'bg-slate-800 text-slate-500 group-hover:bg-blue-600 group-hover:text-white group-hover:shadow-xl group-hover:shadow-blue-600/20' : 'bg-slate-100 text-slate-400 group-hover:bg-blue-600 group-hover:text-white group-hover:shadow-xl group-hover:shadow-blue-600/10')
                        }`}>
                            {file ? <CheckCircle2 size={32} /> : <Upload size={32} />}
                        </div>
                        <div>
                            <p className="text-sm font-bold">{file ? file.name : "Choose or drag product catalog"}</p>
                            <p className="text-xs text-slate-500 font-medium mt-1">Accepts UTF-8 CSV or Structured JSON Feeds</p>
                        </div>
                    </div>
                </div>

                {status && (
                    <div className={`p-4 rounded-2xl flex items-center gap-3 animate-in fade-in slide-in-from-top-2 duration-300 ${
                        status.type === 'success' ? 'bg-emerald-500/10 text-emerald-500 border border-emerald-500/20' : 'bg-red-500/10 text-red-500 border border-red-500/20'
                    }`}>
                        {status.type === 'success' ? <CheckCircle2 size={18} /> : <AlertCircle size={18} />}
                        <p className="text-[11px] font-bold tracking-wide uppercase">{status.message}</p>
                    </div>
                )}

                <button 
                  disabled={!file || uploading}
                  onClick={handleUpload}
                  className={`w-full py-4 rounded-2xl font-black uppercase tracking-widest text-sm transition-all flex items-center justify-center gap-2 shadow-lg ${
                    !file || uploading 
                        ? 'bg-slate-200 text-slate-400 cursor-not-allowed shadow-none' 
                        : 'bg-blue-600 text-white hover:bg-blue-700 hover:shadow-blue-600/30'
                  }`}
                >
                  {uploading ? (
                    <>
                      <div className="w-4 h-4 border-2 border-white/20 border-t-white rounded-full animate-spin"></div>
                      Indexing...
                    </>
                  ) : (
                    "Process and Index Feed"
                  )}
                </button>
            </div>
          </div>

          {/* Quick Stats / Documentation */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className={`p-6 rounded-3xl border ${theme === 'dark' ? 'bg-slate-900/30 border-white/5' : 'bg-white border-slate-100 shadow-sm'}`}>
                  <h3 className="text-xs font-black uppercase tracking-widest text-slate-500 mb-4 flex items-center gap-2">
                    <FileText size={14} className="text-blue-500" />
                    Sample CSV Scheme
                  </h3>
                  <code className={`block p-4 rounded-2xl text-[10px] break-all font-mono leading-relaxed ${theme === 'dark' ? 'bg-black/40 text-blue-400' : 'bg-slate-50 text-blue-600'}`}>
                    product_id,name,description,price,image_url,category<br/>
                    PROD_001,Bike,Great off-roader,2500,https://img.url/1,Bikes
                  </code>
              </div>

              <div className={`p-6 rounded-3xl border ${theme === 'dark' ? 'bg-slate-900/30 border-white/5' : 'bg-white border-slate-100 shadow-sm'}`}>
                  <h3 className="text-xs font-black uppercase tracking-widest text-slate-500 mb-4 flex items-center gap-2">
                    <Trash2 size={14} className="text-red-500" />
                    Cache Management
                  </h3>
                  <p className="text-[11px] text-slate-500 font-medium mb-4">You can purge the product indices for an assistant if you need to refresh the catalog completely.</p>
                  <button className="text-[10px] font-black uppercase tracking-widest px-4 py-2 border border-red-500/20 text-red-500 hover:bg-red-500 hover:text-white rounded-xl transition-all">
                    Purge Catalog Index
                  </button>
              </div>
          </div>
        </div>
      </div>
    </div>
  );
}
