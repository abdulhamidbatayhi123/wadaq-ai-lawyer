/**
 * Wadaq AI Assistant - Embeddable Widget
 * Add this script to any page to embed the chat widget
 *
 * Usage: <script src="https://your-server.com/widget.js" data-api="https://your-api.com"></script>
 */

(function() {
    // Configuration
    const API_URL = document.currentScript.getAttribute('data-api') || 'http://localhost:8000';

    // Inject styles
    const styles = `
        #wadaq-chat-widget {
            position: fixed;
            bottom: 20px;
            left: 20px;
            z-index: 9999;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        }
        #wadaq-chat-toggle {
            width: 60px;
            height: 60px;
            border-radius: 50%;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border: none;
            cursor: pointer;
            box-shadow: 0 4px 20px rgba(102, 126, 234, 0.4);
            display: flex;
            align-items: center;
            justify-content: center;
            transition: transform 0.3s, box-shadow 0.3s;
        }
        #wadaq-chat-toggle:hover {
            transform: scale(1.1);
            box-shadow: 0 6px 25px rgba(102, 126, 234, 0.6);
        }
        #wadaq-chat-toggle svg {
            width: 28px;
            height: 28px;
            fill: white;
        }
        #wadaq-chat-window {
            position: absolute;
            bottom: 80px;
            left: 0;
            width: 380px;
            height: 500px;
            background: white;
            border-radius: 16px;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
            display: none;
            flex-direction: column;
            overflow: hidden;
            direction: rtl;
        }
        #wadaq-chat-window.open {
            display: flex;
            animation: wadaqSlideUp 0.3s ease;
        }
        @keyframes wadaqSlideUp {
            from { opacity: 0; transform: translateY(20px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .wadaq-chat-header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 16px 20px;
            display: flex;
            align-items: center;
            gap: 12px;
        }
        .wadaq-chat-header-icon {
            width: 40px;
            height: 40px;
            background: rgba(255, 255, 255, 0.2);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .wadaq-chat-header-icon svg {
            width: 24px;
            height: 24px;
            fill: white;
        }
        .wadaq-chat-header-text h3 {
            font-size: 16px;
            font-weight: 600;
            margin: 0;
        }
        .wadaq-chat-header-text p {
            font-size: 12px;
            opacity: 0.8;
            margin: 0;
        }
        .wadaq-chat-messages {
            flex: 1;
            overflow-y: auto;
            padding: 16px;
            display: flex;
            flex-direction: column;
            gap: 12px;
            background: #f8f9fa;
        }
        .wadaq-message {
            max-width: 85%;
            padding: 12px 16px;
            border-radius: 16px;
            font-size: 14px;
            line-height: 1.5;
        }
        .wadaq-message.user {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            align-self: flex-start;
            border-bottom-right-radius: 4px;
        }
        .wadaq-message.bot {
            background: white;
            color: #333;
            align-self: flex-end;
            border-bottom-left-radius: 4px;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
        }
        .wadaq-message .sources {
            margin-top: 12px;
            padding-top: 12px;
            border-top: 1px solid #eee;
        }
        .wadaq-message .sources-title {
            font-size: 12px;
            color: #666;
            margin-bottom: 8px;
        }
        .wadaq-message .source-link {
            display: block;
            font-size: 12px;
            color: #667eea;
            text-decoration: none;
            margin: 4px 0;
            padding: 6px 10px;
            background: #f0f2ff;
            border-radius: 6px;
        }
        .wadaq-message .source-meta {
            display: block;
            font-size: 11px;
            color: #666;
            margin: 4px 0 8px 0;
            line-height: 1.4;
        }
        .wadaq-message .source-score {
            display: inline-block;
            font-size: 11px;
            color: #2e5aac;
            background: #eaf0ff;
            border-radius: 999px;
            padding: 2px 8px;
            margin-bottom: 6px;
        }
        .wadaq-message .wadaq-inline-citation {
            color: #2e5aac;
            text-decoration: none;
            font-weight: 600;
            background: #eef3ff;
            border-radius: 6px;
            padding: 1px 6px;
            margin: 0 2px;
        }
        .wadaq-message .wadaq-inline-citation:hover {
            background: #dfe9ff;
        }
        .wadaq-typing-indicator {
            display: flex;
            gap: 4px;
            padding: 12px 16px;
            background: white;
            border-radius: 16px;
            align-self: flex-end;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
        }
        .wadaq-typing-indicator span {
            width: 8px;
            height: 8px;
            background: #667eea;
            border-radius: 50%;
            animation: wadaqTyping 1.4s infinite;
        }
        .wadaq-typing-indicator span:nth-child(2) { animation-delay: 0.2s; }
        .wadaq-typing-indicator span:nth-child(3) { animation-delay: 0.4s; }
        @keyframes wadaqTyping {
            0%, 60%, 100% { transform: translateY(0); }
            30% { transform: translateY(-8px); }
        }
        .wadaq-chat-input-container {
            padding: 16px;
            background: white;
            border-top: 1px solid #eee;
            display: flex;
            gap: 10px;
        }
        #wadaq-chat-input {
            flex: 1;
            padding: 12px 16px;
            border: 2px solid #e0e0e0;
            border-radius: 24px;
            font-size: 14px;
            outline: none;
            direction: rtl;
        }
        #wadaq-chat-input:focus {
            border-color: #667eea;
        }
        #wadaq-chat-send {
            width: 44px;
            height: 44px;
            border-radius: 50%;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border: none;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        #wadaq-chat-send svg {
            width: 20px;
            height: 20px;
            fill: white;
            transform: rotate(180deg);
        }
        .wadaq-welcome-message {
            text-align: center;
            padding: 20px;
        }
        .wadaq-welcome-message h4 {
            color: #333;
            margin-bottom: 8px;
        }
        .wadaq-welcome-message p {
            color: #666;
            font-size: 13px;
            margin: 0;
        }
        @media (max-width: 480px) {
            #wadaq-chat-window {
                width: calc(100vw - 40px);
                height: 70vh;
            }
        }
    `;

    const styleSheet = document.createElement('style');
    styleSheet.textContent = styles;
    document.head.appendChild(styleSheet);

    // Create widget HTML
    const widgetHTML = `
        <div id="wadaq-chat-widget">
            <div id="wadaq-chat-window">
                <div class="wadaq-chat-header">
                    <div class="wadaq-chat-header-icon">
                        <svg viewBox="0 0 24 24"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-1 17.93c-3.95-.49-7-3.85-7-7.93 0-.62.08-1.21.21-1.79L9 15v1c0 1.1.9 2 2 2v1.93zm6.9-2.54c-.26-.81-1-1.39-1.9-1.39h-1v-3c0-.55-.45-1-1-1H8v-2h2c.55 0 1-.45 1-1V7h2c1.1 0 2-.9 2-2v-.41c2.93 1.19 5 4.06 5 7.41 0 2.08-.8 3.97-2.1 5.39z"/></svg>
                    </div>
                    <div class="wadaq-chat-header-text">
                        <h3>مساعد ودق الذكي</h3>
                        <p>اسألني عن أي شيء قانوني</p>
                    </div>
                </div>
                <div class="wadaq-chat-messages" id="wadaq-chat-messages">
                    <div class="wadaq-welcome-message">
                        <h4>مرحباً بك! 👋</h4>
                        <p>أنا مساعد ودق الذكي، يمكنني مساعدتك في البحث عن المعلومات القانونية.</p>
                    </div>
                </div>
                <div class="wadaq-chat-input-container">
                    <input type="text" id="wadaq-chat-input" placeholder="اكتب سؤالك هنا..." />
                    <button id="wadaq-chat-send">
                        <svg viewBox="0 0 24 24"><path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/></svg>
                    </button>
                </div>
            </div>
            <button id="wadaq-chat-toggle">
                <svg viewBox="0 0 24 24"><path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zm0 14H6l-2 2V4h16v12z"/></svg>
            </button>
        </div>
    `;

    // Insert widget
    const container = document.createElement('div');
    container.innerHTML = widgetHTML;
    document.body.appendChild(container.firstElementChild);

    // Widget logic
    const chatToggle = document.getElementById('wadaq-chat-toggle');
    const chatWindow = document.getElementById('wadaq-chat-window');
    const chatMessages = document.getElementById('wadaq-chat-messages');
    const chatInput = document.getElementById('wadaq-chat-input');
    const chatSend = document.getElementById('wadaq-chat-send');

    let isOpen = false;

    chatToggle.addEventListener('click', () => {
        isOpen = !isOpen;
        chatWindow.classList.toggle('open', isOpen);
        if (isOpen) chatInput.focus();
    });

    async function sendMessage() {
        const message = chatInput.value.trim();
        if (!message) return;

        chatInput.disabled = true;
        chatSend.disabled = true;
        addMessage(message, 'user');
        chatInput.value = '';

        const typingId = showTyping();

        try {
            const response = await fetch(`${API_URL}/chat`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message })
            });

            const data = await response.json();
            removeTyping(typingId);
            addMessage(data.answer, 'bot', data.sources, {
                grounded: data.grounded,
                confidence: data.confidence,
                fallback_used: data.fallback_used
            });
        } catch (error) {
            removeTyping(typingId);
            addMessage('عذراً، حدث خطأ. يرجى المحاولة مرة أخرى.', 'bot');
        }

        chatInput.disabled = false;
        chatSend.disabled = false;
        chatInput.focus();
    }

    function escapeHtml(text) {
        return String(text || '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function renderAnswerWithCitations(text, sources = []) {
        let html = escapeHtml(text).replace(/\n/g, '<br>');

        html = html.replace(/\[S(\d+)\]/g, (full, numberText) => {
            const idx = parseInt(numberText, 10) - 1;
            const source = sources[idx];

            if (!source || !source.url) {
                return full;
            }

            return `<a class="wadaq-inline-citation" href="${source.url}" target="_blank" rel="noopener noreferrer">[S${numberText}]</a>`;
        });

        return html;
    }

    function addMessage(text, type, sources = [], meta = null) {
        const div = document.createElement('div');
        div.className = `wadaq-message ${type}`;
        let html = type === 'bot'
            ? renderAnswerWithCitations(text, sources)
            : escapeHtml(text).replace(/\n/g, '<br>');

        if (type === 'bot' && meta && typeof meta.confidence === 'number') {
            const confidencePct = Math.round(meta.confidence * 100);
            html += `<div style="margin-top:8px;font-size:11px;color:#6b7280;">مستوى الثقة: ${confidencePct}%</div>`;
        }

        if (type === 'bot' && meta && meta.fallback_used) {
            html += '<div style="margin-top:6px;font-size:11px;color:#92400e;background:#fff7ed;padding:6px 8px;border-radius:8px;">تنبيه: هذه الإجابة عامة ومن خارج محتوى wadaq.info.</div>';
        }

        if (sources && sources.length > 0) {
            html += `<div class="sources"><div class="sources-title">📚 المصادر:</div>`;
            sources.forEach(s => {
                const scorePct = typeof s.score === 'number' ? Math.round(s.score * 100) : null;
                html += `<a href="${s.url}" target="_blank" class="source-link">${s.title}</a>`;
                if (scorePct !== null) {
                    html += `<span class="source-score">دليل ${scorePct}%</span>`;
                }
                if (s.section || s.snippet) {
                    const snippet = (s.snippet || '').slice(0, 140);
                    html += `<span class="source-meta">${s.section || ''}${snippet ? ' • ' + snippet : ''}</span>`;
                }
            });
            html += '</div>';
        }
        div.innerHTML = html;
        chatMessages.appendChild(div);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function showTyping() {
        const id = 'typing-' + Date.now();
        const div = document.createElement('div');
        div.id = id;
        div.className = 'wadaq-typing-indicator';
        div.innerHTML = '<span></span><span></span><span></span>';
        chatMessages.appendChild(div);
        chatMessages.scrollTop = chatMessages.scrollHeight;
        return id;
    }

    function removeTyping(id) {
        const el = document.getElementById(id);
        if (el) el.remove();
    }

    chatSend.addEventListener('click', sendMessage);
    chatInput.addEventListener('keypress', e => {
        if (e.key === 'Enter') sendMessage();
    });
})();
