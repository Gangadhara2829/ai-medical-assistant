/* ==========================================================================
   Voice Symptom Input using Web Speech Recognition (voice_symptoms.js)
   ========================================================================== */

document.addEventListener("DOMContentLoaded", function () {
    const voiceBtn = document.getElementById("start-voice-input");
    const voiceStatus = document.getElementById("voice-status-indicator");
    
    if (!voiceBtn) return;
    
    // Check browser compatibility
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    
    if (!SpeechRecognition) {
        voiceBtn.disabled = true;
        voiceStatus.innerText = "Voice input unsupported by this browser. Please use Chrome/Edge.";
        voiceStatus.classList.add("text-danger");
        return;
    }
    
    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.lang = 'en-US';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    function stopRecordingVisuals() {
        voiceBtn.classList.remove("btn-danger");
        const container = document.getElementById("mic-animation-container");
        if (container) {
            container.classList.remove("recording");
        }
    }
    
    voiceBtn.addEventListener("click", function () {
        try {
            recognition.start();
            voiceStatus.innerText = "Listening... Speak your symptoms clearly.";
            voiceStatus.classList.remove("text-success", "text-danger");
            voiceStatus.classList.add("text-info");
            voiceBtn.classList.add("btn-danger");
            
            const container = document.getElementById("mic-animation-container");
            if (container) {
                container.classList.add("recording");
            }
        } catch (e) {
            // Already started or blocked
        }
    });
    
    recognition.onresult = function (event) {
        const transcript = event.results[0][0].transcript.toLowerCase();
        voiceStatus.innerText = `Heard: "${transcript}"`;
        voiceStatus.classList.replace("text-info", "text-success");
        stopRecordingVisuals();
        
        // Match keywords to symptoms checkboxes
        const symptomMappings = {
            "fever": ["fever", "temperature", "hot", "feverish"],
            "cough": ["cough", "coughing"],
            "headache": ["headache", "migraine", "head pain"],
            "fatigue": ["fatigue", "tired", "weak", "exhausted", "sleepy"],
            "vomiting": ["vomit", "vomiting", "nausea", "throwing up", "puke"],
            "chest_pain": ["chest pain", "chest tightness", "heart pain"],
            "body_pain": ["body pain", "muscle pain", "aches", "sore body"],
            "sore_throat": ["sore throat", "throat pain", "throat irritation"],
            "breathing_difficulty": ["breathing difficulty", "short of breath", "breathless", "asthma"],
            "stomach_pain": ["stomach pain", "belly ache", "tummy ache", "abdominal pain"]
        };
        
        // Loop and check checkboxes
        let matched = 0;
        for (const [symptomId, keywords] of Object.entries(symptomMappings)) {
            const checkbox = document.getElementById(`symptom_${symptomId}`);
            if (checkbox) {
                // If transcript contains any keywords, check it
                const found = keywords.some(keyword => transcript.includes(keyword));
                if (found) {
                    checkbox.checked = true;
                    matched++;
                    
                    // Sync card active state styling dynamically
                    if (typeof syncCardActive === "function") {
                        syncCardActive(symptomId);
                    }
                }
            }
        }
        
        if (matched > 0) {
            voiceStatus.innerText += ` (Checked ${matched} symptoms)`;
        } else {
            voiceStatus.innerText += " (No matching symptoms detected. Try again.)";
            voiceStatus.classList.replace("text-success", "text-warning");
        }
    };
    
    recognition.onerror = function (event) {
        voiceStatus.innerText = `Error occurred: ${event.error}`;
        voiceStatus.classList.replace("text-info", "text-danger");
        stopRecordingVisuals();
    };
    
    recognition.onend = function () {
        stopRecordingVisuals();
    };
});
