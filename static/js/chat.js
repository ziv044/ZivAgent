// Chat functionality for ZivAgent

let conversationId = null;

const chatMessages = document.getElementById('chat-messages');
const chatForm = document.getElementById('chat-form');
const chatInput = document.getElementById('chat-input');
const sendBtn = document.getElementById('send-btn');
const newChatBtn = document.getElementById('new-chat');

// New chat button
newChatBtn.addEventListener('click', () => {
    conversationId = null;
    chatMessages.innerHTML = `
        <div class="message assistant">
            <div class="message-content">
                Hello! I'm your personal assistant. How can I help you today?
            </div>
        </div>
    `;
});

// Send message
chatForm.addEventListener('submit', async (e) => {
    e.preventDefault();

    const message = chatInput.value.trim();
    if (!message) return;

    // Add user message to UI
    addMessage(message, 'user');
    chatInput.value = '';
    sendBtn.disabled = true;

    // Add typing indicator
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message assistant typing';
    typingDiv.innerHTML = `
        <div class="message-content">
            <div class="typing-indicator">
                <span></span><span></span><span></span>
            </div>
        </div>
    `;
    chatMessages.appendChild(typingDiv);
    scrollToBottom();

    try {
        // Use streaming endpoint
        const response = await fetch('/api/chat/stream', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message: message,
                conversation_id: conversationId
            })
        });

        // Remove typing indicator
        typingDiv.remove();

        // Create assistant message container
        const assistantDiv = document.createElement('div');
        assistantDiv.className = 'message assistant';
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        assistantDiv.appendChild(contentDiv);
        chatMessages.appendChild(assistantDiv);

        // Read stream
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let assistantMessage = '';

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            const chunk = decoder.decode(value);
            const lines = chunk.split('\n');

            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.slice(6));

                        if (data.text) {
                            assistantMessage += data.text;
                            contentDiv.innerHTML = formatMessage(assistantMessage);
                            scrollToBottom();
                        }

                        if (data.done && data.conversation_id) {
                            conversationId = data.conversation_id;
                        }

                        if (data.error) {
                            contentDiv.innerHTML = `<span style="color: red;">Error: ${data.error}</span>`;
                        }
                    } catch (e) {
                        // Ignore parse errors
                    }
                }
            }
        }

    } catch (error) {
        typingDiv.remove();
        addMessage(`Error: ${error.message}`, 'assistant');
    }

    sendBtn.disabled = false;
    chatInput.focus();
});

function addMessage(content, role) {
    const div = document.createElement('div');
    div.className = `message ${role}`;
    div.innerHTML = `<div class="message-content">${formatMessage(content)}</div>`;
    chatMessages.appendChild(div);
    scrollToBottom();
}

function formatMessage(text) {
    // Basic markdown-like formatting
    return text
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/`(.*?)`/g, '<code>$1</code>')
        .replace(/\n/g, '<br>');
}

function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Focus input on load
chatInput.focus();
