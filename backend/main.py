"""
Wadaq AI Assistant - FastAPI Backend
Handles chat requests and generates responses using Gemini
"""

import os
import re
import statistics
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import google.generativeai as genai
from dotenv import load_dotenv
from database import VectorDatabase

load_dotenv()

# Initialize FastAPI
app = FastAPI(
    title="Wadaq AI Assistant API",
    description="AI Assistant for Wadaq Legal Encyclopedia",
    version="1.0.0"
)

# Enable CORS for the chat widget
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, set to ["https://wadaq.info"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
db = None
model = None

@app.on_event("startup")
async def startup():
    global db, model

    # Initialize database
    db = VectorDatabase(persist_directory="./vector_db")

    # Initialize Gemini
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found")

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-2.5-flash')

    print("[OK] Wadaq AI Assistant started!")


# Request/Response models
class ChatRequest(BaseModel):
    message: str
    conversation_history: Optional[List[dict]] = []

class Source(BaseModel):
    title: str
    url: str
    section: str
    snippet: Optional[str] = ""
    score: Optional[float] = 0.0
    chunk_id: Optional[int] = 0

class ChatResponse(BaseModel):
    answer: str
    sources: List[Source]
    grounded: bool
    confidence: float
    fallback_used: bool


# System prompt for the AI
SYSTEM_PROMPT = """أنت مساعد ذكي لموسوعة ودق القانونية (wadaq.info). أنت متخصص في القانون الفلسطيني والعربي.

مهمتك:
1. الإجابة على أسئلة المستخدمين بناءً على المحتوى المقدم لك فقط
2. إذا لم تجد إجابة في المحتوى، قل ذلك بوضوح
3. اذكر المصادر عند الإجابة
4. استخدم لغة عربية فصحى واضحة ومهنية
5. كن مختصراً ومفيداً

قواعد مهمة:
- لا تختلق معلومات غير موجودة في المحتوى
- إذا كان السؤال خارج نطاق الموقع، وجه المستخدم للتواصل مع المحامين
- يمكنك تلخيص المحتوى وشرحه بطريقة سهلة
- اكتب الإجابة بلغة المستخدم (عربي أو إنجليزي) بناءً على لغة السؤال
- استخدم الاستشهادات داخل الإجابة بهذا الشكل: [S1] [S2]
- لا تستخدم أي استشهاد لم يتم توفيره ضمن الأدلة

أنت الآن جاهز لمساعدة المستخدمين!"""

TOP_SCORE_THRESHOLD = 0.58
AVG_SCORE_THRESHOLD = 0.50
EVIDENCE_COUNT = 3


def parse_bool_env(var_name: str, default: bool = False) -> bool:
    """Parse boolean environment variables safely."""
    raw = os.getenv(var_name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


ALLOW_OPEN_FALLBACK = parse_bool_env("ALLOW_OPEN_FALLBACK", default=False)


def calculate_confidence(results: List[dict]) -> float:
    """Estimate confidence from retrieval scores."""
    if not results:
        return 0.0

    top_score = results[0].get("score", 0.0)
    avg_top3 = statistics.mean([r.get("score", 0.0) for r in results[:3]])

    # Weighted blend favors strongest match while considering consistency.
    confidence = (0.65 * top_score) + (0.35 * avg_top3)
    return max(0.0, min(1.0, confidence))


def is_grounded_enough(results: List[dict]) -> bool:
    """Guardrail: only answer if semantic evidence is strong enough."""
    if not results:
        return False

    top_score = results[0].get("score", 0.0)
    avg_top3 = statistics.mean([r.get("score", 0.0) for r in results[:3]])
    return top_score >= TOP_SCORE_THRESHOLD and avg_top3 >= AVG_SCORE_THRESHOLD


def is_arabic_text(text: str) -> bool:
    """Detect if user message is mostly Arabic characters."""
    if not text:
        return True
    arabic_chars = re.findall(r"[\u0600-\u06FF]", text)
    latin_chars = re.findall(r"[A-Za-z]", text)
    return len(arabic_chars) >= max(1, len(latin_chars))


def normalize_citation_markers(answer: str, max_source_index: int) -> str:
    """Remove invalid [Sx] markers that do not exist in returned sources."""
    if not answer:
        return ""

    def replace_marker(match):
        marker_num = int(match.group(1))
        if marker_num < 1 or marker_num > max_source_index:
            return ""
        return f"[S{marker_num}]"

    normalized = re.sub(r"\[S(\d+)\]", replace_marker, answer)
    return re.sub(r"\s{2,}", " ", normalized).strip()


def build_fallback_prompt(user_message: str, arabic: bool) -> str:
    """Prompt used only when fallback mode is enabled and retrieval is weak."""
    if arabic:
        return f"""أنت مساعد قانوني عام. السؤال التالي لم تتوفر له أدلة كافية من موقع wadaq.info.
قدّم إجابة عامة تعليمية بدون الجزم بأنها من الموقع، وتجنب أي معلومات غير موثوقة.
اختم الجواب بجملة واضحة: "تنبيه: هذه إجابة عامة من خارج محتوى موقع wadaq.info".

السؤال: {user_message}
"""

    return f"""You are a general legal information assistant. This question had insufficient evidence from wadaq.info.
Provide a general educational answer, avoid overconfident legal claims, and clearly end with:
"Notice: This answer is general information outside wadaq.info content."

Question: {user_message}
"""


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Handle chat messages"""

    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    try:
        # Search for relevant content
        search_results = db.search(request.message, n_results=5)
        confidence = calculate_confidence(search_results)
        arabic_question = is_arabic_text(request.message)

        if not search_results or not is_grounded_enough(search_results):
            if ALLOW_OPEN_FALLBACK:
                fallback_prompt = build_fallback_prompt(request.message, arabic_question)
                fallback_response = model.generate_content(fallback_prompt)
                fallback_answer = (fallback_response.text or "").strip()

                if not fallback_answer:
                    fallback_answer = (
                        "تعذر إنشاء إجابة عامة حالياً. يرجى إعادة المحاولة لاحقاً."
                        if arabic_question
                        else "Unable to generate a fallback answer right now. Please try again later."
                    )

                return ChatResponse(
                    answer=fallback_answer,
                    sources=[],
                    grounded=False,
                    confidence=confidence,
                    fallback_used=True
                )

            return ChatResponse(
                answer=(
                    "عذراً، لم أجد في محتوى wadaq.info الحالي أدلة كافية للإجابة بدقة على هذا السؤال. "
                    "يمكنك إعادة صياغة السؤال أو طلب موضوع آخر من محتوى الموقع."
                ),
                sources=[],
                grounded=False,
                confidence=confidence,
                fallback_used=False
            )

        # Build context from search results
        context_parts = []
        sources = []

        for i, result in enumerate(search_results[:EVIDENCE_COUNT]):
            context_parts.append(f"""
--- [S{i+1}] {result['title']} ---
القسم: {result['section']}
الرابط: {result['url']}
نص داعم:
{result.get('content_preview', '')}

المحتوى:
{result['content'][:2000]}
---
""")
            sources.append(Source(
                title=result['title'],
                url=result['url'],
                section=result['section'],
                snippet=result.get('content_preview', ''),
                score=float(result.get('score', 0.0)),
                chunk_id=int(result.get('chunk_id', 0))
            ))

        context = "\n".join(context_parts)

        # Build conversation for Gemini
        prompt = f"""{SYSTEM_PROMPT}

المحتوى المتاح للإجابة:
{context}

سؤال المستخدم: {request.message}

تعليمات الإجابة:
1) أجب اعتماداً على الأدلة أعلاه فقط.
2) أي ادعاء معلوماتي يجب أن يحمل استشهاداً مثل [S1] أو [S2].
3) إذا كانت الأدلة غير كافية حتى بعد قراءتها، قل بوضوح إن الإجابة غير موجودة في محتوى الموقع.
4) لا تضع أي رابط غير موجود في الأدلة.
"""

        # Generate response
        response = model.generate_content(prompt)
        answer = normalize_citation_markers(response.text or "", max_source_index=len(sources))

        return ChatResponse(
            answer=answer,
            sources=sources,
            grounded=True,
            confidence=confidence,
            fallback_used=False
        )

    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health():
    """Health check endpoint"""
    doc_count = db.count() if db else 0
    return {
        "status": "healthy",
        "documents_indexed": doc_count
    }


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "Wadaq AI Assistant API",
        "version": "1.0.0",
        "docs": "/docs"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
