document.addEventListener('DOMContentLoaded', () => {
    const chatContainer = document.getElementById('chat-container');
    const userInput = document.getElementById('user-input');
    const sendBtn = document.getElementById('send-btn');
    const clearBtn = document.getElementById('clear-btn');
    const sourceModal = document.getElementById('source-modal');
    const sourceList = document.getElementById('source-list');
    const closeModal = document.querySelector('.close-modal');

    let sessionId = localStorage.getItem('rescue_session_id') || null;

    userInput.addEventListener('input', () => {
        userInput.style.height = 'auto';
        userInput.style.height = `${userInput.scrollHeight}px`;
    });

    userInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    sendBtn.addEventListener('click', sendMessage);
    clearBtn.addEventListener('click', clearChat);
    attachSuggestionListeners();

    function attachSuggestionListeners() {
        document.querySelectorAll('.suggestion-chip').forEach(chip => {
            chip.addEventListener('click', () => {
                userInput.value = chip.textContent;
                sendMessage();
            });
        });
    }

    function clearChat() {
        if (!sessionId) return;

        fetch('/api/clear', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ session_id: sessionId }),
        }).then(() => {
            chatContainer.innerHTML = `
                <div class="welcome-message">
                    <div class="icon-circle">
                        <i class="fas fa-robot"></i>
                    </div>
                    <h2>Emergency Response Assistant</h2>
                    <p>I can provide immediate first aid instructions and emergency procedures based on official documentation. How can I help you today?</p>
                    <div class="suggestions">
                        <button class="suggestion-chip">Unconscious person help</button>
                        <button class="suggestion-chip">Severe bleeding response</button>
                        <button class="suggestion-chip">Earthquake safety steps</button>
                    </div>
                </div>
            `;
            attachSuggestionListeners();
        });
    }

    async function sendMessage() {
        const question = userInput.value.trim();
        if (!question) return;

        userInput.value = '';
        userInput.style.height = 'auto';
        addMessage(question, 'user');

        const typingId = showTypingIndicator();

        try {
            const response = await fetch('/api/ask', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    question,
                    session_id: sessionId,
                }),
            });

            const data = await response.json();

            if (data.session_id) {
                sessionId = data.session_id;
                localStorage.setItem('rescue_session_id', sessionId);
            }

            removeTypingIndicator(typingId);

            if (data.error) {
                addMessage(`I'm sorry, an error occurred: ${data.error}`, 'bot');
            } else {
                addMessage(data.answer, 'bot', data.sources || []);
            }
        } catch (error) {
            removeTypingIndicator(typingId);
            addMessage("I'm sorry, I couldn't reach the server. Please check your connection.", 'bot');
            console.error('Error:', error);
        }
    }

    function addMessage(text, side, sources = []) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${side}`;

        let sourcesHtml = '';
        if (sources.length > 0) {
            sourcesHtml = `
                <div class="message-info">
                    <button class="sources-btn" data-sources='${escapeAttribute(JSON.stringify(sources))}'>
                        <i class="fas fa-info-circle"></i> View Sources
                    </button>
                </div>
            `;
        }

        messageDiv.innerHTML = `
            <div class="message-bubble">${formatText(text)}</div>
            ${sourcesHtml}
        `;

        chatContainer.appendChild(messageDiv);
        chatContainer.scrollTop = chatContainer.scrollHeight;

        const sourceBtn = messageDiv.querySelector('.sources-btn');
        if (sourceBtn) {
            sourceBtn.addEventListener('click', () => {
                const sourcesData = JSON.parse(sourceBtn.getAttribute('data-sources'));
                showSources(sourcesData);
            });
        }
    }

    function formatText(text) {
        return escapeHtml(text)
            .replace(/\n/g, '<br>')
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>');
    }

    function showTypingIndicator() {
        const id = `typing-${Date.now()}`;
        const typingDiv = document.createElement('div');
        typingDiv.id = id;
        typingDiv.className = 'message bot';
        typingDiv.innerHTML = `
            <div class="typing-indicator">
                <span></span>
                <span></span>
                <span></span>
            </div>
        `;
        chatContainer.appendChild(typingDiv);
        chatContainer.scrollTop = chatContainer.scrollHeight;
        return id;
    }

    function removeTypingIndicator(id) {
        const el = document.getElementById(id);
        if (el) el.remove();
    }

    function showSources(sources) {
        sourceList.innerHTML = sources.map(src => `
            <div class="source-item">
                <div class="source-title">${escapeHtml(src.title)}</div>
                <div class="source-file"><i class="far fa-file-alt"></i> ${escapeHtml(src.filename)}</div>
                <div class="source-score">Relevance: ${Math.round(Number(src.score || 0) * 100)}%</div>
            </div>
        `).join('');
        sourceModal.style.display = 'block';
    }

    function escapeHtml(value) {
        return String(value)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#039;');
    }

    function escapeAttribute(value) {
        return escapeHtml(value);
    }

    closeModal.onclick = () => {
        sourceModal.style.display = 'none';
    };

    window.onclick = (event) => {
        if (event.target === sourceModal) {
            sourceModal.style.display = 'none';
        }
    };
});
