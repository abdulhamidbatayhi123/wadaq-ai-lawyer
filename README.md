<div align="center">
  <img src="assets/hero_banner.png" alt="Wadaq AI Assistant" width="100%">

  # ⚖️ مساعد ودق الذكي | Wadaq AI Legal Assistant

  *Architected and developed by **Abdulhamid Batayhi** as a demonstration of advanced AI integration.*<br>
  *A high-performance RAG (Retrieval-Augmented Generation) system powered by Gemini API.*

  <br>

  [![Python](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/)
  [![FastAPI](https://img.shields.io/badge/FastAPI-0.104.1-009688.svg?style=flat&logo=FastAPI&logoColor=white)](https://fastapi.tiangolo.com)
  [![Gemini API](https://img.shields.io/badge/Gemini%20API-Powered-orange.svg)](https://ai.google.dev/)
  [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

</div>

---

## ⚙️ Architecture Overview | بنية النظام
This project implements a full-stack **RAG (Retrieval-Augmented Generation)** pipeline. Rather than a simple LLM wrapper, the system integrates automated data ingestion, local vector embeddings via **ChromaDB**, and the **Gemini API** for context-aware generation. The architecture is designed to strictly ground responses in verified data to eliminate AI hallucinations, all served through a lightweight **FastAPI** backend and an embeddable JS widget.

---

## ✨ المميزات | Key Features

- 🔍 **بحث دلالي متقدم (Semantic Search):** بحث ذكي في محتوى الموقع باستخدام الذكاء الاصطناعي.
- 💬 **محادثة طبيعية (Conversational AI):** تفاعل ذكي باللغة العربية مع المستخدمين.
- 📚 **توثيق المصادر (Source Citations):** عرض المصادر الدقيقة مع كل إجابة لضمان الموثوقية.
- 🎨 **ويدجت جاهز (Embeddable Widget):** ويدجت محادثة أنيق جاهز للتضمين في أي موقع.
- 💸 **مجاني بالكامل (Free to Run):** يعتمد على نموذج Gemini API المجاني مع قاعدة بيانات ChromaDB المحلية.

---

## 📸 نظرة على الواجهة | Demo

<div align="center">
  <img src="assets/chat_demo.png" alt="Wadaq Chat Interface Demo" width="80%" style="border-radius: 12px; box-shadow: 0 8px 16px rgba(0,0,0,0.2);">
  <br><br>
  <em>واجهة المحادثة الأنيقة والجاهزة للاستخدام | The elegant, ready-to-use chat interface</em>
</div>

---

## 📁 هيكل المشروع | Project Structure

```text
wadaq/
├── crawler/
│   └── scraper.py          # Website crawler
├── backend/
│   ├── main.py             # FastAPI server
│   └── database.py         # Vector database (ChromaDB)
├── widget/
│   ├── chat-widget.html    # Demo page
│   └── widget.js           # Embeddable widget script
├── data/
│   └── crawled_data.json   # Crawled content (generated)
├── assets/                 # Images for README
├── requirements.txt
├── setup.py                # One-click setup script
├── .env.example
└── README.md
```

---

## 🚀 البدء السريع | Quick Start

### 1️⃣ تثبيت المتطلبات | Install Requirements

```bash
cd wadaq
pip install -r requirements.txt
```

### 2️⃣ إعداد مفتاح API | Setup API Key

```bash
# Copy the example file
cp .env.example .env

# Edit .env and add your Gemini API key
# Get a free key at: https://aistudio.google.com/app/apikey
```

Your `.env` file should look like:
```env
GEMINI_API_KEY=AIzaSy...your_key_here
ALLOW_OPEN_FALLBACK=false
```

> **Note:** `ALLOW_OPEN_FALLBACK=false` keeps the assistant strictly bound to the website content. Set it to `true` only if you want the bot to answer general questions outside the domain when no evidence is found.

### 3️⃣ تشغيل الإعداد | Run Setup

```bash
python setup.py
```

This automated script will:
1. Crawl `wadaq.info` for the latest legal articles (may take 5-10 minutes).
2. Generate semantic embeddings using Google Gemini.
3. Index everything securely in a local ChromaDB instance.

### 4️⃣ تشغيل الخادم | Start the Server

```bash
cd backend
python main.py
```

The server will be available at: `http://localhost:8000`

### 5️⃣ تجربة الويدجت | Test the Widget

Simply open `widget/chat-widget.html` in your web browser to test the full experience!

---

## 🔌 التضمين في الموقع | Embedding the Widget

Add this single line of code before the closing `</body>` tag on any HTML page:

```html
<script src="https://your-server.com/widget.js" data-api="https://your-api.com"></script>
```

Alternatively, you can copy the raw widget code from `widget/widget.js`.

---

## 🌐 خيارات النشر | Deployment Options

### Option 1: Railway (Free Tier) 🚂
1. Push your code to GitHub.
2. Connect your Railway account to the repository.
3. Add the `GEMINI_API_KEY` to the environment variables.
4. Deploy with one click!

### Option 2: Render (Free Tier) ☁️
1. Create a new "Web Service" on Render.
2. Connect your repository.
3. Build command: `pip install -r requirements.txt`
4. Start command: `cd backend && python main.py`

---

## 📡 API Endpoints

### `POST /chat`
Send a user message and retrieve an AI-generated answer with citations.

**Request:**
```json
{
  "message": "ما هي شروط عقد البيع؟"
}
```

**Response:**
```json
{
  "answer": "شروط عقد البيع تشمل...",
  "grounded": true,
  "confidence": 0.82,
  "fallback_used": false,
  "sources": [
    {
      "title": "عقد البيع",
      "url": "https://wadaq.info/...",
      "section": "عقود قانونية",
      "snippet": "...",
      "score": 0.81,
      "chunk_id": 3
    }
  ]
}
```

---

## 💰 التكلفة المتوقعة | Cost Estimate

| المكون (Component) | التكلفة (Cost) |
|--------------------|----------------|
| **Gemini API**     | **Free** (Developer/Student Tier) |
| **ChromaDB**       | **Free** (Local vector store) |
| **Hosting**        | **Free** (Railway/Render free tier) |
| **Total**          | **$0 / month** ✨ |

---

## 🤝 المساهمة | Contributing
We welcome contributions! Feel free to open an issue or submit a Pull Request.

## 📝 ترخيص | License
This project is licensed under the MIT License - see the LICENSE file for details.

---
<div align="center">
  <b>Built with ❤️ for Wadaq Legal Encyclopedia.</b>
</div>
