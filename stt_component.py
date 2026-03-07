"""
Custom Streamlit component for continuous speech-to-speech communication.
This component handles:
1. Speech Recognition (STT) - Using Web Speech API
2. Communication with Sarvam AI API
3. Text-to-Speech (TTS) - Using Web Speech Synthesis API
"""

import streamlit as st
import streamlit.components.v1 as components
import json

# Create the custom component
def stt_component(api_key, height=0):
    """
    Speech-to-Speech component that provides continuous voice communication.
    
    Args:
        api_key: Sarvam API key for AI responses
        height: Height of the component (0 for hidden)
    
    Returns:
        dict with 'transcript', 'response', and 'status'
    """
    
    # JavaScript code for continuous speech-to-speech
    stt_html = """
    <div id="stt-container" style="display: none;"></div>
    
    <script>
    (function() {
        // Configuration
        const API_KEY = "{{API_KEY}}";
        const API_URL = "https://api.sarvam.ai/v1/chat/completions";
        
        // State
        let recognition = null;
        let isListening = false;
        let isProcessing = false;
        let conversationHistory = [];
        
        // Initialize speech recognition
        function initSpeechRecognition() {
            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            
            if (!SpeechRecognition) {
                console.error("Speech recognition not supported");
                window.parent.postMessage({
                    type: 'stt_error', 
                    error: 'Speech recognition not supported in this browser'
                }, '*');
                return null;
            }
            
            const rec = new SpeechRecognition();
            rec.continuous = true;
            rec.interimResults = true;
            rec.lang = 'en-US';
            rec.maxAlternatives = 1;
            
            rec.onresult = function(event) {
                let transcript = '';
                for (let i = event.resultIndex; i < event.results.length; i++) {
                    if (event.results[i].isFinal) {
                        transcript += event.results[i][0].transcript;
                    }
                }
                
                if (transcript.trim()) {
                    console.log("User said:", transcript);
                    window.parent.postMessage({
                        type: 'stt_transcript',
                        text: transcript.trim()
                    }, '*');
                    
                    // Process the speech
                    processUserMessage(transcript.trim());
                }
            };
            
            rec.onerror = function(event) {
                console.error("Speech recognition error:", event.error);
                if (event.error === 'no-speech') {
                    // Restart listening
                    if (isListening && !isProcessing) {
                        restartRecognition();
                    }
                }
            };
            
            rec.onend = function() {
                // Automatically restart if still in listening mode
                if (isListening && !isProcessing) {
                    try {
                        rec.start();
                    } catch(e) {
                        console.log("Restart error:", e);
                    }
                }
            };
            
            return rec;
        }
        
        // Restart recognition after a short delay
        function restartRecognition() {
            if (recognition && isListening) {
                setTimeout(function() {
                    try {
                        recognition.start();
                    } catch(e) {
                        console.log("Could not restart:", e);
                    }
                }, 500);
            }
        }
        
        // Speak text using TTS
        function speakText(text) {
            if (!text) return;
            
            // Cancel any ongoing speech
            window.speechSynthesis.cancel();
            
            const utterance = new SpeechSynthesisUtterance(text);
            utterance.rate = 1.0;
            utterance.pitch = 1.0;
            utterance.volume = 1.0;
            utterance.lang = 'en-US';
            
            // Try to get a good voice
            const voices = window.speechSynthesis.getVoices();
            const preferredVoices = ['Google US English', 'Microsoft Zira', 'Samantha', 'English United Kingdom'];
            
            for (let i = 0; i < voices.length; i++) {
                for (let j = 0; j < preferredVoices.length; j++) {
                    if (voices[i].name.includes(preferredVoices[j])) {
                        utterance.voice = voices[i];
                        break;
                    }
                }
                if (utterance.voice) break;
            }
            
            utterance.onstart = function() {
                console.log("TTS started");
                window.parent.postMessage({type: 'stt_speaking', speaking: true}, '*');
            };
            
            utterance.onend = function() {
                console.log("TTS ended");
                window.parent.postMessage({type: 'stt_speaking', speaking: false}, '*');
                // Restart listening after speaking
                isProcessing = false;
                restartRecognition();
            };
            
            utterance.onerror = function(event) {
                console.error("TTS error:", event);
                window.parent.postMessage({type: 'stt_speaking', speaking: false}, '*');
                isProcessing = false;
                restartRecognition();
            };
            
            window.speechSynthesis.speak(utterance);
        }
        
        // Process user message through Sarvam API
        async function processUserMessage(text) {
            if (isProcessing) return;
            
            // Check for exit commands
            const lowerText = text.toLowerCase();
            if (lowerText.includes('stop') || lowerText.includes('exit') || lowerText.includes('quit')) {
                speakText("Goodbye! Ending the conversation.");
                stopListening();
                window.parent.postMessage({type: 'stt_status', status: 'stopped'}, '*');
                return;
            }
            
            isProcessing = true;
            
            try {
                // Prepare messages
                const messages = [
                    {role: "system", content: "You are a helpful, friendly AI assistant. Keep responses concise and natural, as this is a voice conversation. Respond to user queries helpfully."}
                ];
                
                // Add recent conversation history
                const recentHistory = conversationHistory.slice(-6);
                messages.push(...recentHistory);
                
                // Add current message
                messages.push({role: "user", content: text});
                
                // Add to conversation
                conversationHistory.push({role: "user", content: text});
                
                console.log("Calling Sarvam API...");
                window.parent.postMessage({type: 'stt_processing', processing: true}, '*');
                
                const response = await fetch(API_URL, {
                    method: 'POST',
                    headers: {
                        'Authorization': 'Bearer ' + API_KEY,
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        model: 'sarvam-30b',
                        messages: messages,
                        temperature: 0.7,
                        max_tokens: 500
                    })
                });
                
                if (!response.ok) {
                    throw new Error('API error: ' + response.status);
                }
                
                const data = await response.json();
                const aiResponse = data.choices[0].message.content;
                
                console.log("AI response:", aiResponse);
                
                // Add AI response to conversation
                conversationHistory.push({role: "assistant", content: aiResponse});
                
                // Send response to Streamlit
                window.parent.postMessage({
                    type: 'stt_response',
                    user_text: text,
                    ai_response: aiResponse
                }, '*');
                
                // Speak the response
                speakText(aiResponse);
                
            } catch (error) {
                console.error("Error:", error);
                window.parent.postMessage({
                    type: 'stt_error',
                    error: error.message
                }, '*');
                speakText("Sorry, I encountered an error. Please try again.");
                isProcessing = false;
                restartRecognition();
            }
            
            window.parent.postMessage({type: 'stt_processing', processing: false}, '*');
        }
        
        // Start listening
        function startListening() {
            if (!recognition) {
                recognition = initSpeechRecognition();
            }
            
            if (recognition && !isListening) {
                isListening = true;
                isProcessing = false;
                conversationHistory = [];
                
                try {
                    recognition.start();
                    console.log("Started listening");
                    window.parent.postMessage({type: 'stt_status', status: 'listening'}, '*');
                } catch(e) {
                    console.error("Start error:", e);
                }
            }
        }
        
        // Stop listening
        function stopListening() {
            if (recognition && isListening) {
                isListening = false;
                isProcessing = true; // Prevent restart
                
                try {
                    recognition.stop();
                    console.log("Stopped listening");
                    window.parent.postMessage({type: 'stt_status', status: 'stopped'}, '*');
                } catch(e) {
                    console.error("Stop error:", e);
                }
            }
        }
        
        // Wait for voices to load, then start
        function init() {
            // Load voices
            if (window.speechSynthesis.getVoices().length === 0) {
                window.speechSynthesis.onvoiceschanged = function() {
                    console.log("Voices loaded");
                };
            }
            
            // Listen for messages from Streamlit
            window.addEventListener('message', function(event) {
                const data = event.data;
                
                if (data.type === 'stt_start') {
                    startListening();
                } else if (data.type === 'stt_stop') {
                    stopListening();
                } else if (data.type === 'stt_speak') {
                    speakText(data.text);
                }
            });
            
            // Notify that component is ready
            window.parent.postMessage({type: 'stt_ready', ready: true}, '*');
        }
        
        // Initialize when DOM is ready
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', init);
        } else {
            init();
        }
    })();
    </script>
    """
    
    # Replace API key placeholder
    stt_html = stt_html.replace("{{API_KEY}}", api_key)
    
    # Render the component
    component = components.html(stt_html, height=height)
    
    return component

# Function to display the speech-to-speech control panel in the main app
def display_stt_controls():
    """Display controls for speech-to-speech mode"""
    
    # Initialize session state
    if 'stt_active' not in st.session_state:
        st.session_state.stt_active = False
    
    if 'stt_status' not in st.session_state:
        st.session_state.stt_status = 'idle'
    
    # Create control panel
    col1, col2 = st.columns([3, 1])
    
    with col1:
        # Toggle for continuous mode
        new_state = st.toggle(
            "🎙️ Continuous Voice Mode",
            value=st.session_state.stt_active,
            help="Enable continuous speech-to-speech conversation"
        )
        
        if new_state != st.session_state.stt_active:
            st.session_state.stt_active = new_state
    
    with col2:
        # Status indicator
        status_colors = {
            'idle': '⚪',
            'listening': '🔵',
            'processing': '🟡',
            'speaking': '🟢',
            'stopped': '🔴'
        }
        status_text = {
            'idle': 'Ready',
            'listening': 'Listening...',
            'processing': 'Thinking...',
            'speaking': 'Speaking...',
            'stopped': 'Stopped'
        }
        st.markdown(f"**Status:** {status_colors.get(st.session_state.stt_status, '⚪')} {status_text.get(st.session_state.stt_status, 'Ready')}")
    
    # Render the STT component when active
    if st.session_state.stt_active:
        st.info("🎙️ **Voice Mode Active** - Speak naturally! Say 'stop' or 'exit' to end the conversation.")
        
        # Load the speech-to-speech component
        try:
            stt_component(st.secrets.get("SARVAM_API_KEY", ""), height=0)
        except Exception as e:
            st.error(f"Error initializing voice mode: {e}")
        
        # Add manual controls
        st.markdown("---")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("🗣️ Send Voice Command", use_container_width=True):
                # This will be handled by the component
                pass
        with c2:
            if st.button("⏹️ Stop Voice Mode", use_container_width=True):
                st.session_state.stt_active = False
                st.rerun()

