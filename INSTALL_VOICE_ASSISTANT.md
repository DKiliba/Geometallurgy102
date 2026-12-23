# 🎤 AI Voice Assistant Installation Guide
## DANALYTICA - Professional Multilingual Voice Control

This guide will help you set up the **OpenAI Whisper-powered voice assistant** that enables:
- 🎧 **Voice commands** for analytics
- 🌍 **Multi-language support** (mix languages freely)
- 🧠 **Technical term recognition** (metallurgical terminology)
- 🔊 **Voice responses** and explanations
- 📊 **Intelligent result interpretation**

---

## 📦 STEP 1: Install Required Packages

### Option A: Automatic Installation (Recommended)

#### **Windows:**
```powershell
# Run this in PowerShell as Administrator
pip install -r requirements_voice.txt
```

#### **Linux/Mac:**
```bash
pip3 install -r requirements_voice.txt
```

### Option B: Manual Installation

```bash
# Core voice recognition
pip install openai-whisper
pip install sounddevice soundfile
pip install torch

# Text-to-speech (optional)
pip install pyttsx3

# Enhanced features (optional)
pip install openai librosa
```

---

## 🖥️ STEP 2: System Dependencies

### **Windows:**
✅ No additional steps needed! All dependencies work out of the box.

### **Linux (Ubuntu/Debian):**
```bash
# Install audio libraries
sudo apt-get update
sudo apt-get install -y portaudio19-dev python3-pyaudio ffmpeg

# Then install Python packages
pip3 install -r requirements_voice.txt
```

### **macOS:**
```bash
# Install audio libraries with Homebrew
brew install portaudio ffmpeg

# Then install Python packages
pip3 install -r requirements_voice.txt
```

---

## 🚀 STEP 3: Launch with Voice Assistant

### Start the Enhanced Streamlit Tool:

```bash
# Windows
python -m streamlit run Geometallurgy101_enhanced.py --server.port 8502

# Linux/Mac
python3 -m streamlit run Geometallurgy101_enhanced.py --server.port 8502
```

### First-Time Setup:

1. **Open the Streamlit app** in your browser
2. **Look at the sidebar** - you'll see "🎤 Voice Assistant"
3. **Choose Whisper model quality:**
   - ⚡ **Tiny**: Fastest (60MB, good for testing)
   - 🎯 **Base**: Recommended (140MB, balanced)
   - 🎓 **Small**: Better accuracy (460MB)
   - 🏆 **Medium**: Very accurate (1.5GB)
   - 👑 **Large**: Best quality (2.9GB, professional use)

4. **Click "🚀 Activate Voice Assistant"**
   - First activation downloads the model (one time only)
   - Models are cached for future use
   - Progress bar shows download status

5. **Grant microphone permission** when browser asks

---

## 🎤 STEP 4: Using Voice Commands

### **Basic Usage:**

1. **Click the "🎤 SPEAK COMMAND" button**
2. **Speak your command** within the time limit (default: 5 seconds)
3. **Wait for transcription** (shows what you said)
4. **App executes your command** automatically

### **Example Voice Commands:**

#### 📊 **Visualizations:**
- *"Show me a histogram of Ball Mill power"*
- *"Create a scatter plot for Recirculating load versus Fine Rocks"*
- *"Display correlation heatmap"*
- *"Generate box plot for Cyclone feed density"*

#### 🔬 **Statistical Analysis:**
- *"Run OLS regression with Milled tons as dependent variable"*
- *"Perform t-test on Fine Rocks"*
- *"Show CUSUM analysis for Ball Mill power"*
- *"Calculate correlation between variables"*

#### 📈 **Results Interpretation:**
- *"Describe the regression results"*
- *"What does the R-squared value mean?"*
- *"Explain the p-values"*
- *"Summarize the analysis"*

#### 🌍 **Multi-Language (Example: English + Portuguese):**
- *"Mostre-me um histogram of Ball Mill power"*
- *"Create scatter plot para Recirculating load"*
- *"Faça regression analysis with these variables"*

---

## ⚙️ STEP 5: Configuration Options

### **Adjust Listening Duration:**
- In sidebar: "⏱️ Listen (seconds)"
- Range: 2-15 seconds
- Longer duration = more time to speak complex commands

### **Select Language:**
- **Auto-detect** (default): Works with any language
- **Specific language**: Force recognition in one language
- **Multi-language**: Mix languages freely (auto-detect handles this)

### **Upload Audio Files:**
- Instead of live recording, upload `.wav`, `.mp3`, `.m4a`, or `.ogg` files
- Perfect for pre-recorded commands or testing

---

## 🔊 STEP 6: Voice Responses (Optional)

### **Enable Text-to-Speech:**

If you installed `pyttsx3`, the app can speak back to you!

**Usage:**
1. After running an analysis, look for "🔊 Hear Explanation" button
2. Click it to hear the AI explain the results
3. Adjust volume and speed in your system settings

**Note:** TTS works offline and doesn't require internet.

---

## 🧠 STEP 7: Advanced Features

### **OpenAI API Integration (Optional):**

For **enhanced natural language understanding**, add OpenAI API:

1. **Get API key:**
   - Go to https://platform.openai.com/api-keys
   - Create new key

2. **Set environment variable:**

**Windows:**
```powershell
$env:OPENAI_API_KEY="your-api-key-here"
```

**Linux/Mac:**
```bash
export OPENAI_API_KEY="your-api-key-here"
```

3. **Benefits:**
   - Better command understanding
   - More natural conversations
   - Context-aware responses
   - Technical term explanations

---

## 🔧 TROUBLESHOOTING

### ❌ **"Whisper not installed"**
```bash
pip install openai-whisper
# If torch error, also install:
pip install torch torchvision torchaudio
```

### ❌ **"Audio recording not available"**
```bash
pip install sounddevice soundfile
```

**Windows:** May need to update Visual C++ Redistributable:
https://aka.ms/vs/17/release/vc_redist.x64.exe

### ❌ **"No audio input detected"**
- Check microphone permissions in browser
- Check system microphone settings
- Try different browser (Chrome recommended)
- Test microphone in system settings

### ❌ **"Model loading failed"**
- Check internet connection (first download only)
- Ensure enough disk space (up to 3GB for large model)
- Try smaller model (Tiny or Base)

### ❌ **"Transcription is inaccurate"**
- Use larger model (Medium or Large)
- Speak more clearly and slowly
- Reduce background noise
- Increase listening duration

### ❌ **"Commands not understood"**
- Be more specific: *"Create histogram of Ball Mill power"*
- Mention exact column names from your data
- Try simpler commands first
- Check that data is loaded in the app

---

## 📊 MODEL COMPARISON

| Model | Size | Speed | Accuracy | Use Case |
|-------|------|-------|----------|----------|
| **Tiny** | 60MB | ⚡⚡⚡⚡⚡ | ⭐⭐⭐ | Quick testing |
| **Base** | 140MB | ⚡⚡⚡⚡ | ⭐⭐⭐⭐ | **Recommended** |
| **Small** | 460MB | ⚡⚡⚡ | ⭐⭐⭐⭐ | Better accuracy |
| **Medium** | 1.5GB | ⚡⚡ | ⭐⭐⭐⭐⭐ | Professional |
| **Large** | 2.9GB | ⚡ | ⭐⭐⭐⭐⭐ | Maximum accuracy |

**Recommendation:** Start with **Base**, upgrade to **Medium** if needed.

---

## 🌍 SUPPORTED LANGUAGES

Whisper supports **99+ languages**, including:

### **Common Languages:**
- 🇬🇧 English
- 🇪🇸 Spanish (Español)
- 🇫🇷 French (Français)
- 🇵🇹 Portuguese (Português)
- 🇩🇪 German (Deutsch)
- 🇮🇹 Italian (Italiano)
- 🇷🇺 Russian (Русский)
- 🇨🇳 Chinese (中文)
- 🇯🇵 Japanese (日本語)
- 🇰🇷 Korean (한국어)

### **African Languages:**
- 🇿🇦 Afrikaans
- 🇿🇦 Zulu
- 🇿🇦 Xhosa
- 🌍 Swahili
- 🌍 Yoruba
- 🌍 Igbo

**Plus many more!** Auto-detect works with mixed languages.

---

## 🎯 PERFORMANCE TIPS

### **For Best Voice Recognition:**
1. ✅ Use a **good quality microphone**
2. ✅ **Speak clearly** at normal pace
3. ✅ **Reduce background noise**
4. ✅ **Mention exact column names** from your dataset
5. ✅ Use **Base or better model** for technical terms

### **For Faster Performance:**
1. ⚡ Use **smaller model** (Tiny or Base)
2. ⚡ Keep listening duration **5 seconds or less**
3. ⚡ **Cache** model on first load (automatic)
4. ⚡ Use **GPU if available** (automatic detection)

---

## 🚀 PRODUCTION DEPLOYMENT

### **Server Deployment:**

When deploying to production server (46.101.81.65):

1. **Install system dependencies:**
```bash
ssh root@46.101.81.65
apt-get install -y portaudio19-dev ffmpeg
```

2. **Install Python packages:**
```bash
cd /var/www/geometrixpro
pip3 install -r requirements_voice.txt
```

3. **Restart Streamlit service:**
```bash
systemctl restart geometrixpro-enhanced
```

4. **Test voice assistant:**
   - Go to https://enhanced.localhost
   - Activate voice assistant in sidebar
   - Test with a simple command

---

## 📞 SUPPORT

### **Having Issues?**

1. **Check this guide** - most issues covered above
2. **Review error messages** - they usually indicate the problem
3. **Test incrementally:**
   - First, test if Whisper loads
   - Then, test microphone recording
   - Then, test transcription
   - Finally, test command execution

### **Still Stuck?**

Contact: **admin@localhost**  
Phone: **+27731464259**

Include in your message:
- Operating system (Windows/Linux/Mac)
- Python version (`python --version`)
- Error message (full text)
- What you were trying to do

---

## ✅ QUICK START CHECKLIST

- [ ] Installed `requirements_voice.txt`
- [ ] Installed system audio dependencies (Linux/Mac only)
- [ ] Launched Streamlit app
- [ ] Activated voice assistant in sidebar
- [ ] Downloaded Whisper model (first time)
- [ ] Granted microphone permissions
- [ ] Tested first voice command
- [ ] Confirmed transcription works
- [ ] Tried different command types

---

## 🎉 YOU'RE READY!

Your DANALYTICA now has **professional AI voice control**!

**Start with these commands:**
- *"Show me a histogram"*
- *"Create a scatter plot"*
- *"Run correlation analysis"*

The voice assistant will guide you from there. Enjoy the future of analytics! 🚀🎤

