"""
🎤 GeoMetrix Pro - AI Voice Assistant
Professional multilingual voice interface with OpenAI Whisper
Supports technical terms, mixed languages, and intelligent analytics
"""

import streamlit as st
import numpy as np
import pandas as pd
import io
import tempfile
import os
from pathlib import Path

# Voice processing
try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False

try:
    import sounddevice as sd
    import soundfile as sf
    AUDIO_AVAILABLE = True
except ImportError:
    AUDIO_AVAILABLE = False

# Text-to-speech
try:
    import pyttsx3
    TTS_AVAILABLE = True
except ImportError:
    TTS_AVAILABLE = False

# AI for natural language understanding
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


class VoiceAssistant:
    """Professional AI Voice Assistant for GeoMetrix Pro"""
    
    def __init__(self):
        """Initialize voice assistant with Whisper model"""
        self.model = None
        self.is_listening = False
        self.last_command = None
        self.conversation_history = []
        
        # Initialize TTS engine
        if TTS_AVAILABLE:
            try:
                self.tts_engine = pyttsx3.init()
                self.tts_engine.setProperty('rate', 150)  # Speed
                self.tts_engine.setProperty('volume', 0.9)  # Volume
            except:
                self.tts_engine = None
        else:
            self.tts_engine = None
    
    def load_model(self, model_size="base"):
        """
        Load Whisper model
        Sizes: tiny, base, small, medium, large
        - tiny: Fastest, less accurate
        - base: Good balance (recommended)
        - small: Better accuracy
        - medium: Very accurate
        - large: Best accuracy but slower
        """
        if not WHISPER_AVAILABLE:
            return False, "Whisper not installed. Run: pip install openai-whisper"
        
        try:
            if 'whisper_model' not in st.session_state:
                with st.spinner(f"🔄 Loading Whisper {model_size} model (first time only)..."):
                    # Fix for Windows OneDrive paths - set cache to local temp
                    import os
                    if os.name == 'nt':  # Windows
                        # Set cache to a safe location without OneDrive
                        cache_dir = os.path.join(os.environ.get('LOCALAPPDATA', 'C:/temp'), 'whisper')
                        os.makedirs(cache_dir, exist_ok=True)
                        os.environ['WHISPER_CACHE'] = cache_dir
                    
                    st.session_state.whisper_model = whisper.load_model(
                        model_size,
                        download_root=os.environ.get('WHISPER_CACHE', None)
                    )
            self.model = st.session_state.whisper_model
            return True, f"✅ Whisper {model_size} model loaded"
        except Exception as e:
            error_msg = str(e)
            suggestions = []
            
            # Provide specific help based on error
            if "Invalid argument" in error_msg or "Errno 22" in error_msg:
                suggestions.append("💡 Windows path issue detected. Try:")
                suggestions.append("   1. Install PyTorch: pip install torch")
                suggestions.append("   2. Move project outside OneDrive")
                suggestions.append("   3. Use Tiny model instead")
            elif "torch" in error_msg.lower():
                suggestions.append("💡 Install PyTorch: pip install torch torchvision torchaudio")
            elif "ffmpeg" in error_msg.lower():
                suggestions.append("💡 Install ffmpeg: https://ffmpeg.org/download.html")
            
            full_msg = f"❌ Failed to load Whisper: {error_msg}"
            if suggestions:
                full_msg += "\n\n" + "\n".join(suggestions)
            
            return False, full_msg
    
    def record_audio(self, duration=5, sample_rate=16000):
        """Record audio from microphone"""
        if not AUDIO_AVAILABLE:
            return None, "Audio recording not available. Install: pip install sounddevice soundfile"
        
        try:
            # Record audio (info message handled by caller)
            audio_data = sd.rec(
                int(duration * sample_rate),
                samplerate=sample_rate,
                channels=1,
                dtype='float32'
            )
            sd.wait()  # Wait until recording is finished
            
            return audio_data, None
        except Exception as e:
            return None, f"Recording error: {str(e)}"
    
    def transcribe_audio(self, audio_data=None, audio_file=None, language=None):
        """
        Transcribe audio to text using Whisper
        Supports multiple languages and can auto-detect
        """
        if self.model is None:
            return None, "Model not loaded"
        
        audio_path = None
        try:
            # Save audio to temporary file if needed
            if audio_data is not None:
                # Create temp directory if it doesn't exist
                temp_dir = tempfile.gettempdir()
                os.makedirs(temp_dir, exist_ok=True)
                
                # Create a unique temp file with explicit path
                timestamp = int(pd.Timestamp.now().timestamp() * 1000)
                audio_path = os.path.join(temp_dir, f"whisper_audio_{timestamp}.wav")
                
                # Write audio data
                sf.write(audio_path, audio_data, 16000)
                
                # Verify file was created
                if not os.path.exists(audio_path):
                    return None, f"Failed to create audio file at {audio_path}"
                    
            elif audio_file is not None:
                audio_path = audio_file
            else:
                return None, "No audio provided"
            
            # Transcribe with Whisper
            with st.spinner("🧠 Transcribing (supports multilingual + technical terms)..."):
                result = self.model.transcribe(
                    audio_path,
                    language=language,  # None = auto-detect
                    task="transcribe",
                    fp16=False
                )
            
            text = result['text'].strip()
            detected_language = result.get('language', 'unknown')
            
            return text, detected_language
        
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            return None, f"Transcription error: {str(e)}\nDetails: {error_details}"
        
        finally:
            # Clean up temp file
            if audio_data is not None and audio_path and os.path.exists(audio_path):
                try:
                    os.unlink(audio_path)
                except:
                    pass  # Ignore cleanup errors
    
    def understand_command(self, text, context=None):
        """
        Use AI to understand natural language commands
        Converts speech to analytics actions
        """
        # Define command patterns
        commands = {
            # Visualization commands
            'histogram': ['histogram', 'distribution', 'frequency', 'dist'],
            'scatter': ['scatter', 'plot', 'relationship', 'correlation plot'],
            'boxplot': ['box plot', 'boxplot', 'outliers', 'quartiles'],
            'line': ['line chart', 'line graph', 'trend', 'time series'],
            'heatmap': ['heatmap', 'correlation matrix', 'heat map'],
            'bar': ['bar chart', 'bar graph', 'comparison'],
            
            # Statistical commands
            'regression': ['regression', 'ols', 'linear model', 'predict'],
            'correlation': ['correlation', 'correlate', 'relationship'],
            'ttest': ['t-test', 't test', 'compare means', 'ttest'],
            'anova': ['anova', 'analysis of variance', 'multiple groups'],
            'cusum': ['cusum', 'process control', 'control chart'],
            
            # Data operations
            'describe': ['describe', 'summary', 'statistics', 'summarize'],
            'filter': ['filter', 'subset', 'select where'],
            'clean': ['clean', 'remove nulls', 'missing values'],
            
            # Navigation
            'dashboard': ['dashboard', 'home', 'main page'],
            'visualize': ['visualize', 'visualization', 'charts'],
            'analyze': ['analyze', 'analysis', 'statistical'],
        }
        
        # Extract intent
        text_lower = text.lower()
        intent = 'unknown'
        confidence = 0.0
        
        for cmd_type, keywords in commands.items():
            for keyword in keywords:
                if keyword in text_lower:
                    intent = cmd_type
                    confidence = 1.0
                    break
            if intent != 'unknown':
                break
        
        # Extract parameters (column names, etc.)
        parameters = self._extract_parameters(text, context)
        
        return {
            'intent': intent,
            'confidence': confidence,
            'text': text,
            'parameters': parameters,
            'raw_text': text
        }
    
    def _extract_parameters(self, text, context):
        """Extract parameters like column names from command"""
        params = {
            'columns': [],
            'method': None,
            'value': None
        }
        
        if context and 'columns' in context:
            # Check if any column names are mentioned
            for col in context['columns']:
                if col.lower() in text.lower():
                    params['columns'].append(col)
        
        return params
    
    def execute_command(self, command_dict, df=None):
        """
        Execute the understood command
        Returns: (success, result_message, action_taken)
        """
        intent = command_dict['intent']
        params = command_dict['parameters']
        text = command_dict['text']
        
        if intent == 'unknown':
            return False, f"I heard: '{text}' but I'm not sure what analysis you want. Try: 'Show me a histogram' or 'Run correlation analysis'", None
        
        # Map intent to action
        action_map = {
            'histogram': ('chart', 'Histogram'),
            'scatter': ('chart', 'Scatter'),
            'boxplot': ('chart', 'Box'),
            'line': ('chart', 'Line'),
            'heatmap': ('chart', 'Heatmap'),
            'bar': ('chart', 'Bar'),
            'regression': ('analysis', 'OLS Regression'),
            'correlation': ('analysis', 'Correlation'),
            'ttest': ('analysis', 'T-Test'),
            'anova': ('analysis', 'ANOVA'),
            'cusum': ('analysis', 'CUSUM'),
            'describe': ('data', 'Describe'),
        }
        
        if intent in action_map:
            action_type, action_name = action_map[intent]
            return True, f"✅ Executing: {action_name}", {
                'type': action_type,
                'action': action_name,
                'params': params
            }
        
        return False, "Command recognized but not yet implemented", None
    
    def speak(self, text):
        """Convert text to speech with improved reliability"""
        if not self.tts_engine:
            return False
        
        try:
            # Clean text for speech (remove markdown, emojis)
            clean_text = text.replace('**', '').replace('*', '')
            clean_text = ''.join(char for char in clean_text if ord(char) < 128 or char.isspace())
            
            # Speak in a thread-safe way
            self.tts_engine.say(clean_text)
            self.tts_engine.runAndWait()
            return True
        except Exception as e:
            # Try to recover TTS engine
            try:
                if TTS_AVAILABLE:
                    self.tts_engine = pyttsx3.init()
                    self.tts_engine.setProperty('rate', 150)
                    self.tts_engine.setProperty('volume', 0.9)
                    self.tts_engine.say(clean_text)
                    self.tts_engine.runAndWait()
                    return True
            except:
                pass
            return False
    
    def generate_insight(self, analysis_type, results):
        """
        Generate intelligent insights from analysis results
        Can explain technical terms and values
        """
        insights = []
        
        if analysis_type == 'regression':
            r2 = results.get('r2', 0)
            if r2 > 0.9:
                insights.append(f"Excellent model fit with R-squared of {r2:.4f}. The model explains {r2*100:.1f}% of variance.")
            elif r2 > 0.7:
                insights.append(f"Good model fit with R-squared of {r2:.4f}.")
            else:
                insights.append(f"Moderate model fit with R-squared of {r2:.4f}. Consider adding more predictors.")
        
        elif analysis_type == 'correlation':
            corr = results.get('correlation', 0)
            if abs(corr) > 0.8:
                insights.append(f"Strong {'positive' if corr > 0 else 'negative'} correlation of {corr:.4f}")
            elif abs(corr) > 0.5:
                insights.append(f"Moderate correlation of {corr:.4f}")
            else:
                insights.append(f"Weak correlation of {corr:.4f}")
        
        elif analysis_type == 'ttest':
            pval = results.get('p_value', 1.0)
            if pval < 0.001:
                insights.append(f"Highly significant difference detected (p = {pval:.4f})")
            elif pval < 0.05:
                insights.append(f"Significant difference detected (p = {pval:.4f})")
            else:
                insights.append(f"No significant difference found (p = {pval:.4f})")
        
        return " ".join(insights) if insights else "Analysis completed."


def check_dependencies():
    """Check if all voice assistant dependencies are installed"""
    status = {
        'whisper': WHISPER_AVAILABLE,
        'audio': AUDIO_AVAILABLE,
        'tts': TTS_AVAILABLE,
        'openai': OPENAI_AVAILABLE
    }
    
    messages = []
    
    if not WHISPER_AVAILABLE:
        messages.append("❌ OpenAI Whisper: `pip install openai-whisper`")
    else:
        messages.append("✅ OpenAI Whisper: Installed")
    
    if not AUDIO_AVAILABLE:
        messages.append("❌ Audio Recording: `pip install sounddevice soundfile`")
    else:
        messages.append("✅ Audio Recording: Installed")
    
    if not TTS_AVAILABLE:
        messages.append("⚠️ Text-to-Speech (Optional): `pip install pyttsx3`")
    else:
        messages.append("✅ Text-to-Speech: Installed")
    
    if not OPENAI_AVAILABLE:
        messages.append("⚠️ OpenAI API (Optional): `pip install openai`")
    else:
        messages.append("✅ OpenAI API: Installed")
    
    all_required = WHISPER_AVAILABLE and AUDIO_AVAILABLE
    
    return all_required, status, messages


# Global assistant instance
_assistant = None

def get_assistant():
    """Get or create voice assistant instance"""
    global _assistant
    if _assistant is None:
        _assistant = VoiceAssistant()
    return _assistant

