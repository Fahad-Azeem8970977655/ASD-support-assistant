// frontend/src/pages/DocumentsPage.jsx
import React, { useState, useEffect, useRef } from 'react';
import { documentAPI } from '../utils/api';

const DOC_TYPES = [
  { value: 'research',   label: '🔬 Research Paper' },
  { value: 'therapy',    label: '🧑‍⚕️ Therapy Guide' },
  { value: 'guide',      label: '📘 Parent/Teacher Guide' },
  { value: 'assessment', label: '📋 Assessment Tool' },
  { value: 'general',    label: '📄 General Document' },
];

export default function DocumentsPage({ user }) {
  const [docs, setDocs] = useState([]);
  const [stats, setStats] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [docType, setDocType] = useState('general');
  const [dragOver, setDragOver] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(null);
  const fileRef = useRef();

  const loadData = () => {
    documentAPI.list().then(d => setDocs(d.documents || [])).catch(() => {});
    documentAPI.getStats().then(setStats).catch(() => {});
  };

  useEffect(() => { loadData(); }, []);

  const handleUpload = async (file) => {
    if (!file) return;
    if (!file.name.match(/\.(pdf|txt|docx)$/i)) {
      alert('Only PDF, TXT, and DOCX files are supported.');
      return;
    }
    setUploading(true);
    setUploadProgress('Uploading…');
    try {
      const result = await documentAPI.upload(file, docType);
      setUploadProgress(`✅ Indexed ${result.chunks_created} chunks from "${result.filename}"`);
      loadData();
      setTimeout(() => setUploadProgress(null), 4000);
    } catch (err) {
      setUploadProgress(`❌ Upload failed: ${err.message}`);
      setTimeout(() => setUploadProgress(null), 5000);
    } finally {
      setUploading(false);
    }
  };

  const handleSearch = async () => {
    if (!searchQuery.trim()) return;
    setSearching(true);
    try {
      const result = await documentAPI.search(searchQuery);
      setSearchResults(result.results || []);
    } catch { setSearchResults([]); }
    finally { setSearching(false); }
  };

  const handleDelete = async (id, name) => {
    if (!window.confirm(`Delete "${name}"?`)) return;
    try {
      await documentAPI.delete(id);
      loadData();
    } catch (err) { alert(err.message); }
  };

  return (
    <div className="h-full overflow-y-auto bg-gray-50 p-6">
      <div className="max-w-4xl mx-auto space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-800">Knowledge Base</h1>
          <p className="text-gray-500">Upload ASD documents to enhance AI answers with real research.</p>
        </div>

        {/* Stats */}
        {stats && (
          <div className="grid grid-cols-3 gap-4">
            {[
              { label: 'Documents', value: stats.total_documents, icon: '📄' },
              { label: 'Indexed Chunks', value: stats.total_chunks_indexed, icon: '🧩' },
              { label: 'RAG Ready', value: stats.rag_ready ? 'Yes ✅' : 'No ❌', icon: '🔍' },
            ].map(s => (
              <div key={s.label} className="bg-white rounded-xl p-4 text-center shadow-sm border border-gray-100">
                <div className="text-2xl">{s.icon}</div>
                <div className="text-xl font-bold text-gray-800">{s.value}</div>
                <div className="text-xs text-gray-500">{s.label}</div>
              </div>
            ))}
          </div>
        )}

        {/* Upload zone */}
        <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
          <h3 className="font-semibold text-gray-700 mb-4">Upload Document</h3>

          <div className="mb-4">
            <label className="text-sm text-gray-600 mb-1 block">Document Type</label>
            <select
              value={docType}
              onChange={e => setDocType(e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-2 text-sm w-full focus:ring-2 focus:ring-blue-500 outline-none"
            >
              {DOC_TYPES.map(t => <option key={t.value} value={t.value}>{t.label}</option>)}
            </select>
          </div>

          <div
            onDragOver={e => { e.preventDefault(); setDragOver(true); }}
            onDragLeave={() => setDragOver(false)}
            onDrop={e => {
              e.preventDefault();
              setDragOver(false);
              const file = e.dataTransfer.files[0];
              if (file) handleUpload(file);
            }}
            onClick={() => fileRef.current?.click()}
            className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-all ${
              dragOver ? 'border-blue-400 bg-blue-50' : 'border-gray-200 hover:border-blue-300 hover:bg-blue-50/50'
            }`}
          >
            <div className="text-4xl mb-2">📄</div>
            <p className="text-gray-600 font-medium">
              {uploading ? 'Uploading…' : 'Drop PDF/TXT here or click to browse'}
            </p>
            <p className="text-gray-400 text-sm mt-1">Max 50MB · PDF, TXT, DOCX supported</p>
          </div>
          <input ref={fileRef} type="file" accept=".pdf,.txt,.docx" className="hidden" onChange={e => handleUpload(e.target.files[0])} />

          {uploadProgress && (
            <div className={`mt-3 text-sm p-3 rounded-lg ${uploadProgress.startsWith('✅') ? 'bg-green-50 text-green-700' : uploadProgress.startsWith('❌') ? 'bg-red-50 text-red-700' : 'bg-blue-50 text-blue-700'}`}>
              {uploadProgress}
            </div>
          )}
        </div>

        {/* Search knowledge base */}
        <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
          <h3 className="font-semibold text-gray-700 mb-3">Search Knowledge Base</h3>
          <div className="flex gap-2">
            <input
              type="text"
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleSearch()}
              placeholder="e.g. sensory processing strategies, ABA therapy…"
              className="flex-1 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 outline-none"
            />
            <button
              onClick={handleSearch}
              disabled={searching || !searchQuery.trim()}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 text-sm font-medium"
            >
              {searching ? '…' : '🔍 Search'}
            </button>
          </div>
          {searchResults.length > 0 && (
            <div className="mt-4 space-y-3">
              {searchResults.map((r, i) => (
                <div key={i} className="bg-gray-50 rounded-xl p-4 border border-gray-100">
                  <div className="flex justify-between items-start mb-1">
                    <span className="text-xs font-medium text-blue-600">{r.source} {r.page ? `· p.${r.page}` : ''}</span>
                    <span className="text-xs text-green-600 font-medium">{(r.relevance_score * 100).toFixed(0)}% match</span>
                  </div>
                  <p className="text-sm text-gray-700 leading-relaxed">{r.content}</p>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Document list */}
        <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
          <h3 className="font-semibold text-gray-700 mb-4">Uploaded Documents ({docs.length})</h3>
          {docs.length === 0 ? (
            <p className="text-gray-400 text-center py-8">No documents yet. Upload your first ASD reference document!</p>
          ) : (
            <div className="space-y-2">
              {docs.map(doc => (
                <div key={doc.id} className="flex items-center gap-3 p-3 bg-gray-50 rounded-xl">
                  <span className="text-2xl">📄</span>
                  <div className="flex-1 min-w-0">
                    <p className="font-medium text-sm text-gray-800 truncate">{doc.filename}</p>
                    <p className="text-xs text-gray-500">
                      {doc.doc_type} · {doc.chunks} chunks · {doc.size_kb}KB
                      {doc.indexed && ' · ✅ Indexed'}
                    </p>
                  </div>
                  <button
                    onClick={() => handleDelete(doc.id, doc.filename)}
                    className="text-red-400 hover:text-red-600 text-sm p-1 transition-colors"
                  >
                    🗑️
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Recommended datasets */}
        <div className="bg-gradient-to-br from-purple-50 to-blue-50 rounded-2xl p-6 border border-purple-100">
          <h3 className="font-semibold text-gray-700 mb-3">📚 Recommended ASD Resources to Upload</h3>
          <ul className="space-y-1 text-sm text-gray-600">
            {[
              'DSM-5 Autism Spectrum Disorder criteria',
              'ADOS-2 Administration Manual',
              'TEACCH Structured Teaching guidelines',
              'ABA therapy intervention guides',
              'Sensory Processing Disorder resource guide',
              'Social Stories by Carol Gray',
              'DIR/Floortime model overview',
              'IEP goal writing handbook',
            ].map((item, i) => <li key={i} className="flex items-start gap-2"><span className="text-purple-400 mt-0.5">•</span>{item}</li>)}
          </ul>
        </div>
      </div>
    </div>
  );
}
