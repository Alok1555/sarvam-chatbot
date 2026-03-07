# Sarvam AI Speech-to-Speech Chatbot

A complete web application that converts your speech to text, sends it to Sarvam AI for processing, and converts the AI response back to speech. Built with Python and Streamlit.

## Features

- 🎤 **Speech-to-Text**: Convert your voice input to text using Google Speech Recognition
- 🤖 **AI Chat**: Powered by Sarvam AI's advanced language models
- 🔊 **Text-to-Speech**: Automatic voice output using pyttsx3
- 💬 **Chat Interface**: Clean web UI with conversation history
- 🔒 **Secure API Key**: Safe API key management
- 📱 **Responsive**: Works on desktop and mobile browsers

## Project Structure

```
Sarvam-Chatbot/
├── app.py              # Main Streamlit application
├── requirements.txt    # Python dependencies
└── README.md          # This file
```

## Prerequisites

- Python 3.8 or higher
- Microphone access (for speech input)
- Speakers/headphones (for audio output)
- Internet connection (for API calls)

## Installation

### Step 1: Clone or Download the Project

Download all files to a folder on your computer.

### Step 2: Install Python Dependencies

Open a terminal/command prompt and navigate to the project folder:

```bash
cd path/to/Sarvam-Chatbot
```

Install the required packages:

```bash
pip install -r requirements.txt
```

### Step 3: Install PyAudio (Windows-specific)

PyAudio installation can be tricky on Windows. If the above command fails for PyAudio, try:

**Option A: Using pipwin (recommended)**
```bash
pip install pipwin
pipwin install pyaudio
```

**Option B: Download wheel file**
1. Go to https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
2. Download the appropriate wheel file for your Python version
3. Install with: `pip install path/to/downloaded/file.whl`

**Option C: Using conda**
```bash
conda install pyaudio
```

### Step 4: Get Sarvam AI API Key

1. Visit [Sarvam AI Dashboard](https://dashboard.sarvam.ai/)
2. Sign up for an account
3. Create a new API key
4. Copy the API key (it should start with `sk_`)

## Running the Application

### Start the App

In the terminal, run:

```bash
streamlit run app.py
```

This will open your default web browser with the application.

### Using the App

1. **Enter API Key**: In the sidebar, paste your Sarvam AI API key
2. **Start Voice Chat**: Click the "🎤 Start Voice Chat" button
3. **Speak**: Speak clearly into your microphone when prompted
4. **Wait**: The app will process your speech and get AI response
5. **Listen**: The AI response will be played automatically
6. **Continue**: Click the button again for another conversation

### Alternative Text Input

If you prefer typing instead of speaking:
- Use the text input field at the bottom
- Type your message and press Enter
- The AI response will still be spoken aloud

## Troubleshooting

### Microphone Issues

**Problem**: "No speech detected" or microphone not working
**Solutions**:
- Check microphone permissions in your browser
- Ensure your microphone is not muted
- Try refreshing the page
- Test microphone in other applications

### API Key Issues

**Problem**: "Invalid API key" or authentication errors
**Solutions**:
- Double-check your API key (should start with `sk_`)
- Ensure you copied the entire key
- Check your Sarvam AI account has credits
- Verify the key hasn't expired

### PyAudio Installation Issues

**Problem**: PyAudio installation fails
**Solutions**:
- Try the alternative installation methods above
- Install Microsoft Visual C++ Build Tools if on Windows
- Use a virtual environment: `python -m venv venv` then `venv\Scripts\activate`

### Network Issues

**Problem**: "Network connection error"
**Solutions**:
- Check your internet connection
- Try again later (API might be temporarily down)
- Check Sarvam AI status page

### Audio Output Issues

**Problem**: No sound from text-to-speech
**Solutions**:
- Check your speakers/headphones are working
- Adjust system volume
- Try restarting the application

## Code Explanation

### Main Components

1. **Speech Recognition**: Uses `speech_recognition` library with Google Speech API
2. **AI API Integration**: Makes HTTP requests to Sarvam AI's chat completion endpoint
3. **Text-to-Speech**: Uses `pyttsx3` for offline speech synthesis
4. **Chat Interface**: Streamlit's chat components for conversation display
5. **Session Management**: Maintains chat history using Streamlit's session state

### Key Functions

- `recognize_speech()`: Captures and processes voice input
- `call_sarvam_api()`: Sends text to AI and gets response
- `speak_text()`: Converts AI response to speech
- `display_chat()`: Shows conversation history
- `add_message()`: Manages chat history

## Security Notes

- Never share your API key publicly
- Don't commit API keys to version control
- The app stores the API key in session state only (not permanently)
- Clear chat history removes all conversation data

## API Usage Limits

- Check Sarvam AI's pricing and rate limits
- Monitor your API usage in the dashboard
- The app includes basic error handling for API issues

## Support

If you encounter issues:
1. Check the troubleshooting section above
2. Ensure all dependencies are installed correctly
3. Verify your API key is valid
4. Try running in a different browser

## License

This project is for educational purposes. Please comply with Sarvam AI's terms of service.