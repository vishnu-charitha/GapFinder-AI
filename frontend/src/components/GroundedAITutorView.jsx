import React, { useState, useEffect } from 'react';
import { MessageSquare, Send, BookOpen, AlertCircle, RefreshCw, ShieldCheck, Sparkles, Cpu } from 'lucide-react';
import { tutorService, systemService } from '../services/api';

export default function GroundedAITutorView() {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: "Hello! I am your Grounded AI Tutor. I answer questions STRICTLY using your uploaded Study Material with exact citations. If an answer is not in your materials, I will refuse to fabricate and clearly inform you.",
      citations: []
    }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [systemStatus, setSystemStatus] = useState(null);

  useEffect(() => {
    systemService.getStatus().then(setSystemStatus).catch(console.error);
  }, []);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userQuery = input.trim();
    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: userQuery, citations: [] }]);
    setLoading(true);

    try {
      const res = await tutorService.ask(userQuery);
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: res.answer,
          citations: res.citations || [],
          found: res.found
        }
      ]);
    } catch (err) {
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: "Failed to communicate with tutor engine. Please check your uploaded Study Materials.",
          citations: [],
          error: true
        }
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-4 h-[calc(100vh-140px)] flex flex-col">
      <div>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <h2 className="text-2xl font-bold text-slate-900 tracking-tight">Grounded AI Tutor</h2>
            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800 border border-emerald-200 flex items-center gap-1">
              <ShieldCheck className="w-3 h-3" /> Strict Grounding Only
            </span>
          </div>
          {systemStatus && (
            <div className={`px-2.5 py-1 rounded-full text-xs font-semibold flex items-center gap-1.5 border ${
              systemStatus.is_ai_live 
                ? 'bg-purple-50 text-purple-700 border-purple-200' 
                : 'bg-amber-50 text-amber-800 border-amber-200'
            }`}>
              {systemStatus.is_ai_live ? <Sparkles className="w-3 h-3 text-purple-600" /> : <Cpu className="w-3 h-3 text-amber-600" />}
              <span>{systemStatus.is_ai_live ? `Live Gemini (${systemStatus.model})` : 'Deterministic Test Mode'}</span>
            </div>
          )}
        </div>
        <p className="text-sm text-slate-500 mt-1">
          Zero hallucinations. Exclusively retrieves excerpts from your uploaded Study Material and quotes the exact page and section citation.
        </p>
      </div>

      {/* Chat Messages Container */}
      <div className="flex-1 bg-white rounded-xl border border-slate-200 p-5 overflow-y-auto space-y-4 shadow-sm">
        {messages.map((m, idx) => (
          <div
            key={idx}
            className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-[80%] rounded-xl p-4 text-sm ${
                m.role === 'user'
                  ? 'bg-indigo-600 text-white shadow-sm'
                  : 'bg-slate-50 border border-slate-200 text-slate-800'
              }`}
            >
              <p className="whitespace-pre-wrap leading-relaxed">{m.content}</p>

              {m.citations && m.citations.length > 0 && (
                <div className="mt-3 pt-2.5 border-t border-slate-200/80">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 block mb-1">
                    Verified Citations:
                  </span>
                  <div className="flex flex-wrap gap-1.5">
                    {m.citations.map((c, cidx) => (
                      <span
                        key={cidx}
                        className="text-[11px] font-mono bg-white px-2 py-0.5 rounded border border-slate-300 text-indigo-700"
                      >
                        {c.filename} • p.{c.page} ({c.section})
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex justify-start">
            <div className="bg-slate-50 border border-slate-200 rounded-xl p-3 text-xs text-slate-500 flex items-center gap-2">
              <RefreshCw className="w-4 h-4 animate-spin text-indigo-600" />
              <span>Retrieving source chunks from ChromaDB & grounding response...</span>
            </div>
          </div>
        )}
      </div>

      {/* Input Bar */}
      <form onSubmit={handleSend} className="flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question about your study materials (e.g. 'Explain Supervised Learning with citations')..."
          className="flex-1 px-4 py-3 bg-white border border-slate-300 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 shadow-sm"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="px-5 py-3 bg-indigo-600 hover:bg-indigo-700 text-white font-medium rounded-xl text-sm shadow-sm transition-all flex items-center gap-2 disabled:opacity-50"
        >
          <Send className="w-4 h-4" />
          <span>Ask Tutor</span>
        </button>
      </form>
    </div>
  );
}

