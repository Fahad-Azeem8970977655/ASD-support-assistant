# 🌟 AI-Powered ASD Support Assistant

> **Final Year Project** | LangChain · RAG · Emotion AI · FastAPI · React  
> An intelligent, empathetic AI assistant for Autism Spectrum Disorder support

---

## 📌 Project Overview

This system assists:
| User | What They Get |
|------|--------------|
| 👨‍👩‍👦 **Parents** | Evidence-based guidance, routine planning, behavioral support |
| 🧑‍⚕️ **Therapists** | Clinical resources, IEP help, research summaries |
| 📚 **Teachers** | Classroom accommodations, social stories, inclusive strategies |
| 🌟 **Children/Teens** | Friendly chat, social skills practice, visual schedules |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   React Frontend (Port 3000)              │
│  Chat · Dashboard · Documents · Routine · Social Skills  │
└────────────────────────┬────────────────────────────────┘
                         │ HTTP/REST
┌────────────────────────▼────────────────────────────────┐
│               FastAPI Backend (Port 8000)                 │
│   /chat  /documents  /emotion  /routine  /dashboard      │
└──┬──────────┬──────────┬──────────┬───────────┬─────────┘
   │          │          │          │           │
   ▼          ▼          ▼          ▼           ▼
LangChain  ChromaDB  HuggingFace  gTTS/     SQLite
+OpenAI    (RAG)     (Emotion)    Whisper   (Memory)
```

---

## 🚀 Quick Start

### Option A: Local Setup (Recommended for Development)

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/asd-support-assistant.git
cd asd-support-assistant

# 2. Setup Backend
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac/Linux

pip install -r requirements.txt

# 3. Configure environment
copy .env.example .env         # Windows
# cp .env.example .env         # Mac/Linux
# Edit .env and add your OPENAI_API_KEY

# 4. Start backend
python main.py
# → Running at http://localhost:8000
# → API Docs at http://localhost:8000/docs

# 5. Setup Frontend (new terminal)
cd ../frontend
npm install
npm start
# → Running at http://localhost:3000
```

### Option B: Google Colab
1. Open `notebooks/ASD_Assistant_Colab.ipynb` in Google Colab
2. Add your `OPENAI_API_KEY` and `NGROK_AUTH_TOKEN`
3. Run all cells — get a public URL instantly!

### Option C: Docker
```bash
cp backend/.env.example backend/.env
# Edit backend/.env with your API key
docker-compose up --build
```

---

## 📁 Project Structure

```
asd_assistant/
├── backend/
│   ├── main.py                    # FastAPI app entry point
│   ├── requirements.txt           # Python dependencies
│   ├── .env.example              # Environment template
│   ├── core/
│   │   ├── config.py             # Pydantic settings
│   │   ├── database.py           # SQLAlchemy models
│   │   └── prompts.py            # LangChain prompt templates
│   ├── models/
│   │   └── schemas.py            # Pydantic request/response schemas
│   ├── services/
│   │   ├── rag/rag_service.py    # PDF ingestion + ChromaDB retrieval
│   │   ├── emotion/              # HuggingFace emotion detection
│   │   ├── memory/               # LangChain chatbot + memory
│   │   └── tts_stt/              # gTTS + Whisper speech
│   └── api/routes/               # FastAPI endpoint routers
├── frontend/
│   ├── src/
│   │   ├── App.jsx               # Root component + routing
│   │   ├── pages/                # Full page components
│   │   ├── components/           # Reusable UI components
│   │   └── utils/api.js          # Centralized API client
│   └── package.json
├── notebooks/
│   └── ASD_Assistant_Colab.ipynb # Google Colab notebook
├── docker/
│   └── Dockerfile.backend
├── docker-compose.yml
└── README.md
```

---

## 🔑 Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | OpenAI API key | ✅ Yes |
| `OPENAI_MODEL` | LLM model (default: gpt-4o-mini) | No |
| `USE_LOCAL_LLM` | Use Ollama instead of OpenAI | No |
| `OLLAMA_MODEL` | Ollama model name (llama3) | If local |
| `DATABASE_URL` | SQLite or PostgreSQL URL | No |
| `CHROMA_PERSIST_DIR` | ChromaDB storage path | No |

---

## 🧠 Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| LLM | GPT-4o-mini / Llama 3 | Natural language generation |
| Framework | LangChain | Chains, memory, prompts |
| RAG | ChromaDB + OpenAI Embeddings | Document retrieval |
| Emotion AI | DistilRoBERTa + VADER | Sentiment & emotion detection |
| Backend | FastAPI + SQLAlchemy | REST API + async database |
| Frontend | React + TailwindCSS | User interface |
| Speech | gTTS + Whisper | Text-to-speech & STT |
| Database | SQLite (dev) / PostgreSQL (prod) | Persistence |
| Deployment | Docker + docker-compose | Containerisation |

---

## 📊 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/chat/message` | Send chat message |
| POST | `/api/v1/chat/session` | Create session |
| GET | `/api/v1/chat/history/{id}` | Get chat history |
| POST | `/api/v1/documents/upload` | Upload PDF for RAG |
| POST | `/api/v1/documents/search` | Search knowledge base |
| POST | `/api/v1/emotion/analyze` | Detect emotion in text |
| GET | `/api/v1/emotion/history/{id}` | Emotion history |
| POST | `/api/v1/routine/generate` | Generate daily routine |
| GET | `/api/v1/dashboard/{id}` | Progress dashboard |
| POST | `/api/v1/speech/tts` | Text to speech |
| POST | `/api/v1/speech/stt` | Speech to text |

Full interactive docs: `http://localhost:8000/docs`

---

## 📚 Recommended ASD Documents to Upload

- DSM-5 ASD diagnostic criteria
- TEACCH structured teaching guides
- ABA therapy manuals
- Sensory Processing Disorder resources
- Social Stories by Carol Gray
- DIR/Floortime model overview

---

## 🔬 Research Papers

1. Lord et al. (2020) — ASD: Nature Reviews Disease Primers
2. Dawson et al. (2010) — Early Start Denver Model (ESDM)
3. Kasari et al. (2014) — Communication interventions for minimally verbal children
4. Estes et al. (2015) — Long-term outcomes of early ASD intervention
5. Lovaas (1987) — Behavioral treatment and normal intellectual functioning

---

## 💼 Resume Description

> **AI-Powered ASD Support Assistant** | Python · LangChain · RAG · FastAPI · React  
> Designed and built an end-to-end AI assistant for Autism Spectrum Disorder support, serving parents, therapists, teachers and autistic users. Implemented a Retrieval-Augmented Generation (RAG) pipeline using ChromaDB and OpenAI embeddings to answer questions from clinical documents. Integrated multi-turn conversational memory with LangChain, real-time emotion detection using HuggingFace DistilRoBERTa, and Text-to-Speech/STT capabilities. Deployed via Docker with a React + TailwindCSS frontend.

---

## 📖 Publication Ideas

1. "RAG-Enhanced Conversational AI for Autism Spectrum Disorder Support: A System Design"
2. "Emotion-Aware Dialogue Systems for Neurodiverse Populations"
3. "LangChain-Based Personalized Therapy Assistants: A Case Study in ASD"

---

## 👨‍💻 GitHub Repository Setup

```bash
git init
git add .
git commit -m "Initial commit: ASD Support Assistant FYP"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/asd-support-assistant.git
git push -u origin main
```

---

## 📄 License

MIT License — Free to use for educational and research purposes.

---

*Built with ❤️ as a Final Year Project — Making AI accessible for the autism community*
