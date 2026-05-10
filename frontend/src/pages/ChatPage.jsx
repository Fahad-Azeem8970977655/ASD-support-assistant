// frontend/src/pages/ChatPage.jsx
// =================================
// Main chat interface with:
// - Message history display
// - Emotion badge per message
// - Text-to-speech playback
// - Voice input (microphone)
// - RAG source citations
// - Suggestion chips
// - Mode switcher (general / therapy / social / routine)

import React, { useState, useEffect, useRef, useCallback } from 'react';
import { chatAPI, speechAPI } from '../utils/api';

const MODES = [
  { value: 'general',       label: '💬 General',       color: 'bg-blue-100 text-blue-700' },
  { value: 'therapy',       label: '🧑‍⚕️ Therapy',    color: 'bg-green-100 text-green-700' },
  { value: 'social_skills', label: '🤝 Social Skills', color: 'bg-purple-100 text-purple-700' },
  { value: 'routine',       label: '📅 Routine',       color: 'bg-orange-100 text-orange-700' },
  { value: 'behavioral',    label: '🧠 Behavioral',    color: 'bg-red-100 text-red-700' },
];

const EMOTION_STYLES = {
  joy:         { bg: 'bg-yellow-100', text: 'text-yellow-700', icon: '😊' },
  sadness:     { bg: 'bg-blue-100',   text: 'text-blue-700',   icon: '😢' },
  anger:       { bg: 'bg-red-100',    text: 'text-red-700',    icon: '😤' },
  fear:        { bg: 'bg-orange-100', text: 'text-orange-700', icon: '😰' },
  anxiety:     { bg: 'bg-orange-100', text: 'text-orange-700', icon: '😟' },
  frustration: { bg: 'bg-red-100',    text: 'text-red-700',    icon: '😤' },
  neutral:     { bg: 'bg-gray-100',   text: 'text-gray-600',   icon: '😐' },
  surprise:    { bg: 'bg-cyan-100',   text: 'text-cyan-700',   icon: '😮' },
  disgust:     { bg: 'bg-purple-100', text: 'text-purple-700', icon: '😟' },
};

function EmotionBadge({ emotion, score }) {
  const style = EMOTION_STYLES[emotion] || EMOTION_STYLES.neutral;
  return (
    <span className={`inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full ${style.bg} ${style.text}`}>
      {style.icon} {emotion} {score ? `${(score * 100).toFixed(0)}%` : ''}
    </span>
  );
}

function SourceCitation({ sources }) {
  const [open, setOpen] = useState(false);
  if (!sources || sources.length === 0) return null;
  return (
    <div className="mt-2">
      <button onClick={() => setOpen(!open)} className="text-xs text-blue-500 hover:underline">
        📄 {sources.length} source{sources.length > 1 ? 's' : ''} {open ? '▲' : '▼'}
      </button>
      {open && (
        <div className="mt-1 space-y-1">
          {sources.map((s, i) => (
            <div key={i} className="text-xs bg-blue-50 rounded p-2 border border-blue-100">
              <span className="font-medium">{s.source}</span>
              {s.page && <span className="text-blue-400"> · p.{s.page}</span>}
              <span className="text-blue-400"> · {(s.relevance * 100).toFixed(0)}% match</span>
              <p className="text-gray-600 mt-1 italic">{s.excerpt}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function Message({ msg, isChild }) {
  const isUser = msg.role === 'user';
  const [speaking, setSpeaking] = useState(false);

  const speak = async () => {
    try {
      setSpeaking(true);
      const audioUrl = await speechAPI.textToSpeech(msg.content, 'en', isChild);
      const audio = new Audio(audioUrl);
      audio.onended = () => setSpeaking(false);
      audio.play();
    } catch {
      setSpeaking(false);
    }
  };

  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'} mb-4 group`}>
      {!isUser && (
        <div className="w-9 h-9 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center text-white text-sm mr-2 flex-shrink-0 mt-1">
          🤖
        </div>
      )}
      <div className={`max-w-[75%] ${isUser ? 'order-first mr-2' : ''}`}>
        <div className={`rounded-2xl px-4 py-3 shadow-sm ${
          isUser
            ? 'bg-blue-600 text-white rounded-tr-sm'
            : 'bg-white text-gray-800 rounded-tl-sm border border-gray-100'
        }`}>
          {isChild ? (
            <p className="text-lg leading-relaxed whitespace-pre-wrap">{msg.content}</p>
          ) : (
            <p className="text-sm leading-relaxed whitespace-pre-wrap">{msg.content}</p>
          )}
        </div>

        {/* Metadata row */}
        <div className={`flex items-center gap-2 mt-1 flex-wrap ${isUser ? 'justify-end' : 'justify-start'}`}>
          <span className="text-xs text-gray-400">
            {new Date(msg.timestamp || Date.now()).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
          </span>
          {msg.emotion && !isUser && (
            <EmotionBadge emotion={msg.emotion} score={msg.emotion_score} />
          )}
          {!isUser && (
            <button
              onClick={speak}
              disabled={speaking}
              className="text-xs text-gray-400 hover:text-blue-500 transition-colors"
              title="Listen to this message"
            >
              {speaking ? '🔊' : '🔈'}
            </button>
          )}
        </div>

        {/* RAG sources */}
        {!isUser && msg.sources && <SourceCitation sources={msg.sources} />}
      </div>

      {isUser && (
        <div className="w-9 h-9 rounded-full bg-gray-200 flex items-center justify-center text-sm flex-shrink-0 mt-1">
          👤
        </div>
      )}
    </div>
  );
}

export default function ChatPage({ user }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [mode, setMode] = useState('general');
  const [sessionId, setSessionId] = useState(() => `sess_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`);
  const [suggestions, setSuggestions] = useState([]);
  const [useRAG, setUseRAG] = useState(true);
  const [recording, setRecording] = useState(false);
  const bottomRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);
  const isChild = user?.role === 'child';

  // Scroll to bottom on new messages
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Load suggestions on mount
  useEffect(() => {
    chatAPI.getSuggestions(user?.role || 'parent')
      .then(d => setSuggestions(d.suggestions || []))
      .catch(() => {});
  }, [user?.role]);

  // Welcome message
  useEffect(() => {
    const welcomes = {
      parent:    `Hello! 👋 I'm ARIA, your ASD support assistant. I'm here to help you support your child. How are things going today?`,
      therapist: `Hello! I'm ARIA, your clinical support assistant. How can I assist you today? I can help with interventions, IEP goals, research, and more.`,
      child:     `Hi there! 🌟 I'm ARIA, your friendly helper! I'm SO happy you're here! What would you like to do today? 🎉`,
      teacher:   `Hello! I'm ARIA, your classroom support assistant. I can help with accommodations, social stories, and inclusive strategies. What do you need today?`,
    };
    const welcome = welcomes[user?.role] || welcomes.parent;
    setMessages([{ id: 0, role: 'assistant', content: welcome, timestamp: new Date().toISOString() }]);
  }, [user?.role]);

  const sendMessage = useCallback(async (text) => {
    const msg = text || input.trim();
    if (!msg || loading) return;

    setInput('');
    setLoading(true);
    setSuggestions([]);

    // Optimistically add user message
    const userMsg = { id: Date.now(), role: 'user', content: msg, timestamp: new Date().toISOString() };
    setMessages(prev => [...prev, userMsg]);

    try {
      const response = await chatAPI.sendMessage({
        session_id: sessionId,
        user_id: user?.id || 1,
        message: msg,
        mode: mode,
        use_rag: useRAG,
      });

      const aiMsg = {
        id: response.message_id || Date.now() + 1,
        role: 'assistant',
        content: response.response,
        emotion: response.emotion_detected?.label,
        emotion_score: response.emotion_detected?.score,
        sources: response.sources || [],
        timestamp: new Date().toISOString(),
      };
      setMessages(prev => [...prev, aiMsg]);
      setSuggestions(response.suggestions || []);
    } catch (err) {
      setMessages(prev => [...prev, {
        id: Date.now() + 2,
        role: 'assistant',
        content: '⚠️ Sorry, I had trouble connecting. Please check your API key in .env and try again.',
        timestamp: new Date().toISOString(),
      }]);
    } finally {
      setLoading(false);
    }
  }, [input, loading, mode, sessionId, useRAG, user]);

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;
      chunksRef.current = [];
      mediaRecorder.ondataavailable = e => chunksRef.current.push(e.data);
      mediaRecorder.onstop = async () => {
        const blob = new Blob(chunksRef.current, { type: 'audio/webm' });
        try {
          const result = await speechAPI.speechToText(blob);
          if (result.text) setInput(result.text);
        } catch { /* ignore */ }
        stream.getTracks().forEach(t => t.stop());
      };
      mediaRecorder.start();
      setRecording(true);
    } catch (err) {
      alert('Microphone access denied. Please enable it in browser settings.');
    }
  };

  const stopRecording = () => {
    mediaRecorderRef.current?.stop();
    setRecording(false);
  };

  const clearChat = () => {
    const newSession = `sess_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
    setSessionId(newSession);
    setMessages([]);
    setSuggestions([]);
  };

  return (
    <div className="flex flex-col h-screen bg-gray-50">
      {/* Top bar */}
      <div className="bg-white border-b border-gray-200 px-4 py-3 flex items-center justify-between shadow-sm">
        <div className="flex items-center gap-3">
          <h2 className="font-semibold text-gray-800">Chat with ARIA</h2>
          <div className="flex gap-1 flex-wrap">
            {MODES.map(m => (
              <button
                key={m.value}
                onClick={() => setMode(m.value)}
                className={`text-xs px-2.5 py-1 rounded-full font-medium transition-all ${
                  mode === m.value ? m.color + ' ring-2 ring-offset-1 ring-current' : 'bg-gray-100 text-gray-500 hover:bg-gray-200'
                }`}
              >
                {m.label}
              </button>
            ))}
          </div>
        </div>
        <div className="flex items-center gap-3">
          <label className="flex items-center gap-1.5 text-xs text-gray-600 cursor-pointer">
            <input type="checkbox" checked={useRAG} onChange={e => setUseRAG(e.target.checked)} className="rounded" />
            Use Documents
          </label>
          <button onClick={clearChat} className="text-xs text-gray-500 hover:text-red-500 transition-colors">
            🔄 New Chat
          </button>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-4">
        {messages.map(msg => (
          <Message key={msg.id} msg={msg} isChild={isChild} />
        ))}

        {/* Typing indicator */}
        {loading && (
          <div className="flex justify-start mb-4">
            <div className="w-9 h-9 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center text-white text-sm mr-2 flex-shrink-0">
              🤖
            </div>
            <div className="bg-white rounded-2xl rounded-tl-sm px-4 py-3 shadow-sm border border-gray-100">
              <div className="flex gap-1">
                {[0, 1, 2].map(i => (
                  <div key={i} className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: `${i * 0.15}s` }} />
                ))}
              </div>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Suggestion chips */}
      {suggestions.length > 0 && !loading && (
        <div className="px-4 pb-2 flex gap-2 flex-wrap">
          {suggestions.map((s, i) => (
            <button
              key={i}
              onClick={() => sendMessage(s)}
              className="text-xs bg-blue-50 text-blue-700 border border-blue-200 rounded-full px-3 py-1 hover:bg-blue-100 transition-colors"
            >
              {s}
            </button>
          ))}
        </div>
      )}

      {/* Input area */}
      <div className="bg-white border-t border-gray-200 px-4 py-3">
        <div className="flex items-end gap-2 max-w-4xl mx-auto">
          <button
            onMouseDown={startRecording}
            onMouseUp={stopRecording}
            onTouchStart={startRecording}
            onTouchEnd={stopRecording}
            className={`p-2.5 rounded-xl transition-all flex-shrink-0 ${
              recording ? 'bg-red-500 text-white animate-pulse' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
            title="Hold to record voice"
          >
            🎙️
          </button>
          <textarea
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => {
              if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); }
            }}
            placeholder={isChild ? 'Type something here! 😊' : 'Type your message… (Enter to send, Shift+Enter for new line)'}
            rows={1}
            className={`flex-1 resize-none border border-gray-300 rounded-xl px-4 py-2.5 focus:ring-2 focus:ring-blue-500 outline-none transition-all ${isChild ? 'text-lg' : 'text-sm'}`}
            style={{ maxHeight: '120px' }}
            onInput={e => {
              e.target.style.height = 'auto';
              e.target.style.height = Math.min(e.target.scrollHeight, 120) + 'px';
            }}
          />
          <button
            onClick={() => sendMessage()}
            disabled={!input.trim() || loading}
            className="px-4 py-2.5 bg-blue-600 text-white rounded-xl hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all font-medium flex-shrink-0"
          >
            {loading ? '⏳' : '➤'}
          </button>
        </div>
        <p className="text-xs text-gray-400 text-center mt-1.5">
          ARIA may make mistakes. Always consult a qualified professional for medical advice.
        </p>
      </div>
    </div>
  );
}
