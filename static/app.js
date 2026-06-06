document.addEventListener("DOMContentLoaded", () => {
    // ── 1. DOM Elements Binding ──────────────────────────────────────────────
    const welcomeView = document.getElementById("welcome-view");
    const chatThread = document.getElementById("chat-thread");
    const bottomBar = document.getElementById("chat-input-bar");
    const messagesList = document.getElementById("messages-list");
    
    // Inputs & Buttons
    const centralInput = document.getElementById("central-query-input");
    const centralSendBtn = document.getElementById("central-send-btn");
    const chatInput = document.getElementById("chat-query-input");
    const chatSendBtn = document.getElementById("chat-send-btn");
    
    // Processing UI
    const typingIndicator = document.getElementById("typing-indicator");
    const processingText = document.getElementById("processing-text");
    
    let timerInterval = null;
    let startTime = 0;
    
    // Dynamic status messages with warm and friendly tone
    const statusMessages = [
        "보내주신 질문을 꼼꼼하게 파악하고 정리하는 중이에요! 😊",
        "데이터베이스에서 관련 금융 규제와 법령을 샅샅이 찾아보고 있어요. 📚",
        "조회된 법령과 질문하신 내용을 꼼꼼하게 대조하며 분석하고 있답니다. ⚖️",
        "마지막으로 비즈니스 대비책을 정리하여 깔끔한 의견서로 다듬고 있어요. 조금만 기다려주세요! ✍️"
    ];
    
    // Configure Marked.js options
    marked.setOptions({
        gfm: true,
        breaks: true,
        headerIds: false,
        mangle: false
    });

    // ── 2. Event Listeners ────────────────────────────────────────────────────
    
    // Real-time character counter & auto-resize for textarea
    centralInput.addEventListener("input", () => {
        const count = centralInput.value.length;
        document.querySelector(".char-count").textContent = `${count}자`;
    });

    chatInput.addEventListener("input", () => {
        chatInput.style.height = "auto";
        chatInput.style.height = `${chatInput.scrollHeight}px`;
    });

    // Send Actions
    centralSendBtn.addEventListener("click", () => {
        const query = centralInput.value.trim();
        if (query) {
            startChatSession(query);
        }
    });

    centralInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            const query = centralInput.value.trim();
            if (query) {
                startChatSession(query);
            }
        }
    });

    chatSendBtn.addEventListener("click", () => {
        const query = chatInput.value.trim();
        if (query) {
            sendMessage(query);
        }
    });

    chatInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            const query = chatInput.value.trim();
            if (query) {
                sendMessage(query);
            }
        }
    });

    // ── 3. Chat Mechanics ─────────────────────────────────────────────────────

    // Transitions view from welcome screen to active thread on first query
    function startChatSession(initialQuery) {
        welcomeView.classList.add("hidden");
        chatThread.classList.remove("hidden");
        bottomBar.classList.remove("hidden");
        
        sendMessage(initialQuery);
    }

    // Main action to send message to FastAPI compliance pipeline
    async function sendMessage(query) {
        // Clear inputs
        centralInput.value = "";
        chatInput.value = "";
        chatInput.style.height = "auto";
        
        // Append user bubble
        appendMessageBubble(query, "user");
        scrollToBottom();
        
        // Show indicator and start timer
        showTypingIndicator();
        
        try {
            const response = await fetch("/compliance", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ query: query })
            });
            
            if (!response.ok) {
                throw new Error(`Server returned error: ${response.status}`);
            }
            
            const data = await response.json();
            hideTypingIndicator();
            
            if (data.status === "ok") {
                // Render final report markdown
                appendMessageBubble(data.report, "ai");
            } else if (data.status === "short_circuit") {
                // Render refusal message (OOD / Confidence gate)
                appendMessageBubble(`> **⚠️ 조기 종료 알림**\n> \n> ${data.message}`, "ai");
            } else {
                appendMessageBubble(`**검토 결과 처리 실패**: 알 수 없는 응답 상태입니다.`, "ai");
            }
        } catch (error) {
            hideTypingIndicator();
            appendMessageBubble(`**❌ 통신 오류 발생**: ${error.message}. 서버 콘솔 로그를 확인해 주세요.`, "ai");
        }
        
        scrollToBottom();
    }

    // ── 4. Helper Functions ───────────────────────────────────────────────────

    function appendMessageBubble(text, sender) {
        const bubble = document.createElement("div");
        bubble.className = `message-bubble ${sender}`;
        
        const avatar = document.createElement("div");
        avatar.className = sender === "user" ? "user-avatar" : "ai-avatar";
        avatar.innerHTML = sender === "user" ? '<i class="fa-solid fa-user"></i>' : '<i class="fa-solid fa-robot"></i>';
        
        const content = document.createElement("div");
        content.className = "bubble-content";
        
        if (sender === "ai") {
            // Render Markdown safely to HTML
            content.innerHTML = marked.parse(text);
        } else {
            // Text plain render
            content.textContent = text;
        }
        
        bubble.appendChild(avatar);
        bubble.appendChild(content);
        messagesList.appendChild(bubble);
    }

    function showTypingIndicator() {
        typingIndicator.classList.remove("hidden");
        processingText.textContent = statusMessages[0];
        
        startTime = Date.now();
        timerInterval = setInterval(() => {
            const elapsed = (Date.now() - startTime) / 1000;
            
            // Transition messages sequentially every 2.5 seconds to feel dynamic and smooth
            if (elapsed < 2.5) {
                processingText.textContent = statusMessages[0];
            } else if (elapsed < 5.0) {
                processingText.textContent = statusMessages[1];
            } else if (elapsed < 7.5) {
                processingText.textContent = statusMessages[2];
            } else {
                processingText.textContent = statusMessages[3];
            }
        }, 200);
    }

    function hideTypingIndicator() {
        typingIndicator.classList.add("hidden");
        if (timerInterval) {
            clearInterval(timerInterval);
            timerInterval = null;
        }
    }

    function scrollToBottom() {
        const workspace = document.getElementById("chat-workspace");
        workspace.scrollTop = workspace.scrollHeight;
    }
});
