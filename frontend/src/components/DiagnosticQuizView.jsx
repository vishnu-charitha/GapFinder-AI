import React, { useState, useEffect } from 'react';
import { 
  Play, 
  CheckCircle2, 
  XCircle, 
  HelpCircle, 
  RefreshCw, 
  BookOpen, 
  Award,
  AlertTriangle,
  Sparkles,
  Cpu
} from 'lucide-react';
import { quizService, topicMapService, systemService } from '../services/api';

export default function DiagnosticQuizView({ onRetestComplete }) {
  const [topics, setTopics] = useState([]);
  const [selectedTopic, setSelectedTopic] = useState('');
  const [selectedSubtopic, setSelectedSubtopic] = useState('');
  const [quiz, setQuiz] = useState(null);
  const [answers, setAnswers] = useState({});
  const [evaluation, setEvaluation] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [systemStatus, setSystemStatus] = useState(null);

  useEffect(() => {
    systemService.getStatus().then(setSystemStatus).catch(console.error);
    topicMapService.getTopicMap().then((res) => {
      const tList = res.topics || [];
      setTopics(tList);
      if (tList.length > 0) {
        setSelectedTopic(tList[0].topic);
        if (tList[0].subtopics?.length > 0) {
          setSelectedSubtopic(tList[0].subtopics[0]);
        }
      }
    }).catch(console.error);
  }, []);

  const handleTopicChange = (topName) => {
    setSelectedTopic(topName);
    const found = topics.find(t => t.topic === topName);
    if (found && found.subtopics?.length > 0) {
      setSelectedSubtopic(found.subtopics[0]);
    } else {
      setSelectedSubtopic('');
    }
  };

  const startQuiz = async () => {
    if (!selectedTopic) return;
    setLoading(true);
    setError('');
    setQuiz(null);
    setEvaluation(null);
    setAnswers({});
    try {
      const data = await quizService.generate(selectedTopic, selectedSubtopic || null);
      setQuiz(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to generate diagnostic quiz. Ensure Study Material is uploaded.');
    } finally {
      setLoading(false);
    }
  };

  const handleOptionSelect = (qId, optionText) => {
    setAnswers(prev => ({ ...prev, [qId]: optionText }));
  };

  const handleTextAnswerChange = (qId, text) => {
    setAnswers(prev => ({ ...prev, [qId]: text }));
  };

  const submitQuizAnswers = async () => {
    if (!quiz) return;
    setLoading(true);
    setError('');
    try {
      const res = await quizService.submit(quiz.quiz_id, answers);
      setEvaluation(res);
      if (onRetestComplete) onRetestComplete();
    } catch (err) {
      setError(err.response?.data?.detail || 'Submission evaluation failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-bold text-slate-900 tracking-tight">Diagnostic Knowledge Quiz</h2>
            <p className="text-sm text-slate-500 mt-1">
              Strictly grounded questions extracted from your uploaded study materials. Evaluates answers against secured backend criteria to diagnose mastery gaps.
            </p>
          </div>
          {systemStatus && (
            <div className={`px-2.5 py-1 rounded-full text-xs font-semibold flex items-center gap-1.5 border shrink-0 ${
              systemStatus.is_ai_live 
                ? 'bg-purple-50 text-purple-700 border-purple-200' 
                : 'bg-amber-50 text-amber-800 border-amber-200'
            }`}>
              {systemStatus.is_ai_live ? <Sparkles className="w-3 h-3 text-purple-600" /> : <Cpu className="w-3 h-3 text-amber-600" />}
              <span>{systemStatus.is_ai_live ? `Live AI (${systemStatus.model})` : 'Deterministic Test Mode'}</span>
            </div>
          )}
        </div>
      </div>

      {/* Quiz Config Bar */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-wrap items-end gap-4">
        <div className="flex-1 min-w-[200px]">
          <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
            Target Topic
          </label>
          <select
            value={selectedTopic}
            onChange={(e) => handleTopicChange(e.target.value)}
            className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
          >
            {topics.length === 0 ? (
              <option value="">Upload syllabus or materials first</option>
            ) : (
              topics.map((t, idx) => (
                <option key={idx} value={t.topic}>{t.topic} ({t.exam_weightage}%)</option>
              ))
            )}
          </select>
        </div>

        <div className="flex-1 min-w-[200px]">
          <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1.5">
            Subtopic Focus
          </label>
          <select
            value={selectedSubtopic}
            onChange={(e) => setSelectedSubtopic(e.target.value)}
            className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
          >
            <option value="">All Subtopics</option>
            {topics.find(t => t.topic === selectedTopic)?.subtopics?.map((sub, sidx) => (
              <option key={sidx} value={sub}>{sub}</option>
            ))}
          </select>
        </div>

        <div>
          <button
            onClick={startQuiz}
            disabled={loading || !selectedTopic}
            className="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white font-medium rounded-lg text-sm shadow-sm transition-all flex items-center gap-2 disabled:opacity-50"
          >
            {loading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4 fill-white" />}
            <span>Generate Diagnostic Quiz</span>
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-xl text-xs text-red-700 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Quiz Questions View */}
      {quiz && !evaluation && (
        <div className="space-y-5">
          <div className="flex items-center justify-between bg-indigo-50/50 p-4 rounded-xl border border-indigo-100">
            <div>
              <span className="text-xs uppercase font-bold text-indigo-600 tracking-wider">Active Assessment</span>
              <h3 className="font-semibold text-slate-900 text-base">{quiz.topic} {quiz.subtopic && `• ${quiz.subtopic}`}</h3>
            </div>
            <span className="text-xs font-medium text-slate-500">{quiz.questions.length} Questions</span>
          </div>

          {quiz.questions.map((q, idx) => (
            <div key={q.id} className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
              <div className="flex items-start justify-between gap-4">
                <span className="font-bold text-indigo-600 text-sm">Question {idx + 1}</span>
                {q.citation && (
                  <span className="text-[11px] text-slate-400 font-mono bg-slate-50 px-2 py-0.5 rounded border border-slate-200">
                    Source: {q.citation.filename} (p. {q.citation.page})
                  </span>
                )}
              </div>

              <p className="font-medium text-slate-800 text-sm">{q.question}</p>

              {q.type === 'mcq' && q.options && (
                <div className="space-y-2 pt-1">
                  {q.options.map((opt, oidx) => (
                    <label
                      key={oidx}
                      className={`flex items-center gap-3 p-3 rounded-lg border text-sm cursor-pointer transition-all ${
                        answers[q.id] === opt
                          ? 'border-indigo-600 bg-indigo-50/60 text-indigo-900 font-medium'
                          : 'border-slate-200 hover:bg-slate-50 text-slate-700'
                      }`}
                    >
                      <input
                        type="radio"
                        name={q.id}
                        value={opt}
                        checked={answers[q.id] === opt}
                        onChange={() => handleOptionSelect(q.id, opt)}
                        className="text-indigo-600 focus:ring-indigo-500"
                      />
                      <span>{opt}</span>
                    </label>
                  ))}
                </div>
              )}

              {q.type === 'short_answer' && (
                <div className="pt-1">
                  <textarea
                    rows={3}
                    placeholder="Type your explanation based on your study material understanding..."
                    value={answers[q.id] || ''}
                    onChange={(e) => handleTextAnswerChange(q.id, e.target.value)}
                    className="w-full p-3 border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
                  />
                </div>
              )}
            </div>
          ))}

          <div className="flex justify-end pt-2">
            <button
              onClick={submitQuizAnswers}
              disabled={loading}
              className="px-6 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white font-medium rounded-lg text-sm shadow-md transition-all flex items-center gap-2"
            >
              {loading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Award className="w-4 h-4" />}
              <span>Submit for Diagnostic Evaluation</span>
            </button>
          </div>
        </div>
      )}

      {/* Quiz Evaluation Results */}
      {evaluation && (
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-6">
          <div className="flex items-center justify-between pb-4 border-b border-slate-200">
            <div>
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Diagnostic Evaluation Completed</span>
              <h3 className="text-xl font-bold text-slate-900 mt-0.5">Performance Score</h3>
            </div>
            <div className="text-right">
              <span className={`text-2xl font-black ${
                evaluation.accuracy_percentage >= 80 ? 'text-emerald-600' :
                evaluation.accuracy_percentage >= 50 ? 'text-amber-600' : 'text-red-600'
              }`}>
                {evaluation.accuracy_percentage}%
              </span>
              <p className="text-xs text-slate-400">Score: {evaluation.score} / {evaluation.max_score}</p>
            </div>
          </div>

          <div className="space-y-4">
            <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider">Question-by-Question Diagnostic Analysis</h4>
            {evaluation.evaluations.map((ev, eidx) => (
              <div key={eidx} className={`p-4 rounded-xl border ${
                ev.is_correct ? 'bg-emerald-50/40 border-emerald-200' : 'bg-red-50/40 border-red-200'
              }`}>
                <div className="flex items-start gap-2.5">
                  {ev.is_correct ? (
                    <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0 mt-0.5" />
                  ) : (
                    <XCircle className="w-5 h-5 text-red-600 shrink-0 mt-0.5" />
                  )}
                  <div className="flex-1">
                    <p className="text-sm font-semibold text-slate-900">{ev.question}</p>
                    <div className="mt-2 text-xs space-y-1">
                      <p className="text-slate-600"><span className="font-semibold">Your Answer:</span> {ev.user_answer || '(No answer provided)'}</p>
                      {!ev.is_correct && (
                        <p className="text-slate-800"><span className="font-semibold text-red-700">Correct Answer:</span> {ev.correct_answer}</p>
                      )}
                      <p className="text-slate-700 pt-1 leading-relaxed"><span className="font-semibold">Feedback:</span> {ev.feedback}</p>
                      {ev.citation && (
                        <p className="text-[11px] text-slate-400 font-mono pt-1">
                          Source: {ev.citation.filename} (Page {ev.citation.page}, {ev.citation.section})
                        </p>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="pt-4 border-t border-slate-100 flex items-center justify-between">
            <p className="text-xs text-slate-500">
              Gap diagnosis and adaptive revision plan have been automatically refreshed with this attempt.
            </p>
            <button
              onClick={() => { setEvaluation(null); setQuiz(null); }}
              className="px-4 py-2 border border-slate-300 hover:bg-slate-50 rounded-lg text-xs font-semibold text-slate-700"
            >
              Take Another Quiz
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

