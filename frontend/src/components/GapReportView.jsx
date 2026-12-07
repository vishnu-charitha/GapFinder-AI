import React, { useState, useEffect } from 'react';
import { 
  Activity, 
  AlertCircle, 
  CheckCircle2, 
  Clock, 
  TrendingDown, 
  HelpCircle, 
  ChevronRight,
  Flame,
  FileQuestion,
  RefreshCw
} from 'lucide-react';
import { gapReportService } from '../services/api';

export default function GapReportView({ onJumpToQuiz }) {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedTopicDetail, setSelectedTopicDetail] = useState(null);

  const fetchReport = () => {
    setLoading(true);
    gapReportService.getGapReport().then((res) => {
      setReport(res);
      setLoading(false);
    }).catch((err) => {
      console.error(err);
      setLoading(false);
    });
  };

  useEffect(() => {
    fetchReport();
  }, []);

  if (loading) {
    return <div className="p-8 text-center text-slate-500">Calculating data-backed knowledge gaps...</div>;
  }

  const summary = report?.summary || {};
  const topics = report?.topics || [];

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-2xl font-black text-slate-900 tracking-tight">Knowledge Gap Diagnosis</h2>
            <span className="px-2 py-0.5 rounded text-[11px] font-bold bg-indigo-100 text-indigo-800 border border-indigo-200">
              Highest Priority Metric
            </span>
          </div>
          <p className="text-sm text-slate-500 mt-1">
            Empirical diagnosis derived from quiz attempt accuracy and past-paper exam weightage. Red, yellow, and green indicators pinpoint exact knowledge deficits.
          </p>
        </div>
        <button
          onClick={fetchReport}
          className="p-2 border border-slate-300 hover:bg-slate-50 rounded-lg text-slate-600 transition-colors shadow-sm"
          title="Refresh Analysis"
        >
          <RefreshCw className="w-4 h-4" />
        </button>
      </div>

      {/* Summary KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-white p-4 rounded-xl border border-red-200 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-red-600 uppercase tracking-wider">Critical Gaps</span>
            <AlertCircle className="w-4 h-4 text-red-500" />
          </div>
          <div className="mt-2 flex items-baseline gap-1.5">
            <span className="text-2xl font-black text-red-600">{summary.weak_topics ?? 0}</span>
            <span className="text-xs text-slate-500">Topics &lt;50%</span>
          </div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-amber-200 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-amber-600 uppercase tracking-wider">Moderate Gaps</span>
            <Activity className="w-4 h-4 text-amber-500" />
          </div>
          <div className="mt-2 flex items-baseline gap-1.5">
            <span className="text-2xl font-black text-amber-600">{summary.medium_topics ?? 0}</span>
            <span className="text-xs text-slate-500">Topics 50-80%</span>
          </div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-emerald-200 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-emerald-600 uppercase tracking-wider">Mastered</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="mt-2 flex items-baseline gap-1.5">
            <span className="text-2xl font-black text-emerald-600">{summary.strong_topics ?? 0}</span>
            <span className="text-xs text-slate-500">Topics &gt;80%</span>
          </div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Not Assessed</span>
            <HelpCircle className="w-4 h-4 text-slate-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-1.5">
            <span className="text-2xl font-black text-slate-700">{summary.unassessed_topics ?? 0}</span>
            <span className="text-xs text-slate-500">Unattempted</span>
          </div>
        </div>
      </div>

      {/* Main Diagnosis Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-slate-800 uppercase tracking-wider">
              Diagnostic Priority Matrix
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Ranked dynamically by: <span className="font-mono text-indigo-600 font-semibold">Priority = (1 - Accuracy) × Exam Weightage</span>.
            </p>
          </div>
          <span className="text-xs font-semibold px-2.5 py-1 bg-slate-100 rounded-full text-slate-600">
            {topics.length} Syllabus Modules Evaluated
          </span>
        </div>

        {topics.length === 0 ? (
          <div className="p-8 text-center text-slate-400">
            <p className="text-sm">No topics detected yet. Upload syllabus and take diagnostic quizzes.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-slate-600">
              <thead className="bg-slate-50 text-[11px] uppercase font-bold text-slate-500 border-b border-slate-200 tracking-wider">
                <tr>
                  <th className="px-6 py-3.5">Topic & Subtopics</th>
                  <th className="px-6 py-3.5">Status Indicator</th>
                  <th className="px-6 py-3.5">Accuracy</th>
                  <th className="px-6 py-3.5">Exam Weightage</th>
                  <th className="px-6 py-3.5">Priority Score</th>
                  <th className="px-6 py-3.5">Empirical Evidence</th>
                  <th className="px-6 py-3.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {topics.map((t, idx) => {
                  const isWeak = t.status === 'Weak';
                  const isMedium = t.status === 'Medium';
                  const isStrong = t.status === 'Strong';
                  const isNotAssessed = t.status === 'Not Assessed';

                  return (
                    <tr 
                      key={idx} 
                      className={`hover:bg-slate-50/70 transition-colors ${
                        isWeak ? 'bg-red-50/20' : ''
                      }`}
                    >
                      <td className="px-6 py-4">
                        <div className="font-bold text-slate-900 text-sm">{t.topic}</div>
                        {t.subtopics_breakdown && t.subtopics_breakdown.length > 0 && (
                          <div className="flex flex-wrap gap-1 mt-1.5">
                            {t.subtopics_breakdown.map((s, sidx) => (
                              <span 
                                key={sidx}
                                className={`text-[10px] px-1.5 py-0.5 rounded border font-medium ${
                                  s.status === 'Weak' ? 'bg-red-100 text-red-800 border-red-200' :
                                  s.status === 'Medium' ? 'bg-amber-100 text-amber-800 border-amber-200' :
                                  s.status === 'Strong' ? 'bg-emerald-100 text-emerald-800 border-emerald-200' :
                                  'bg-slate-100 text-slate-600 border-slate-200'
                                }`}
                              >
                                {s.subtopic} {s.accuracy !== null ? `(${s.accuracy}%)` : ''}
                              </span>
                            ))}
                          </div>
                        )}
                      </td>

                      <td className="px-6 py-4">
                        <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-bold uppercase tracking-wider ${
                          isWeak ? 'badge-weak' :
                          isMedium ? 'badge-medium' :
                          isStrong ? 'badge-strong' : 'badge-unassessed'
                        }`}>
                          <span className={`w-2 h-2 rounded-full ${
                            isWeak ? 'bg-red-600' :
                            isMedium ? 'bg-amber-500' :
                            isStrong ? 'bg-emerald-600' : 'bg-slate-400'
                          }`} />
                          {t.status}
                        </span>
                      </td>

                      <td className="px-6 py-4">
                        {t.accuracy !== null ? (
                          <span className={`font-mono font-bold text-sm ${
                            isWeak ? 'text-red-600' : isMedium ? 'text-amber-600' : 'text-emerald-600'
                          }`}>
                            {t.accuracy}%
                          </span>
                        ) : (
                          <span className="text-xs text-slate-400 font-mono">--</span>
                        )}
                        <span className="block text-[11px] text-slate-400">{t.attempts} attempts</span>
                      </td>

                      <td className="px-6 py-4">
                        <span className="font-semibold text-slate-800 text-sm">{t.exam_weightage}%</span>
                      </td>

                      <td className="px-6 py-4">
                        <span className={`inline-block font-mono font-black text-sm px-2 py-0.5 rounded ${
                          t.priority_score >= 10 ? 'bg-red-100 text-red-800 border border-red-200' :
                          t.priority_score >= 5 ? 'bg-amber-100 text-amber-800 border border-amber-200' :
                          'bg-slate-100 text-slate-600'
                        }`}>
                          {t.priority_score}
                        </span>
                      </td>

                      <td className="px-6 py-4">
                        {t.incorrect_reasons && t.incorrect_reasons.length > 0 ? (
                          <button
                            onClick={() => setSelectedTopicDetail(t)}
                            className="text-xs text-red-600 hover:text-red-700 font-semibold underline flex items-center gap-1"
                          >
                            <span>{t.incorrect_reasons.length} Gap Reason(s)</span>
                          </button>
                        ) : isNotAssessed ? (
                          <span className="text-xs text-slate-400">Needs initial quiz</span>
                        ) : (
                          <span className="text-xs text-emerald-600 font-medium">All answered correctly</span>
                        )}
                      </td>

                      <td className="px-6 py-4 text-right">
                        <button
                          onClick={() => onJumpToQuiz && onJumpToQuiz(t.topic)}
                          className="px-3 py-1.5 bg-indigo-50 hover:bg-indigo-100 text-indigo-700 font-semibold text-xs rounded-lg border border-indigo-200 transition-colors"
                        >
                          {isNotAssessed ? 'Diagnose' : 'Retest'}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Modal for Incorrect Answers Diagnosis Proof */}
      {selectedTopicDetail && (
        <div className="fixed inset-0 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl shadow-2xl max-w-2xl w-full border border-slate-200 p-6 space-y-4 max-h-[85vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b pb-3 border-slate-200">
              <div>
                <span className="text-xs font-bold text-red-600 uppercase tracking-wider">Gap Breakdown</span>
                <h3 className="text-lg font-bold text-slate-900">{selectedTopicDetail.topic}</h3>
              </div>
              <button
                onClick={() => setSelectedTopicDetail(null)}
                className="text-slate-400 hover:text-slate-600 text-xl font-bold p-1"
              >
                ✕
              </button>
            </div>

            <div className="space-y-3">
              {selectedTopicDetail.incorrect_reasons.map((rec, rIdx) => (
                <div key={rIdx} className="p-4 bg-red-50/50 rounded-xl border border-red-200 text-xs space-y-2">
                  <p className="font-semibold text-slate-900 text-sm">{rec.question}</p>
                  <p className="text-red-700 font-medium">Your Submitted Answer: {rec.user_answer}</p>
                  <p className="text-slate-800">Verified Answer: <span className="font-semibold">{rec.correct_answer}</span></p>
                  <p className="text-slate-600 italic bg-white p-2.5 rounded border border-red-100">{rec.feedback}</p>
                  {rec.citation && (
                    <p className="text-[11px] text-slate-400 font-mono">
                      Grounding Source: {rec.citation.filename} (Page {rec.citation.page}, {rec.citation.section})
                    </p>
                  )}
                </div>
              ))}
            </div>

            <div className="flex justify-end pt-2">
              <button
                onClick={() => setSelectedTopicDetail(null)}
                className="px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white rounded-lg text-xs font-semibold"
              >
                Close Diagnosis
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

