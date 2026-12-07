import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('gapfinder_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const authService = {
  login: async (email, password) => {
    const res = await api.post('/auth/login', { email, password });
    return res.data;
  },
  register: async (email, password, name) => {
    const res = await api.post('/auth/register', { email, password, name });
    return res.data;
  },
  getMe: async () => {
    const res = await api.get('/auth/me');
    return res.data;
  }
};

export const documentService = {
  upload: async (file, category) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('category', category);
    const res = await api.post('/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    return res.data;
  },
  list: async () => {
    const res = await api.get('/documents');
    return res.data;
  }
};

export const topicMapService = {
  getTopicMap: async () => {
    const res = await api.get('/topic-map');
    return res.data;
  }
};

export const quizService = {
  generate: async (topic, subtopic = null) => {
    const res = await api.post('/quiz/generate', { topic, subtopic });
    return res.data;
  },
  submit: async (quizId, answers) => {
    const res = await api.post('/quiz/submit', { quiz_id: quizId, answers });
    return res.data;
  }
};

export const gapReportService = {
  getGapReport: async () => {
    const res = await api.get('/gap-report');
    return res.data;
  }
};

export const plannerService = {
  getPlan: async () => {
    const res = await api.get('/revision-plan');
    return res.data;
  },
  generatePlan: async (daysRemaining, hoursPerDay) => {
    const res = await api.post('/revision-plan', {
      days_remaining: daysRemaining,
      hours_per_day: hoursPerDay
    });
    return res.data;
  }
};

export const tutorService = {
  ask: async (query) => {
    const res = await api.post('/tutor/chat', { query });
    return res.data;
  }
};

export const systemService = {
  getStatus: async () => {
    const res = await api.get('/system/status');
    return res.data;
  }
};

export const progressService = {
  getHistory: async () => {
    const res = await api.get('/progress/history');
    return res.data;
  }
};

export default api;

