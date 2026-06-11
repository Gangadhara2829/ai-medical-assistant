/* ==========================================================================
   Antigravity Premium Medical Chatbot Interface (chatbot.js)
   ========================================================================== */

document.addEventListener("DOMContentLoaded", function () {
    const chatHistory = document.getElementById("chat-history");
    const chatInput = document.getElementById("chat-input");
    const chatSendBtn = document.getElementById("chat-send");
    
    if (!chatHistory || !chatInput || !chatSendBtn) return;
    
    // Retrieve CSRF token
    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }
    const csrftoken = getCookie('csrftoken');

    function appendMessage(text, isUser) {
        const bubble = document.createElement("div");
        bubble.classList.add("chat-message", isUser ? "message-user" : "message-bot");
        
        // Simple Markdown bold to HTML bold transformation
        let formattedText = text
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/\n/g, '<br>');
            
        bubble.innerHTML = formattedText;
        chatHistory.appendChild(bubble);
        chatHistory.scrollTop = chatHistory.scrollHeight;
    }

    function sendChatMessage() {
        const messageText = chatInput.value.trim();
        if (!messageText) return;
        
        appendMessage(messageText, true);
        chatInput.value = "";
        
        // Append loader
        const loader = document.createElement("div");
        loader.classList.add("chat-message", "message-bot", "text-muted", "chat-loader");
        loader.innerText = "Analyzing query...";
        chatHistory.appendChild(loader);
        chatHistory.scrollTop = chatHistory.scrollHeight;
        
        fetch("/api/medical/chatbot/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": csrftoken
            },
            body: JSON.stringify({ message: messageText })
        })
        .then(response => {
            if (!response.ok) throw new Error("API Connection Failed");
            return response.json();
        })
        .then(data => {
            // Remove loader
            const loaders = chatHistory.getElementsByClassName("chat-loader");
            if (loaders.length > 0) {
                loaders[0].remove();
            }
            appendMessage(data.reply, false);
        })
        .catch(err => {
            const loaders = chatHistory.getElementsByClassName("chat-loader");
            if (loaders.length > 0) {
                loaders[0].remove();
            }
            appendMessage("I am currently experiencing connection issues. Please try again or consult the symptom checker.", false);
        });
    }

    chatSendBtn.addEventListener("click", sendChatMessage);
    chatInput.addEventListener("keypress", function (e) {
        if (e.key === "Enter") {
            sendChatMessage();
        }
    });
});
