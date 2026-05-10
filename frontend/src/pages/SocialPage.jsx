// frontend/src/pages/SocialPage.jsx
import React, { useState } from 'react';
import { chatAPI } from '../utils/api';

const SCENARIOS = [
  { id: 's1', title: '👋 Saying Hello',          skill: 'greeting',      difficulty: 'beginner',     desc: 'Practice greeting someone for the first time' },
  { id: 's2', title: '🗣️ Starting a Conversation', skill: 'conversation',  difficulty: 'beginner',     desc: 'Learn how to begin talking to someone' },
  { id: 's3', title: '🤝 Making a Friend',         skill: 'friendship',    difficulty: 'intermediate', desc: 'Steps to making a new friend at school' },
  { id: 's4', title: '😤 Handling Conflict',       skill: 'conflict',      difficulty: 'advanced',     desc: 'What to do when you disagree with someone' },
  { id: 's5', title: '🙏 Asking for Help',         skill: 'help-seeking',  difficulty: 'beginner',     desc: 'How and when to ask for help from adults' },
  { id: 's6', title: '🎂 Birthday Party',          skill: 'social-events', difficulty: 'intermediate', desc: 'Navigating a birthday party situation' },
];

const DIFF_COLORS = { beginner: 'bg-green-100 text-green-700', intermediate: 'bg-yellow-100 text-yellow-700', advanced: 'bg-red-100 text-red-700' };

export default function SocialPage({ user }) {
  const [selected, setSelected] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const sessionId = `social_${user?.id}_${selected?.id}`;

  const startScenario = (scenario) => {
    setSelected(scenario);
    setMessages([{
      role: 'assistant',
      content: `🎭 Let's practice: **${scenario.title}**\n\n${scenario.desc}\n\nI'll play the other person. You respond naturally and I'll guide you!\n\nReady? I'll start:\n\n"${getOpeningLine(scenario.skill)}"`,
    }]);
    setInput('');
  };

  const getOpeningLine = (skill) => ({
    greeting:      "Hi there! I haven't seen you before. What's your name?",
    conversation:  "[You see a classmate reading a book about dinosaurs. What do you say?]",
    friendship:    "Hey, I'm Jamie. Are you new here?",
    conflict:      "That's MY turn on the swing! I was here first!",
    'help-seeking': "[You don't understand the maths question. Your teacher is at her desk. What do you do?]",
    'social-events': "Hey! I'm so glad you came to my party! Do you want some cake?",
  }[skill] || "Hello!");

  const sendReply = async () => {
    if (!input.trim() || loading) return;
    const userMsg = { role: 'user', content: input.trim() };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setLoading(true);
    try {
      const res = await chatAPI.sendMessage({
        session_id: sessionId,
        user_id: user?.id || 1,
        message: `[Social Skills Practice - ${selected?.skill}] User said: "${userMsg.content}"`,
        mode: 'social_skills',
        use_rag: false,
      });
      setMessages(prev => [...prev, { role: 'assistant', content: res.response }]);
    } catch {
      setMessages(prev => [...prev, { role: 'assistant', content: '⚠️ Connection error. Please try again.' }]);
    } finally { setLoading(false); }
  };

  if (selected) return (
    <div className="flex flex-col h-full bg-gray-50">
      <div className="bg-white border-b px-4 py-3 flex items-center gap-3 shadow-sm">
        <button onClick={() => { setSelected(null); setMessages([]); }} className="text-blue-500 hover:underline text-sm">← Back</button>
        <div>
          <h2 className="font-semibold text-gray-800">{selected.title}</h2>
          <span className={`text-xs px-2 py-0.5 rounded-full ${DIFF_COLORS[selected.difficulty]}`}>{selected.difficulty}</span>
        </div>
      </div>
      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm whitespace-pre-wrap ${m.role === 'user' ? 'bg-blue-600 text-white rounded-tr-sm' : 'bg-white border border-gray-100 text-gray-800 rounded-tl-sm shadow-sm'}`}>
              {m.content}
            </div>
          </div>
        ))}
        {loading && <div className="flex justify-start"><div className="bg-white border border-gray-100 rounded-2xl px-4 py-3 shadow-sm"><div className="flex gap-1">{[0,1,2].map(i=><div key={i} className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{animationDelay:`${i*0.15}s`}}/>)}</div></div></div>}
      </div>
      <div className="bg-white border-t p-3 flex gap-2">
        <input value={input} onChange={e => setInput(e.target.value)} onKeyDown={e => e.key==='Enter' && sendReply()}
          placeholder="Type your response…" className="flex-1 border border-gray-300 rounded-xl px-4 py-2 text-sm focus:ring-2 focus:ring-blue-500 outline-none" />
        <button onClick={sendReply} disabled={!input.trim()||loading} className="px-4 py-2 bg-purple-600 text-white rounded-xl hover:bg-purple-700 disabled:opacity-50 font-medium">➤</button>
      </div>
    </div>
  );

  return (
    <div className="h-full overflow-y-auto bg-gray-50 p-6">
      <div className="max-w-3xl mx-auto space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-800">🤝 Social Skills Trainer</h1>
          <p className="text-gray-500">Practice real-life social situations in a safe, supportive environment.</p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {SCENARIOS.map(s => (
            <button key={s.id} onClick={() => startScenario(s)}
              className="bg-white rounded-2xl p-5 text-left shadow-sm border border-gray-100 hover:shadow-md hover:border-purple-200 transition-all group">
              <div className="text-2xl mb-2">{s.title.split(' ')[0]}</div>
              <h3 className="font-semibold text-gray-800 group-hover:text-purple-600">{s.title.slice(s.title.indexOf(' ')+1)}</h3>
              <p className="text-sm text-gray-500 mt-1 mb-3">{s.desc}</p>
              <span className={`text-xs px-2 py-0.5 rounded-full ${DIFF_COLORS[s.difficulty]}`}>{s.difficulty}</span>
            </button>
          ))}
        </div>
        <div className="bg-purple-50 rounded-2xl p-5 border border-purple-100">
          <h3 className="font-semibold text-purple-800 mb-2">📖 How Social Skills Practice Works</h3>
          <ul className="text-sm text-purple-700 space-y-1">
            {['Choose a scenario that matches your current goal','The AI plays the other person in the conversation','Respond naturally and get immediate, encouraging feedback','Practice as many times as you like — no judgment!','Build confidence before real-world interactions'].map((t,i)=><li key={i} className="flex gap-2"><span>{i+1}.</span>{t}</li>)}
          </ul>
        </div>
      </div>
    </div>
  );
}
