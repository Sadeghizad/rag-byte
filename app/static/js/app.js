document.addEventListener("DOMContentLoaded", () => {
    loadHistory();
});

function loadHistory() {
    const chatBox = document.getElementById("chat-box");
    chatBox.innerHTML = "";

    if (window.INITIAL_MESSAGES && window.INITIAL_MESSAGES.length > 0) {
        window.INITIAL_MESSAGES.forEach(msg => {
            addMessage(msg.role, msg.content);
        });
    }
}

async function sendQuestion() {
    const input = document.getElementById("question");
    const btn = document.querySelector("button");
    const text = input.value.trim();

    if (!text) return;

    addMessage("user", text);
    input.value = "";
    
    btn.disabled = true;
    btn.textContent = "Processing...";

    const chatBox = document.getElementById("chat-box");
    
    const loadingDiv = document.createElement("div");
    loadingDiv.className = "message assistant loading";
    loadingDiv.innerHTML = "<i>Thinking...</i>";
    chatBox.appendChild(loadingDiv);
    chatBox.scrollTop = chatBox.scrollHeight;

    try {
        const response = await fetch("/documents/" + docId + "/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ question: text })
        });

        const data = await response.json();
        
        // حذف انیمیشن لودینگ
        if (chatBox.contains(loadingDiv)) {
            chatBox.removeChild(loadingDiv);
        }

        if (response.ok) {
            addMessage("assistant", data.answer);
        } else {
            addMessage("assistant", "Error: " + (data.error || "Something went wrong"));
        }
    } catch (e) {
        if (chatBox.contains(loadingDiv)) {
            chatBox.removeChild(loadingDiv);
        }
        addMessage("assistant", "Connection error: " + e.message);
    } finally {
        btn.disabled = false;
        btn.textContent = "Send";
        chatBox.scrollTop = chatBox.scrollHeight;
    }
}

function addMessage(role, text) {
    const box = document.getElementById("chat-box");
    const div = document.createElement("div");
    div.className = "message " + role;
    
    div.innerHTML = "<b>" + (role === "user" ? "You" : "Assistant") + ":</b> " + text;
    
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
}
