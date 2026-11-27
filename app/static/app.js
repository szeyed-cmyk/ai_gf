const messagesEl = document.getElementById("messages");
const input = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");
const statusEl = document.getElementById("status");
const speakToggle = document.getElementById("speakToggle");
const voiceSelect = document.getElementById("voiceSelect");

function addBubble(role, text) {
  const div = document.createElement("div");
  div.className = `bubble ${role}`;
  div.textContent = text;
  messagesEl.appendChild(div);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

async function sendMessage() {
  const message = input.value.trim();
  if (!message) return;
  addBubble("user", message);
  input.value = "";
  sendBtn.disabled = true;
  statusEl.textContent = "Sophia is thinking...";
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({message})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Request failed");
    addBubble("assistant", data.reply);
    if (speakToggle.checked) speak(data.reply);
    statusEl.textContent = "Tip: say “Remember that ...” to save a detail for future chats.";
  } catch (error) {
    addBubble("assistant", `I'm sorry, sweetheart — I couldn't reach my AI service. ${error.message}`);
    statusEl.textContent = "Check your .env settings and server logs.";
  } finally {
    sendBtn.disabled = false;
    input.focus();
  }
}

sendBtn.addEventListener("click", sendMessage);
input.addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});

function loadVoices() {
  if (!("speechSynthesis" in window)) return;
  const voices = speechSynthesis.getVoices();
  voiceSelect.innerHTML = '<option value="">Default browser voice</option>';
  voices.filter(v => /female|zira|samantha|aria|jenny|google uk english female/i.test(v.name))
    .forEach(v => {
      const option = document.createElement("option");
      option.value = v.name;
      option.textContent = `${v.name} (${v.lang})`;
      voiceSelect.appendChild(option);
    });
}
if ("speechSynthesis" in window) {
  loadVoices();
  speechSynthesis.onvoiceschanged = loadVoices;
}

function speak(text) {
  if (!("speechSynthesis" in window)) {
    statusEl.textContent = "Text-to-speech is not supported in this browser.";
    return;
  }
  speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.rate = 0.96;
  utterance.pitch = 1.12;
  const selected = speechSynthesis.getVoices().find(v => v.name === voiceSelect.value);
  if (selected) utterance.voice = selected;
  speechSynthesis.speak(utterance);
}

document.getElementById("micBtn").addEventListener("click", () => {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Recognition) {
    statusEl.textContent = "Speech recognition is unavailable here. Try Chrome or Edge with microphone permission.";
    return;
  }
  const recognition = new Recognition();
  recognition.lang = "en-US";
  recognition.interimResults = false;
  recognition.onresult = event => {
    input.value = event.results[0][0].transcript;
    sendMessage();
  };
  recognition.onerror = () => statusEl.textContent = "Microphone error. Check browser permission.";
  recognition.start();
});

const dialog = document.getElementById("memoryDialog");
document.getElementById("memoryBtn").addEventListener("click", async () => {
  await refreshMemories();
  dialog.showModal();
});
document.getElementById("closeDialog").addEventListener("click", () => dialog.close());

async function refreshMemories() {
  const response = await fetch("/api/memories");
  const data = await response.json();
  const list = document.getElementById("memoryList");
  list.replaceChildren();
  data.memories.forEach(memory => {
    const row = document.createElement("div");
    row.className = "memory-item";
    const span = document.createElement("span");
    span.textContent = memory.content;
    const button = document.createElement("button");
    button.textContent = "Delete";
    button.onclick = async () => {
      await fetch(`/api/memories/${memory.id}`, {method:"DELETE"});
      refreshMemories();
    };
    row.append(span, button);
    list.appendChild(row);
  });
  if (!data.memories.length) list.textContent = "No memories saved yet.";
}

document.getElementById("memoryForm").addEventListener("submit", async e => {
  e.preventDefault();
  const field = document.getElementById("memoryInput");
  const content = field.value.trim();
  if (!content) return;
  await fetch("/api/memories", {
    method:"POST", headers:{"Content-Type":"application/json"},
    body:JSON.stringify({content})
  });
  field.value = "";
  refreshMemories();
});

document.getElementById("clearBtn").addEventListener("click", async () => {
  if (!confirm("Delete all chat history? Saved memories will remain.")) return;
  await fetch("/api/history", {method:"DELETE"});
  messagesEl.replaceChildren();
  addBubble("assistant", "Hi again, sweetheart. What would you like to talk about?");
});
