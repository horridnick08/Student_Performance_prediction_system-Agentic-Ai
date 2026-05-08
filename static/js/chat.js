/* chat.js — StudyBot AI Assistant */

let voiceEnabled = false;
let preferredVoice = null;

window.setAvatarState = function (state) {
  const avatar = document.getElementById('assistantAvatar');
  if (avatar) {
    avatar.className = 'assistant-avatar avatar-' + state;
    if (state === 'idle') avatar.textContent = '🤖';
    else if (state === 'thinking') avatar.textContent = '🤔';
    else if (state === 'happy' || state === 'success') avatar.textContent = '😄';
    else if (state === 'sad') avatar.textContent = '😢';
    else if (state === 'excited' || state === 'speaking') avatar.textContent = '🤩';
    else avatar.textContent = '🤖';
  }
};

window.toggleChat = function (e) {
  if (e) e.preventDefault();
  
  const container = document.getElementById('assistantContainer');
  const chatInput = document.getElementById('chatInput');

  if (!container) return;

  container.classList.toggle('is-open');

  if (container.classList.contains('is-open')) {
    if (chatInput) {
      setTimeout(() => chatInput.focus(), 300); // Wait for transition
    }
  }
};

if (window.speechSynthesis) {
  window.speechSynthesis.onvoiceschanged = () => {
    const voices = window.speechSynthesis.getVoices();
    preferredVoice = voices.find(v => v.name.includes('Google') && (v.lang.includes('en-IN') || v.lang.includes('hi')))
      || voices.find(v => v.name.includes('Natural'))
      || voices.find(v => v.lang.includes('en-IN'))
      || voices[0];
  };
}

function speakText(text) {
  if (!voiceEnabled || !window.speechSynthesis) return;
  window.speechSynthesis.cancel();

  // Clean text for natural speech
let cleanText = text
  .replace(/https?:\/\/\S+/g, '')   // remove URLs
  .replace(/<[^>]*>/g, '')          // remove HTML
  .replace(/[*_~#`]/g, '')          // remove markdown
  .replace(/\s+/g, ' ')             // clean spaces
  .trim();

  if (!cleanText) return;

  const msg = new SpeechSynthesisUtterance(cleanText);
  msg.rate = 1;
  msg.pitch = 1;
  msg.lang = "en-IN";
  if (preferredVoice) msg.voice = preferredVoice;

  msg.onstart = () => window.setAvatarState('speaking');
  msg.onend = () => window.setAvatarState('idle');

  window.speechSynthesis.speak(msg);
}

document.addEventListener('DOMContentLoaded', () => {
  const avatarBtn = document.getElementById('assistantAvatar');
  const chatClose = document.getElementById('chatClose');
  const chatForm = document.getElementById('chatForm');
  const chatInput = document.getElementById('chatInput');
  const chatMessages = document.getElementById('chatMessages');
  const voiceToggleBtn = document.getElementById('voiceToggleBtn');
  const container = document.getElementById('assistantContainer');

  if (avatarBtn) {
    avatarBtn.addEventListener('click', () => {
      if (!container.classList.contains('is-open')) {
        window.toggleChat();
      }
    });
  }

  if (chatClose) {
    chatClose.addEventListener('click', window.toggleChat);
  }

  if (!container || !chatForm) return;

  // Toggle Voice
  if (voiceToggleBtn) {
    voiceToggleBtn.addEventListener('click', () => {
      voiceEnabled = !voiceEnabled;
      voiceToggleBtn.style.opacity = voiceEnabled ? '1' : '0.5';
      if (!voiceEnabled) window.speechSynthesis.cancel();
    });
  }

  // Initial proactive message
  setTimeout(async () => {
    try {
      const res = await fetch('/api/chat-proactive');
      const data = await res.json();
      if (data.success) {
        addMessage(data.response, 'bot');
        speakText(data.response);
      }
    } catch (e) {
      addMessage("Hey! Ready to study today? 🚀", 'bot');
    }
  }, 1000);



  chatForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const userMessage = chatInput.value.trim();
    if (!userMessage) return;

    addMessage(userMessage, 'user');
    chatInput.value = '';

    // Typing indicator
    const typingId = 'typing-' + Date.now();
    addMessage("...", 'bot', typingId);
    window.setAvatarState('thinking');

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ message: userMessage })
      });
      
      const text = await res.text();
      let data;
      try {
        data = JSON.parse(text);
      } catch (e) {
        throw new Error("Backend returned non-JSON");
      }

      const typingEl = document.getElementById(typingId);
      if (typingEl) typingEl.remove();

      if (data.success) {
        addMessage(data.response, 'bot');
        speakText(data.response);

        // Handle local actions
        if (data.action === "start_timer") {
          window.setAvatarState('success');
          setTimeout(() => {
            if (window.location.pathname === '/study') {
              // Try to interact with local page logic if it exists
              const btn = document.querySelector(`.mode-btn[data-min="${data.action_data.duration}"]`);
              if (btn) btn.click();
              const startBtn = document.getElementById('btnStart');
              if (startBtn && startBtn.textContent.includes('Start')) startBtn.click();
            } else {
              window.location.href = `/study?timer=${data.action_data.duration}`;
            }
          }, 1500);
        } else if (data.action === "open_url") {
          window.setAvatarState('success');
          setTimeout(() => {
            window.open(data.url, '_blank');
          }, 1500);
        } else if (data.action === "refresh_dashboard") {
          window.setAvatarState('success');
          setTimeout(() => {
            window.location.reload();
          }, 2000);
        } else {
          // just reply
          if (!voiceEnabled) window.setAvatarState('idle');
        }
      } else {
        window.setAvatarState('idle');
        addMessage(`Error: ${data.error}`, 'bot');
      }
    } catch (err) {
      window.setAvatarState('idle');
      const typingEl = document.getElementById(typingId);
      if (typingEl) typingEl.remove();
      addMessage(`Network error: ${err.message}`, 'bot');
    }
  });

  function addMessage(text, sender, id = null) {
    // Format newlines
    text = text.replace(/\\n/g, '<br>');
    const div = document.createElement('div');
    div.className = 'chat-msg ' + sender;
    if (id) div.id = id;
    div.innerHTML = text; // use innerHTML for <br> support
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  // Speech Recognition (Mic Input)
  const micBtn = document.getElementById('micBtn');
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (micBtn && SpeechRecognition) {
    const recognition = new SpeechRecognition();
    recognition.lang = 'en-IN'; // Allows Hinglish to be caught decently
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    micBtn.addEventListener('click', () => {
      micBtn.classList.add('listening');
      window.setAvatarState('listening');
      recognition.start();
    });

    recognition.addEventListener('result', (e) => {
      const transcript = e.results[0][0].transcript;
      chatInput.value = transcript;
      micBtn.classList.remove('listening');
      window.setAvatarState('thinking');
      // Auto submit
      chatForm.dispatchEvent(new Event('submit', { cancelable: true, bubbles: true }));
    });

    recognition.addEventListener('end', () => {
      micBtn.classList.remove('listening');
      const avatar = document.getElementById('assistantAvatar');
      if (avatar && avatar.className.includes('listening')) {
        window.setAvatarState('idle');
      }
    });

    recognition.addEventListener('error', (e) => {
      micBtn.classList.remove('listening');
      window.setAvatarState('idle');
      console.warn('Speech recognition error:', e.error);
    });
  } else if (micBtn) {
    micBtn.style.display = 'none'; // hide if unsupported
  }
});

// Global function to allow other scripts to trigger robot reactions
window.robotReact = function (mood, message = null) {
  const avatar = document.getElementById('assistantAvatar');
  if (!avatar) return;

  window.setAvatarState(mood);

  if (message) {
    const chatMessages = document.getElementById('chatMessages');
    if (chatMessages) {
      const div = document.createElement('div');
      div.className = 'chat-msg bot';
      div.textContent = message;
      chatMessages.appendChild(div);
      chatMessages.scrollTop = chatMessages.scrollHeight;

      // Auto-speak if enabled
      if (voiceEnabled && window.speechSynthesis) {
        speakText(message);
      }
    }

    const container = document.getElementById('assistantContainer');
    if (container && !container.classList.contains('is-open')) {
      container.classList.add('is-open');
      setTimeout(() => { container.classList.remove('is-open'); }, 4000);
    }
  }
};
