import streamlit as st
import speech_recognition as sr
import requests
import json
import time
import os
from datetime import datetime

# Page configuration
st.set_page_config(
    page_title="Sarvam AI Chatbot",
    page_icon="🎤",
    layout="wide"
)

# Initialize session state for chat history and speech-to-speech mode
if 'messages' not in st.session_state:
    st.session_state.messages = []

if 'speech_mode_active' not in st.session_state:
    st.session_state.speech_mode_active = False

if 'is_listening' not in st.session_state:
    st.session_state.is_listening = False

if 'is_speaking' not in st.session_state:
    st.session_state.is_speaking = False

# Load API key from secrets
try:
    api_key = st.secrets["SARVAM_API_KEY"]
except FileNotFoundError:
    st.error("⚠️ secrets.toml file not found")
    st.stop()
except KeyError:
    st.error("⚠️ SARVAM_API_KEY not found in secrets.toml")
    st.stop()

def speak_text_browser(text):
    """Convert text to speech using Browser Speech API - plays directly without media player"""
    if not text or not text.strip():
        return

    # Escape text for JavaScript
    escaped_text = text.replace('"', '\\"').replace("'", "\\'").replace('\n', ' ').replace('\r', '')

    # Browser-based TTS using HTML5 Speech Synthesis API
    # This plays audio directly in browser without opening any media player
    js_code = f"""
    <script>
    function speakText() {{
        if ('speechSynthesis' in window) {{
            // Cancel any ongoing speech
            speechSynthesis.cancel();
            
            var utterance = new SpeechSynthesisUtterance("{escaped_text}");
            utterance.rate = 1.0;  // Normal speed
            utterance.pitch = 1.0;
            utterance.volume = 1.0;
            utterance.lang = 'en-US';

            // Try to find a good English voice
            var voices = speechSynthesis.getVoices();
            var preferredVoices = ['Google US English', 'Microsoft Zira', 'Samantha', 'English United Kingdom'];
            
            for (var i = 0; i < voices.length; i++) {{
                for (var j = 0; j < preferredVoices.length; j++) {{
                    if (voices[i].name.includes(preferredVoices[j])) {{
                        utterance.voice = voices[i];
                        break;
                    }}
                }}
                if (utterance.voice) break;
            }}

            // Speak the text
            speechSynthesis.speak(utterance);
            
            // Notify Streamlit that speech is complete
            window.parent.postMessage({{type: 'speechComplete', done: true}}, '*');
        }} else {{
            window.parent.postMessage({{type: 'speechComplete', done: false, error: 'not supported'}}, '*');
        }}
    }}
    
    // Wait for voices to load
    if (speechSynthesis.getVoices().length > 0) {{
        speakText();
    }} else {{
        speechSynthesis.onvoiceschanged = function() {{
            speakText();
        }};
    }}
    </script>
    """

    try:
        import streamlit.components.v1 as components
        components.html(js_code, height=0, width=0)
    except Exception as e:
        st.warning(f"Browser TTS error: {e}")

def recognize_speech():
    """Capture speech from microphone and convert to text"""
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        st.info("🎤 Listening... Speak now!")
        # Adjust for ambient noise
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        try:
            # Listen for speech
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=10)
            st.info("🔄 Processing speech...")
            # Convert speech to text
            text = recognizer.recognize_google(audio)
            return text
        except sr.WaitTimeoutError:
            st.error("⏰ No speech detected. Please try again.")
            return None
        except sr.UnknownValueError:
            st.error("❌ Could not understand the speech. Please speak clearly.")
            return None
        except sr.RequestError as e:
            st.error(f"❌ Speech recognition service error: {str(e)}")
            return None
        except Exception as e:
            st.error(f"❌ Error in speech recognition: {str(e)}")
            return None

def get_news():
    """Fetch latest news headlines"""
    try:
        # Using a free news API (you can get your own API key from newsapi.org)
        news_api_key = "your_news_api_key_here"  # Replace with actual key or add to secrets

        if news_api_key == "your_news_api_key_here":
            return "📰 **News Feature:** To enable real-time news, get a free API key from [NewsAPI.org](https://newsapi.org/) and install the newsapi-python package."

        # newsapi = NewsApiClient(api_key=news_api_key)  # Commented out for now

        # For now, return a sample news response
        return "📰 **Sample News Headlines (Demo):**\n\n1. **Technology Advances in AI** - New developments in artificial intelligence are shaping the future.\n\n2. **Global Climate Initiatives** - Countries worldwide are taking action on climate change.\n\n3. **Space Exploration Updates** - Mars missions continue to make progress.\n\n*Note: This is demo content. Get a NewsAPI key for real news.*"

    except Exception as e:
        return f"Error fetching news: {str(e)}"

def call_sarvam_api(user_message, api_key):
    """Send message to Sarvam AI API and get response"""
    try:
        url = "https://api.sarvam.ai/v1/chat/completions"

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        # Check if user is asking for news
        if any(keyword in user_message.lower() for keyword in ['news', 'headlines', 'latest news', 'current events']):
            news_info = get_news()
            user_message = f"{user_message}\n\nCurrent News Context:\n{news_info}"

        # Prepare messages for chat completion
        messages = [
            {"role": "system", "content": "You are a helpful AI assistant with access to real-time news information. When users ask about news, current events, or recent developments, provide informative responses based on the latest available information. Respond in a friendly and conversational manner."}
        ]

        # Add conversation history (last 3 messages for faster response)
        for msg in st.session_state.messages[-3:]:
            messages.append({"role": msg["role"], "content": msg["content"]})

        # Add current user message
        messages.append({"role": "user", "content": user_message})

        data = {
            "model": "sarvam-30b",  # Using the balanced model
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 500
        }

        response = requests.post(url, headers=headers, json=data, timeout=20)

        if response.status_code == 200:
            result = response.json()
            ai_response = result["choices"][0]["message"]["content"]
            return ai_response
        else:
            error_msg = f"API Error: {response.status_code} - {response.text}"
            st.error(error_msg)
            return None

    except requests.exceptions.Timeout:
        st.error("⏰ Request timed out. Please try again.")
        return None
    except requests.exceptions.ConnectionError:
        st.error("🌐 Network connection error. Check your internet connection.")
        return None
    except Exception as e:
        st.error(f"❌ Error calling Sarvam AI API: {str(e)}")
        return None

def add_message(role, content):
    """Add a message to the chat history"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    st.session_state.messages.append({
        "role": role,
        "content": content,
        "timestamp": timestamp
    })

def display_chat():
    """Display the chat messages in a nice format"""
    for message in st.session_state.messages:
        if message["role"] == "user":
            with st.chat_message("user"):
                st.write(f"**You** ({message['timestamp']}):")
                st.write(message["content"])
        else:
            with st.chat_message("assistant"):
                st.write(f"**Sarvam AI** ({message['timestamp']}):")
                st.write(message["content"])

def main():
    # Title and description
    st.title("🎤 Sarvam AI Speech-to-Speech Chatbot")
    st.markdown("---")

    # Initialize voice mode state
    if 'voice_active' not in st.session_state:
        st.session_state.voice_active = False
    
    # Voice Mode Controls
    c1, c2 = st.columns([1, 1])
    with c1:
        if st.button("🎙️ Start Voice Conversation", type="primary", use_container_width=True):
            st.session_state.voice_active = True
    
    with c2:
        if st.button("⏹️ Stop Voice Conversation", use_container_width=True):
            st.session_state.voice_active = False
    
    # Full Speech-to-Speech implementation
    if st.session_state.voice_active:
        st.success("🎙️ **Voice Mode Active!** Speak naturally. Say 'stop' or 'exit' to end.")
        
        # Complete Speech-to-Speech JavaScript
        voice_js = """
        <script>
        (function() {
            const API_KEY = "{{API_KEY}}";
            const API_URL = "https://api.sarvam.ai/v1/chat/completions";
            
            let recognition = null;
            let isListening = false;
            let isProcessing = false;
            let conversationHistory = [];
            
            // Initialize Speech Recognition
            function initRecognition() {
                const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
                if (!SR) {
                    alert("Speech recognition not supported in this browser");
                    return null;
                }
                
                const rec = new SR();
                rec.continuous = true;
                rec.interimResults = false;
                rec.lang = 'en-US';
                
                rec.onresult = function(event) {
                    let transcript = '';
                    for (let i = 0; i < event.results.length; i++) {
                        if (event.results[i].isFinal) {
                            transcript += event.results[i][0].transcript;
                        }
                    }
                    
                    if (transcript.trim()) {
                        console.log("User said:", transcript);
                        processMessage(transcript.trim());
                    }
                };
                
                rec.onerror = function(e) {
                    console.error("Speech error:", e.error);
                    if (isListening && !isProcessing) {
                        setTimeout(() => { try{rec.start();}catch(e){} }, 500);
                    }
                };
                
                rec.onend = function() {
                    if (isListening && !isProcessing) {
                        try { rec.start(); } catch(e) {}
                    }
                };
                
                return rec;
            }
            
            // Text-to-Speech
            function speak(text) {
                if (!text) return;
                window.speechSynthesis.cancel();
                
                const u = new SpeechSynthesisUtterance(text);
                u.rate = 1.0;
                u.pitch = 1.0;
                u.lang = 'en-US';
                
                const voices = window.speechSynthesis.getVoices();
                const prefs = ['Google US English', 'Microsoft Zira', 'Samantha', 'UK English'];
                for (let i = 0; i < voices.length; i++) {
                    for (let j = 0; j < prefs.length; j++) {
                        if (voices[i].name.includes(prefs[j])) {
                            u.voice = voices[i];
                            break;
                        }
                    }
                    if (u.voice) break;
                }
                
                u.onend = function() {
                    isProcessing = false;
                    if (isListening && recognition) {
                        try { recognition.start(); } catch(e) {}
                    }
                };
                
                u.onerror = function() {
                    isProcessing = false;
                    if (isListening && recognition) {
                        try { recognition.start(); } catch(e) {}
                    }
                };
                
                window.speechSynthesis.speak(u);
            }
            
            // Process message via API
            async function processMessage(text) {
                if (isProcessing) return;
                
                const lower = text.toLowerCase();
                if (lower.includes('stop') || lower.includes('exit') || lower.includes('quit') || lower.includes('goodbye')) {
                    speak("Goodbye! Ending the conversation.");
                    stopListening();
                    return;
                }
                
                isProcessing = true;
                
                try {
                    const messages = [
                        {role: "system", content: "You are a helpful, friendly AI assistant. Keep responses concise for voice conversation."}
                    ];
                    messages.push(...conversationHistory.slice(-6));
                    messages.push({role: "user", content: text});
                    conversationHistory.push({role: "user", content: text});
                    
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
                    
                    const data = await response.json();
                    const aiResponse = data.choices[0].message.content;
                    
                    conversationHistory.push({role: "assistant", content: aiResponse});
                    
                    // Update Streamlit chat
                    window.parent.postMessage({
                        type: 'stt_message',
                        user: text,
                        assistant: aiResponse
                    }, '*');
                    
                    speak(aiResponse);
                    
                } catch (error) {
                    console.error("Error:", error);
                    speak("Sorry, I encountered an error. Please try again.");
                    isProcessing = false;
                    if (isListening && recognition) {
                        try { recognition.start(); } catch(e) {}
                    }
                }
            }
            
            // Start listening
            function startListening() {
                if (!recognition) recognition = initRecognition();
                if (recognition && !isListening) {
                    isListening = true;
                    isProcessing = false;
                    conversationHistory = [];
                    try {
                        recognition.start();
                        window.parent.postMessage({type: 'stt_status', status: 'listening'}, '*');
                    } catch(e) { console.error(e); }
                }
            }
            
            // Stop listening
            function stopListening() {
                if (recognition && isListening) {
                    isListening = false;
                    isProcessing = true;
                    try { recognition.stop(); } catch(e) {}
                    window.parent.postMessage({type: 'stt_status', status: 'stopped'}, '*');
                }
            }
            
            // Handle messages from Streamlit
            window.addEventListener('message', function(event) {
                if (event.data.type === 'stt_start') startListening();
                else if (event.data.type === 'stt_stop') stopListening();
                else if (event.data.type === 'stt_speak') speak(event.data.text);
            });
            
            // Initialize voices
            if (window.speechSynthesis.getVoices().length === 0) {
                window.speechSynthesis.onvoiceschanged = function() {};
            }
            
            // Auto-start listening
            startListening();
            
            window.parent.postMessage({type: 'stt_ready', ready: true}, '*');
        })();
        </script>
        """
        
        # Replace API key
        voice_js = voice_js.replace("{{API_KEY}}", api_key)
        
        # Render the JavaScript
        import streamlit.components.v1 as components
        components.html(voice_js, height=0, width=0)
        
    # Sidebar info
    with st.sidebar:
        st.header("ℹ️ About This App")
        st.success("✅ API Key Loaded Successfully")
        
        st.markdown("---")
        st.markdown("### 📖 How to Use")
        st.markdown("""
        **Mode 1: Continuous Voice**
        - Toggle **Continuous Speech-to-Speech Mode** above
        - Speak naturally - the AI will respond
        - Say 'stop' or 'exit' to end
        
        **Mode 2: Single Message**
        - Click **Start Voice Chat** button
        - Speak your message
        - Wait for AI response
        - Repeat as needed
        
        **Or** use the text input to type messages
        """)

        if st.button("🗑️ Clear Chat History"):
            st.session_state.messages = []
            st.rerun()

        # News button
        if st.button("📰 Get Latest News"):
            with st.spinner("Fetching latest news..."):
                news_content = get_news()
                st.markdown(news_content)

        # Test TTS button
        if st.button("🔊 Test Audio"):
            speak_text_browser("Hello! This is a test of the text-to-speech system. If you can hear this, the audio is working correctly.")

    # Display chat history
    display_chat()

    # Voice chat button
    if st.button("🎤 Start Voice Chat", type="primary", use_container_width=True):
        # Step 1: Speech Recognition
        user_text = recognize_speech()

        if user_text:
            st.success(f"✅ Recognized: '{user_text}'")

            # Add user message to chat
            add_message("user", user_text)

            # Step 2: Send to Sarvam AI API
            with st.spinner("🤖 Getting AI response..."):
                ai_response = call_sarvam_api(user_text, api_key)

            if ai_response:
                # Add AI response to chat
                add_message("assistant", ai_response)

                # Step 3: Text-to-Speech using Browser API
                st.info("🔊 Playing AI response...")
                speak_text_browser(ai_response)

                # Rerun to update chat display
                st.rerun()
            else:
                st.error("Failed to get AI response. Please try again.")

    # Alternative text input for users who prefer typing
    st.markdown("---")
    st.subheader("💬 Or type your message:")

    text_input = st.chat_input("Type your message here...")

    if text_input:
        # Add user message to chat
        add_message("user", text_input)

        # Get AI response
        with st.spinner("🤖 Getting AI response..."):
            ai_response = call_sarvam_api(text_input, api_key)

        if ai_response:
            # Add AI response to chat
            add_message("assistant", ai_response)

            # Text-to-speech for text input too
            speak_text_browser(ai_response)

            # Rerun to update chat display
            st.rerun()
        else:
            st.error("Failed to get AI response. Please try again.")

    # Footer
    st.markdown("---")
    st.markdown("*Built with Streamlit, Sarvam AI, and speech recognition libraries*")

if __name__ == "__main__":
    main()