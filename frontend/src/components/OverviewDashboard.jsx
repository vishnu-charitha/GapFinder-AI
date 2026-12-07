import React, { useState, useEffect } from 'react';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  Tooltip, 
  ResponsiveContainer, 
  LineChart, 
  Line, 
  CartesianGrid 
} from 'recharts';
import { 
  TrendingUp, 
  AlertTriangle, 
  CheckCircle2, 
  Clock, 
  Flame, 
  Award,
  ArrowRight
} from 'lucide-react';
import { progressService } from '../services/api';

export default function OverviewDashboard({ onNavigate }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    progressService.getHistory().then((res) => {
      setData(res);
      setLoading(false);
    }).catch((err) => {
      console.error(err);
      setLoading(false);
    });
  }, []);

  if (loading) {
    return <div className="p-8 text-center text-slate-500">Loading diagnostic dashboard metrics...</div>;
  }

  const chartData = data?.chart_data || [];
  const summary = data?.summary || {};
  const weakTopics = data?.weak_topics || [];

  return (
    <div className="space-y-6">
      {/* Hero Diagnostic Notice */}
      <div className="bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 text-white rounded-2xl p-6 shadow-xl border border-indigo-950 relative overflow-hidden">
        <div className="relative z-10 max-w-2xl">
          <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 mb-3">
            <TrendingUp className="w-3.5 h-3.5 text-indigo-400" />
            <span>GapFinder Diagnostic Engine</span>
          </div>
          <h2 className="text-2xl font-black tracking-tight">Academic Knowledge Gap Analysis</h2>
          <p className="text-indigo-200 text-sm mt-1.5 leading-relaxed">
            GapFinder is not a generic chatbot. It analyzes what you don't know by cross-referencing your syllabus, past-paper exam weightage, and grounded diagnostic quiz assessments.
          </p>
          <div className="flex items-center gap-3 mt-4">
            <button
              onClick={() => onNavigate('gap-report')}
              className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-xs font-semibold shadow-md flex items-center gap-1.5 transition-all"
            >
              <span>View Gap Report</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => onNavigate('quiz')}
              className="px-4 py-2 bg-white/10 hover:bg-white/15 text-white border border-white/20 rounded-lg text-xs font-semibold transition-all"
            >
              Take Retest / Quiz
            </button>
          </div>
        </div>
      </div>

      {/* KPI Overview Grid */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Overall Accuracy</span>
          <div className="mt-2 flex items-baseline gap-1.5">
            <span className="text-2xl font-black text-indigo-600">
              {summary.overall_accuracy !== null ? `${summary.overall_accuracy}%` : '--'}
            </span>
            <span className="text-xs text-slate-400">across attempts</span>
          </div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Assessed Topics</span>
          <div className="mt-2 flex items-baseline gap-1.5">
            <span className="text-2xl font-black text-slate-800">{summary.assessed_topics ?? 0}</span>
            <span className="text-xs text-slate-400">/ {summary.total_topics ?? 0} total</span>
          </div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-red-200 shadow-sm bg-red-50/10">
          <span className="text-xs font-bold text-red-600 uppercase tracking-wider">Weak Topics (&lt;50%)</span>
          <div className="mt-2 flex items-baseline gap-1.5">
            <span className="text-2xl font-black text-red-600">{summary.weak_topics ?? 0}</span>
            <span className="text-xs text-slate-400">Need immediate study</span>
          </div>
        </div>

        <div className="bg-white p-5 rounded-xl border border-emerald-200 shadow-sm bg-emerald-50/10">
          <span className="text-xs font-bold text-emerald-600 uppercase tracking-wider">Mastered (&gt;80%)</span>
          <div className="mt-2 flex items-baseline gap-1.5">
            <span className="text-2xl font-black text-emerald-600">{summary.strong_topics ?? 0}</span>
            <span className="text-xs text-slate-400">Exam ready</span>
          </div>
        </div>
      </div>

      {/* Progress Chart & Weak Areas */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Progress Timeline Chart */}
        <div className="md:col-span-2 bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-bold text-slate-800 uppercase tracking-wider">Quiz Accuracy Progression</h3>
              <p className="text-xs text-slate-400">Chronological history of diagnostic attempts</p>
            </div>
            <Award className="w-4 h-4 text-indigo-500" />
          </div>

          {chartData.length === 0 ? (
            <div className="h-64 flex flex-col items-center justify-center text-slate-400 text-xs">
              <Clock className="w-8 h-8 mb-2 opacity-40" />
              <span>No quiz history yet. Take a diagnostic quiz to track score improvements.</span>
            </div>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData} margin={{ top: 10, right: 20, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                  <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#94a3b8' }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#94a3b8' }} />
                  <Tooltip 
                    contentStyle={{ backgroundColor: '#0f172a', borderRadius: '8px', color: '#fff', fontSize: '12px' }} 
                  />
                  <Line 
                    type="monotone" 
                    dataKey="accuracy" 
                    stroke="#6366f1" 
                    strokeWidth={2.5} 
                    dot={{ fill: '#4f46e5', r: 4 }} 
                    activeDot={{ r: 6 }} 
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        {/* Actionable Weak Topic Callout */}
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 mb-3">
              <Flame className="w-4 h-4 text-red-500" />
              <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider">Immediate Revision Focus</h3>
            </div>
            <p className="text-xs text-slate-500 mb-3">
              Topics diagnosed below 50% accuracy with high exam weightage:
            </p>

            {weakTopics.length === 0 ? (
              <div className="p-4 bg-emerald-50 rounded-lg text-xs text-emerald-800 border border-emerald-200 flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-600" />
                <span>No weak knowledge gaps detected! Keep revising.</span>
              </div>
            ) : (
              <div className="space-y-2">
                {weakTopics.slice(0, 3).map((w, idx) => (
                  <div key={idx} className="p-2.5 rounded-lg border border-red-200 bg-red-50/50 flex items-center justify-between text-xs">
                    <div>
                      <div className="font-semibold text-slate-900 truncate max-w-[150px]">{w.topic}</div>
                      <div className="text-[11px] text-red-700">Accuracy: {w.accuracy}% | Wt: {w.exam_weightage}%</div>
                    </div>
                    <button
                      onClick={() => onNavigate('quiz')}
                      className="px-2 py-1 bg-white border border-red-300 text-red-700 font-bold rounded text-[11px] hover:bg-red-50"
                    >
                      Retest
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="pt-3 border-t border-slate-100 mt-4">
            <button
              onClick={() => onNavigate('planner')}
              className="w-full py-2 bg-slate-900 hover:bg-slate-800 text-white rounded-lg text-xs font-semibold transition-colors"
            >
              Open Adaptive Revision Plan
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

