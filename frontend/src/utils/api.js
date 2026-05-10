// frontend/src/utils/api.js
// ==========================
// Centralized API client for all backend communication.
// Using axios for HTTP requests with automatic error handling.
//
// WHY CENTRALIZE API CALLS?
// - Single place to update base URL
// - Consistent error handling
// - Easy to add auth headers later
// - Retry logic in one place

const BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

// Generic fetch wrapper with error handling
async function apiRequest(endpoint, options = {}) {
  const url = `${BASE_URL}${endpoint}`;
  
  const defaultHeaders = {
    'Content-Type': 'application/json',
  };

  const config = {
    headers: { ...defaultHeaders, ...options.headers },
    ...options,
  };

  try {
    const response = await fetch(url, config);
    
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || `HTTP ${response.status}: ${response.statusText}`);
    }
    
    return await response.json();
  } catch (error) {
    console.error(`API Error [${endpoint}]:`, error);
    throw error;
  }
}

// ── User Profile APIs ─────────────────────────────────────────────────────────
export const userAPI = {
  create: (profile) => apiRequest('/users/', {
    method: 'POST',
    body: JSON.stringify(profile),
  }),
  
  get: (userId) => apiRequest(`/users/${userId}`),
  
  update: (userId, profile) => apiRequest(`/users/${userId}`, {
    method: 'PUT',
    body: JSON.stringify(profile),
  }),
  
  list: () => apiRequest('/users/'),
};

// ── Chat APIs ─────────────────────────────────────────────────────────────────
export const chatAPI = {
  sendMessage: (data) => apiRequest('/chat/message', {
    method: 'POST',
    body: JSON.stringify(data),
  }),
  
  createSession: (userId, mode = 'general') => 
    apiRequest(`/chat/session?user_id=${userId}&mode=${mode}`, {
      method: 'POST',
    }),
  
  getHistory: (sessionId) => apiRequest(`/chat/history/${sessionId}`),
  
  summarize: (sessionId) => apiRequest(`/chat/summarize/${sessionId}`, {
    method: 'POST',
  }),
  
  clearSession: (sessionId) => apiRequest(`/chat/session/${sessionId}`, {
    method: 'DELETE',
  }),
  
  getSuggestions: (role) => apiRequest(`/chat/suggestions/${role}`),
};

// ── Document APIs ─────────────────────────────────────────────────────────────
export const documentAPI = {
  upload: async (file, docType = 'general') => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('doc_type', docType);
    
    // Don't set Content-Type header - fetch sets it automatically with boundary for FormData
    return apiRequest('/documents/upload', {
      method: 'POST',
      headers: {},  // Override default JSON header
      body: formData,
    });
  },
  
  list: (docType) => apiRequest(`/documents/${docType ? `?doc_type=${docType}` : ''}`),
  
  search: (query, topK = 5) => apiRequest('/documents/search', {
    method: 'POST',
    body: JSON.stringify({ query, top_k: topK }),
  }),
  
  delete: (documentId) => apiRequest(`/documents/${documentId}`, {
    method: 'DELETE',
  }),
  
  getStats: () => apiRequest('/documents/stats'),
};

// ── Emotion APIs ──────────────────────────────────────────────────────────────
export const emotionAPI = {
  analyze: (text, userId, context = 'chat') => apiRequest('/emotion/analyze', {
    method: 'POST',
    body: JSON.stringify({ text, user_id: userId, context }),
  }),
  
  getHistory: (userId, days = 7) => 
    apiRequest(`/emotion/history/${userId}?days=${days}`),
};

// ── Routine APIs ──────────────────────────────────────────────────────────────
export const routineAPI = {
  generate: (data) => apiRequest('/routine/generate', {
    method: 'POST',
    body: JSON.stringify(data),
  }),
  
  logActivity: (activity) => apiRequest('/routine/log-activity', {
    method: 'POST',
    body: JSON.stringify(activity),
  }),
  
  getActivities: (userId, days = 30) =>
    apiRequest(`/routine/activities/${userId}?days=${days}`),
};

// ── Dashboard APIs ────────────────────────────────────────────────────────────
export const dashboardAPI = {
  getStats: (userId) => apiRequest(`/dashboard/${userId}`),
};

// ── Speech APIs ───────────────────────────────────────────────────────────────
export const speechAPI = {
  textToSpeech: async (text, lang = 'en', slow = false) => {
    const result = await apiRequest('/speech/tts', {
      method: 'POST',
      body: JSON.stringify({ text, lang, slow }),
    });
    
    // Convert base64 to audio blob for browser playback
    if (result.audio_base64) {
      const audioBytes = atob(result.audio_base64);
      const audioArray = new Uint8Array(audioBytes.length);
      for (let i = 0; i < audioBytes.length; i++) {
        audioArray[i] = audioBytes.charCodeAt(i);
      }
      const audioBlob = new Blob([audioArray], { type: 'audio/mpeg' });
      return URL.createObjectURL(audioBlob);
    }
    throw new Error('No audio data received');
  },
  
  speechToText: async (audioBlob, language = 'en-US') => {
    const formData = new FormData();
    formData.append('audio', audioBlob, 'recording.wav');
    
    return apiRequest(`/speech/stt?language=${language}`, {
      method: 'POST',
      headers: {},
      body: formData,
    });
  },
};

export default apiRequest;
