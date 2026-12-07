import React, { useState, useEffect } from 'react';
import { Network, BarChart2, BookOpen, Layers } from 'lucide-react';
import { topicMapService } from '../services/api';

export default function TopicMapView() {
  const [topicData, setTopicData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    topicMapService.getTopicMap().then((res) => {
      setTopicData(res);
      setLoading(false);
    }).catch((err) => {
      console.error(err);
      setLoading(false);
    });
  }, []);

  if (loading) {
    return <div className="p-8 text-center text-slate-500">Loading extracted syllabus topic hierarchy...</div>;
  }

  const topics = topicData?.topics || [];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900 tracking-tight">Syllabus Topic Map & Weightage</h2>
        <p className="text-sm text-slate-500 mt-1">
          Hierarchical structure automatically extracted from the syllabus and mapped with past-paper exam frequencies and calculated weightage.
        </p>
      </div>

      {topics.length === 0 ? (
        <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-slate-500 shadow-sm">
          <Network className="w-12 h-12 mx-auto mb-3 text-slate-400" />
          <h3 className="text-base font-semibold text-slate-700">No Syllabus Topics Found</h3>
          <p className="text-xs text-slate-400 mt-1 max-w-md mx-auto">
            Please navigate to "Materials Ingestion" and upload your Course Syllabus file to extract the academic topic hierarchy.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {topics.map((t, idx) => (
            <div key={idx} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm hover:border-indigo-300 transition-all flex flex-col justify-between">
              <div>
                <div className="flex items-start justify-between gap-3 mb-3">
                  <div className="flex items-center gap-2">
                    <span className="w-6 h-6 rounded-full bg-indigo-100 text-indigo-700 text-xs font-bold flex items-center justify-center shrink-0">
                      {idx + 1}
                    </span>
                    <h3 className="font-semibold text-slate-900 text-base">{t.topic}</h3>
                  </div>
                  <div className="text-right shrink-0">
                    <span className="inline-block px-2.5 py-1 rounded-full text-xs font-bold bg-indigo-50 text-indigo-700 border border-indigo-200">
                      {t.exam_weightage}% Weightage
                    </span>
                  </div>
                </div>

                <p className="text-xs text-slate-500 mb-4">{t.description || 'Topic extracted from uploaded syllabus'}</p>

                {t.subtopics && t.subtopics.length > 0 && (
                  <div className="mb-4">
                    <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider block mb-2">
                      Subtopics Covered
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {t.subtopics.map((sub, sidx) => (
                        <span key={sidx} className="px-2 py-0.5 bg-slate-100 text-slate-700 rounded text-xs border border-slate-200">
                          {sub}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {t.questions_sample && t.questions_sample.length > 0 && (
                <div className="pt-3 border-t border-slate-100 mt-2">
                  <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider block mb-1.5">
                    Mapped Exam Question Sample ({t.frequency} found)
                  </span>
                  <div className="text-xs text-slate-600 bg-slate-50 p-2.5 rounded-lg border border-slate-200 italic line-clamp-2">
                    "{t.questions_sample[0]}"
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

