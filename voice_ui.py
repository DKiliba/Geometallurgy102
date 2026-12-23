"""
🎤 GeoMetrix Pro - Voice Assistant UI Components
Professional voice interface for Streamlit
"""

import streamlit as st
import time
from voice_assistant import get_assistant, check_dependencies, WHISPER_AVAILABLE, AUDIO_AVAILABLE


def render_voice_assistant_sidebar():
    """Render voice assistant controls in sidebar"""
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🎤 Voice Assistant")
    
    # Check dependencies
    all_ready, status, messages = check_dependencies()
    
    if not all_ready:
        with st.sidebar.expander("⚠️ Setup Required", expanded=True):
            st.warning("Install required packages:")
            for msg in messages:
                st.markdown(msg)
            st.code("""
# Install voice assistant packages:
pip install openai-whisper
pip install sounddevice soundfile
pip install pyttsx3
            """)
        return None
    
    # Voice assistant is ready
    assistant = get_assistant()
    
    # Load model if not loaded
    if assistant.model is None:
        with st.sidebar.expander("🔧 Voice Assistant Setup", expanded=True):
            st.info("Select Whisper model quality:")
            
            model_options = {
                "⚡ Tiny (Fastest)": "tiny",
                "🎯 Base (Recommended)": "base",
                "🎓 Small (Better accuracy)": "small",
                "🏆 Medium (Very accurate)": "medium",
                "👑 Large (Best quality)": "large"
            }
            
            selected_model = st.selectbox(
                "Model Quality",
                list(model_options.keys()),
                index=1,  # Default to Base
                help="Larger models are more accurate but slower"
            )
            
            if st.button("🚀 Activate Voice Assistant", type="primary"):
                model_size = model_options[selected_model]
                success, message = assistant.load_model(model_size)
                if success:
                    st.success(message)
                    st.balloons()
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error(message)
            
            return None
    
    # Voice assistant is loaded and ready
    st.sidebar.success("✅ Voice Assistant Active")
    
    # Voice controls - Direct speaking is primary
    with st.sidebar.expander("🎤 Speak Directly", expanded=True):
        st.markdown("**🗣️ Interactive Voice Mode**")
        st.caption("Speak your command and I'll respond with audio + action")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            duration = st.slider(
                "⏱️ Listen Duration",
                min_value=5,
                max_value=30,
                value=15,
                step=5,
                help="How long to listen for your command"
            )
        
        with col2:
            language = st.selectbox(
                "🌍 Lang",
                ["Auto", "EN", "ES", "FR", "PT"],
                help="Voice language (can mix!)"
            )
        
        # Map language selection to Whisper codes
        lang_map = {
            "Auto": None,
            "EN": "en",
            "ES": "es",
            "FR": "fr",
            "PT": "pt"
        }
        lang_code = lang_map.get(language, None)
        
        # Audio response toggle
        speak_results = st.checkbox(
            "🔊 Speak Results",
            value=True,
            help="Assistant speaks results back to you"
        )
        
        # Main voice button - prominently displayed
        if st.button("🎤 SPEAK COMMAND", type="primary", use_container_width=True, key="main_voice_btn"):
            handle_voice_command(assistant, duration, lang_code, speak_results)
    
    # Voice history
    if 'voice_history' in st.session_state and st.session_state.voice_history:
        with st.sidebar.expander("📜 Voice History", expanded=False):
            for i, entry in enumerate(reversed(st.session_state.voice_history[-5:])):
                st.markdown(f"**{i+1}.** {entry['text']}")
                if entry.get('intent'):
                    st.caption(f"✅ {entry['intent']}")
                st.markdown("---")
    
    # Quick voice tips
    with st.sidebar.expander("💡 Voice Commands", expanded=False):
        st.markdown("""
        **🗣️ Just speak naturally - I understand!**
        
        📊 **Visualizations:**
        - "Show histogram"
        - "Create scatter plot"
        - "Display correlation heatmap"
        - "Box plot please"
        
        🔬 **Analysis:**
        - "Run regression"
        - "Perform t-test"
        - "Show CUSUM analysis"
        - "Calculate correlation"
        
        📈 **Data Operations:**
        - "Describe the data"
        - "Summary statistics"
        - "Show data distribution"
        
        🎯 **Interactive:**
        - I speak back to confirm
        - I explain what I'm doing
        - I tell you when it's ready
        
        🌍 **Multi-language:**
        - Mix languages freely!
        - "Show me un histogramme"
        - "Crear scatter plot"
        - Technical terms understood
        """)
    
    return assistant


def handle_voice_command(assistant, duration, language, speak_results=True):
    """Handle voice command recording and processing with audio responses"""
    # Initialize voice history
    if 'voice_history' not in st.session_state:
        st.session_state.voice_history = []
    
    try:
        # Record audio
        with st.spinner(f"🎤 Listening for {duration} seconds... Speak now!"):
            audio_data, error = assistant.record_audio(duration=duration)
        
        if error:
            st.sidebar.error(error)
            if speak_results:
                assistant.speak("Recording failed. Please check your microphone.")
            return
        
        if audio_data is None:
            st.sidebar.error("No audio recorded")
            if speak_results:
                assistant.speak("No audio detected. Please try again.")
            return
        
        # Transcribe
        text, detected_lang = assistant.transcribe_audio(
            audio_data=audio_data,
            language=language
        )
        
        if text is None:
            st.sidebar.error(f"Transcription failed: {detected_lang}")
            if speak_results:
                assistant.speak("I couldn't understand that. Please try speaking more clearly.")
            return
        
        # Display transcription
        st.sidebar.success(f"🎤 **You said:** {text}")
        if detected_lang and detected_lang != 'unknown':
            st.sidebar.caption(f"🌍 Detected: {detected_lang.upper()}")
        
        # Speak confirmation
        if speak_results:
            assistant.speak(f"I heard: {text}. Processing your request.")
        
        # Get current context
        context = get_current_context()
        
        # Understand command
        command = assistant.understand_command(text, context)
        
        # Store in history
        st.session_state.voice_history.append({
            'text': text,
            'intent': command['intent'],
            'timestamp': time.time()
        })
        
        # Execute command
        success, message, action = assistant.execute_command(command, 
                                                            context.get('df'))
        
        if success:
            st.sidebar.success(message)
            
            # Speak success response
            if speak_results:
                action_name = action.get('action', 'Analysis') if action else 'Command'
                assistant.speak(f"Executing {action_name}. Please check your screen for results.")
            
            # Store action in session state for main app to execute
            if action:
                st.session_state.voice_action = action
                st.session_state.voice_command_text = text
                st.session_state.speak_results = speak_results
                st.rerun()
        else:
            st.sidebar.warning(message)
            st.sidebar.info("💡 Try being more specific, like: 'Create a histogram of column name'")
            
            # Speak failure guidance
            if speak_results:
                assistant.speak("I'm not sure what you want me to do. Try saying: Show me a histogram, or Run regression analysis.")
    
    except Exception as e:
        error_msg = f"❌ Error: {str(e)}"
        st.sidebar.error(error_msg)
        if speak_results:
            assistant.speak("An error occurred. Please check the error message and try again.")


def handle_audio_file(assistant, audio_file, language):
    """Handle uploaded audio file transcription"""
    if 'voice_history' not in st.session_state:
        st.session_state.voice_history = []
    
    try:
        # Save uploaded file temporarily
        import tempfile
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp_file:
            tmp_file.write(audio_file.read())
            tmp_path = tmp_file.name
        
        # Transcribe
        text, detected_lang = assistant.transcribe_audio(
            audio_file=tmp_path,
            language=language
        )
        
        # Clean up
        import os
        os.unlink(tmp_path)
        
        if text is None:
            st.sidebar.error(f"Transcription failed: {detected_lang}")
            return
        
        # Display transcription
        st.sidebar.success(f"🎧 **Transcribed:** {text}")
        if detected_lang:
            st.sidebar.caption(f"🌍 Language: {detected_lang.upper()}")
        
        # Get context and process command
        context = get_current_context()
        command = assistant.understand_command(text, context)
        
        # Store in history
        st.session_state.voice_history.append({
            'text': text,
            'intent': command['intent'],
            'timestamp': time.time()
        })
        
        # Execute
        success, message, action = assistant.execute_command(command, context.get('df'))
        
        if success:
            st.sidebar.success(message)
            if action:
                st.session_state.voice_action = action
                st.session_state.voice_command_text = text
                st.rerun()
        else:
            st.sidebar.warning(message)
    
    except Exception as e:
        st.sidebar.error(f"❌ Error: {str(e)}")


def get_current_context():
    """Get current app context for voice assistant"""
    context = {
        'df': None,
        'columns': [],
        'numeric_columns': [],
        'categorical_columns': []
    }
    
    # Get current dataframe if available
    if 'processed_df' in st.session_state and st.session_state.processed_df is not None:
        df = st.session_state.processed_df
        context['df'] = df
        context['columns'] = df.columns.tolist()
        
        import numpy as np
        context['numeric_columns'] = df.select_dtypes(include=np.number).columns.tolist()
        context['categorical_columns'] = df.select_dtypes(exclude=np.number).columns.tolist()
    
    return context


def process_voice_action():
    """Process pending voice action in main app"""
    if 'voice_action' not in st.session_state:
        return None
    
    action = st.session_state.voice_action
    command_text = st.session_state.get('voice_command_text', '')
    
    # Clear the action
    del st.session_state.voice_action
    if 'voice_command_text' in st.session_state:
        del st.session_state.voice_command_text
    
    # Show confirmation banner
    st.success(f"🎤 Voice Command: \"{command_text}\"")
    
    return action


def render_voice_insights(analysis_type, results):
    """Render intelligent voice insights for analysis results with automatic speech"""
    assistant = get_assistant()
    
    if assistant and assistant.model:
        insight = assistant.generate_insight(analysis_type, results)
        
        if insight:
            st.info(f"🧠 **AI Insight:** {insight}")
            
            # Auto-speak if voice command triggered this
            speak_results = st.session_state.get('speak_results', False)
            
            if speak_results and insight:
                with st.spinner("🔊 Speaking results..."):
                    try:
                        assistant.speak(insight)
                    except:
                        pass  # Fail silently if TTS not available
            
            # Manual speak button
            col1, col2 = st.columns([3, 1])
            with col2:
                if st.button("🔊 Replay", key=f"speak_{analysis_type}_{time.time()}", help="Hear this explanation again"):
                    with st.spinner("🔊 Speaking..."):
                        success = assistant.speak(insight)
                        if not success:
                            st.warning("⚠️ Text-to-speech not available")

