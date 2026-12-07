import React, { useState, useEffect } from 'react';
import { Calendar, Clock, BookOpen, AlertCircle, RefreshCw, CheckCircle2 } from 'lucide-react';
import { plannerService } from '../services/api';

export default function AdaptiveRevisionPlannerView() {
  const [days, setDays] = useState(7);
  const [hours, setHours] = useState(3.0);
  const [plan, setPlan] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const fetchPlan = () => {
    setLoading(true);
    plannerService.getPlan().then((res) => {
      setPlan(res);
      if (res.days_remaining) setDays(res.days_remaining);
      if (res.hours_per_day) setHours(res.hours_per_day);
      setLoading(false);
    }).catch((err) => {
      console.error(err);
      setLoading(false);
    });
  };

  useEffect(() => {
    fetchPlan();
  }, []);

  const handleUpdatePlan = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const res = await plannerService.generatePlan(Number(days), Number(hours));
      setPlan(res);
    } catch (err) {
      console.error(err);
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <div className="p-8 text-center text-slate-500">Calculating adaptive study schedule...</div>;
  }

  const topicAllocations = plan?.topic_allocations || [];
  const dailySchedule = plan?.daily_schedule || [];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900 tracking-tight">Adaptive Revision Planner</h2>
        <p className="text-sm text-slate-500 mt-1">
          Dynamic study time allocation based on <span className="font-mono text-indigo-600 font-semibold">Priority = (1 - Accuracy) × Exam Weightage</span>. Automatically de-prioritizes mastered topics and prevents scheduling beyond available hours.
        </p>
      </div>

      {/* Constraints Config */}
      <form onSubmit={handleUpdatePlan} className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-wrap items-end gap-4">
        <div>
          <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
            Days Until Exam
          </label>
          <input
            type="number"
            min="1"
            max="120"
            value={days}
            onChange={(e) => setDays(e.target.value)}
            className="w-36 px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
            Available Hours Per Day
          </label>
          <input
            type="number"
            min="0.5"
            max="24"
            step="0.5"
            value={hours}
            onChange={(e) => setHours(e.target.value)}
            className="w-36 px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div>
          <button
            type="submit"
            disabled={saving}
            className="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white font-medium rounded-lg text-sm shadow-sm transition-all flex items-center gap-2"
          >
            {saving ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Clock className="w-4 h-4" />}
            <span>Recalculate Adaptive Plan</span>
          </button>
        </div>

        <div className="ml-auto text-right text-xs text-slate-500">
          <div>Total Capacity: <span className="font-bold text-slate-800">{plan?.total_available_hours} hrs</span></div>
          <div>Allocated: <span className="font-bold text-indigo-600">{plan?.total_allocated_hours} hrs</span></div>
        </div>
      </form>

      {/* Topics Allocation Breakdown */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
        <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider mb-3">Topic-Wise Time Allocation</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {topicAllocations.map((t, idx) => (
            <div key={idx} className="p-3.5 rounded-lg border border-slate-200 bg-slate-50/50 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-1">
                  <span className="font-semibold text-xs text-slate-900 truncate pr-2">{t.topic}</span>
                  <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${
                    t.status === 'Weak' ? 'bg-red-100 text-red-700' :
                    t.status === 'Medium' ? 'bg-amber-100 text-amber-700' :
                    t.status === 'Strong' ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-200 text-slate-600'
                  }`}>
                    {t.status}
                  </span>
                </div>
                <p className="text-[11px] text-slate-500">Weightage: {t.exam_weightage}% | Priority: {t.priority_score}</p>
              </div>

              <div className="mt-3 pt-2 border-t border-slate-200 flex items-center justify-between">
                <span className="text-[11px] text-slate-500">Study Allotment:</span>
                <span className="text-sm font-bold text-indigo-700 font-mono">{t.allocated_hours} Hours</span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Daily Study Schedule */}
      <div className="space-y-4">
        <h3 className="text-sm font-bold text-slate-800 uppercase tracking-wider">
          Daily Study Timeline ({dailySchedule.length} Days)
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {dailySchedule.map((d) => (
            <div key={d.day} className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-3">
              <div className="flex items-center justify-between border-b pb-2.5 border-slate-100">
                <div className="flex items-center gap-2">
                  <Calendar className="w-4 h-4 text-indigo-600" />
                  <span className="font-bold text-slate-900 text-sm">Day {d.day}</span>
                </div>
                <span className="text-xs font-semibold text-slate-500 bg-slate-100 px-2.5 py-0.5 rounded-full">
                  {d.target_hours} hrs scheduled
                </span>
              </div>

              <div className="space-y-2">
                {d.sessions.map((s, sidx) => (
                  <div key={sidx} className="p-3 bg-slate-50 rounded-lg border border-slate-100 text-xs flex items-start justify-between gap-3">
                    <div>
                      <div className="font-semibold text-slate-800">{s.topic}</div>
                      <div className="text-slate-500 text-[11px] mt-0.5">{s.focus}</div>
                    </div>
                    <span className="font-mono font-bold text-indigo-600 shrink-0">{s.hours} hr</span>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

