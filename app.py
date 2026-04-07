import os
import ssl
from flask import Flask, render_template, request, flash, redirect, url_for
import nltk
from openai import OpenAI
import threading

app = Flask(__name__)
# Secret key is needed for session/flash messages
app.secret_key = 'super_secret_pitch_key'

# Initialize OpenAI Client.
# IMPORTANT: Insert your OpenAI API key below or set it as an environment variable OPENAI_API_KEY
# Example: os.environ.get("OPENAI_API_KEY", "sk-proj-YOUR-API-KEY-HERE")
client = OpenAI(
    api_key=os.environ.get("OPENAI_API_KEY", "YOUR_OPENAI_API_KEY_HERE")
)

def setup_nltk():
    """Download NLTK tokenizer models if they don't exist."""
    try:
        try:
            _create_unverified_https_context = ssl._create_unverified_context
        except AttributeError:
            pass
        else:
            ssl._create_default_https_context = _create_unverified_https_context
            
        nltk.data.find('tokenizers/punkt_tab')
    except LookupError:
        print("Downloading NLTK punkt_tab...")
        nltk.download('punkt_tab')
    
    try:
        nltk.data.find('tokenizers/punkt')
    except LookupError:
        print("Downloading NLTK punkt...")
        nltk.download('punkt')

# Run setup in background to avoid blocking initial startup
threading.Thread(target=setup_nltk).start()


def enhance_prompt(sentence):
    """
    Append descriptive and artistic keywords to the basic sentence to generate 
    a highly detailed visual prompt for DALL-E.
    """
    base = sentence.strip()
    if not base.endswith('.'):
        base += '.'
    
    # Optional enhancement. For the sake of simplicity and quality, we append style modifiers.
    # We could also use another LLM call to rewrite the prompt.
    style_modifiers = "Cinematic lighting, high-quality, concept art style, ultra-detailed, vibrant colors, epic composition, digital illustration."
    return f"{base} {style_modifiers}"


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/generate', methods=['POST'])
def generate():
    text = request.form.get('narrative_text', '').strip()
    
    if not text:
        flash("Please enter some text to generate a storyboard.", 'error')
        return redirect(url_for('index'))
    
    try:
        # 1. Segment text into sentences
        sentences = nltk.tokenize.sent_tokenize(text)
        
        # Filter out very short or empty sentences
        sentences = [s.strip() for s in sentences if len(s.strip()) > 5]
        
        storyboard_data = []
        
        # 2 & 3. Enhance prompts and generate images
        for sentence in sentences:
            enhanced_prompt = enhance_prompt(sentence)
            
            # Call DALL-E API (dall-e-3)
            # You can switch to model="dall-e-2" if you prefer faster/cheaper generation
            response = client.images.generate(
                model="dall-e-3",
                prompt=enhanced_prompt,
                size="1024x1024",
                quality="standard",
                n=1,
            )
            
            image_url = response.data[0].url
            
            storyboard_data.append({
                'sentence': sentence,
                'image_url': image_url
            })
            
        return render_template('storyboard.html', panels=storyboard_data)
        
    except Exception as e:
        flash(f"An error occurred: {str(e)}", 'error')
        return redirect(url_for('index'))

if __name__ == '__main__':
    # Make sure we run in debug mode for development
    app.run(debug=True, port=5000)
