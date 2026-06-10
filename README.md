# The Pitch Visualizer: From Words to Storyboard 🎬

**The Pitch Visualizer** is a production-grade, AI-powered storytelling platform that converts business narratives, sales pitches, and success stories into visually coherent multi-panel storyboards. By leveraging natural language processing (NLP), advanced prompt engineering, and offline/online image generation backends, it creates structured storytelling frames complete with styled imagery, narrative consistency, and impact scoring metrics.

---

## 🚀 Key Features

- **Semantic Narrative Segmentation**: Uses spaCy NLP sentence tokenization and parsing to partition 3-10 sentence narratives into distinct, logical scene panels.
- **Story Bible (Visual Consistency)**: Maintains character description, settings, visual styles, and emotional attributes across panels.
- **spaCy-Based Pronoun Normalizer**: Dynamically replaces personal and possessive pronouns (like *she*, *her*, *their*) with the protagonist's name inside prompts to guarantee character/object continuity.
- **Dual Image Generation Engines**:
  - **Local Offline (Hugging Face)**: Runs `runwayml/stable-diffusion-v1-5` locally (cached model) with negative prompting, configurable step parameters, and reproducible manual seeds.
  - **Cloud-Based (Pollinations)**: Provides fast, GPU-accelerated cloud generation with robust auto-retry handlers and web header routing.
- **Gemini-Powered Prompt Refinement**: Utilizes the modern `google-genai` SDK and `"gemini-2.5-flash"` client API to automatically transform raw scenes into keyword-driven visually rich prompts under 60 words to bypass CLIP token truncation.
- **Narrative Performance Scoring**: Measures clarity, emotional impact, persuasiveness, and business value density from the text inputs.
- **Structured Formatted Exports**:
  - **PDF Export**: Generates a professional multi-page storyboard report ready for client presentations.
  - **JSON Export**: Provides structured data of the storyboard nodes for integration with other applications.

---

## 🛠️ Technology Stack

| Layer | Component / Library | Purpose |
|---|---|---|
| **Backend Framework** | FastAPI | High-performance, async Python web API framework |
| **Server** | Uvicorn | ASGI server implementation |
| **Natural Language Processing** | spaCy (`en_core_web_sm`) | Named Entity Recognition (NER), tokenization, POS tagging |
| **Local Diffusion Pipeline** | PyTorch & Hugging Face `diffusers` | Local CPU/GPU Stable Diffusion v1.5 execution |
| **Cloud Prompt Refiner** | `google-genai` SDK | Gemini 2.5 Flash API client |
| **Image Formatting** | PIL / Pillow | Image processing and canvas operations |
| **Report Generation** | reportlab | Programmatic multi-page PDF generation |
| **Frontend UI** | HTML5, Vanilla CSS3, Javascript | Dynamic SaaS-styled glassmorphic dashboard |

---

## ⚙️ Configuration & Installation

### 1. Prerequisites
- Python 3.10 or 3.11
- Windows, macOS, or Linux

### 2. Setup Guide
Clone the repository, initialize your virtual environment, and install dependencies:

```bash
# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate   # On Windows
source venv/bin/activate  # On macOS/Linux

# Install required python packages
pip install -r requirements.txt

# Download the required spaCy model
python -m spacy download en_core_web_sm
```

### 3. Environment Variables (`.env`)
Create a `.env` file based on `.env.example` to choose your engine and input keys:

```env
# Choose between: "huggingface" (local CPU/GPU model) or "pollinations" (fast cloud generation)
IMAGE_PROVIDER=huggingface

# (Optional) Hugging Face credentials for gated models
HF_API_TOKEN=

# (Optional) Gemini API Key for refined visual prompt engineering
GEMINI_API_KEY=your_gemini_api_key_here

# (Optional) Stability AI model parameters
STABILITY_API_KEY=
```

---

## 📂 Project Architecture

```
pitch_visualizer/
├── app/
│   ├── main.py                 # FastAPI application factory
│   ├── routes/
│   │   └── storyboard.py       # API endpoints & streaming generation handlers
│   ├── services/
│   │   ├── segmentation.py     # NLP-based scene tokenization
│   │   ├── story_analysis.py   # Narrative parsing & NER character extractor
│   │   ├── story_bible.py      # Visually consistent story constraints
│   │   ├── prompt_engineering.py # Gemini 2.5 Flash prompt refiner & pronoun normalizer
│   │   ├── image_generation.py # Local/Cloud image providers & fallback handlers
│   │   ├── director_mode.py    # Camera angles & cinematic director attributes
│   │   ├── impact_scoring.py   # Text analysis scoring logic
│   │   └── export_service.py   # reportlab PDF builder & JSON export payloads
│   ├── templates/
│   │   ├── base.html           # Main page structure & UI components
│   │   ├── home.html           # Textarea narrative input form
│   │   └── storyboard.html     # Responsive timeline grid cards
│   ├── static/
│   │   ├── css/styles.css      # SaaS style guidelines & animations
│   │   ├── js/app.js           # AJAX stream fetcher & client exports
│   │   └── generated/          # Storage folder for output images
├── run.py                      # App start file
├── requirements.txt            # Package declarations
├── .env                        # Active configurations
└── README.md                   # This documentation
```

---

## 🏃 Running the Server

Start the application locally:
```bash
python run.py
```
Open your browser and navigate to **`http://127.0.0.1:8000`** to generate your storyboards.

---

## Demo Video

https://drive.google.com/file/d/19X4PYM6YzCIv5W7oIthPxDoVatEoFaen/view?usp=sharing

## 📋 API Specifications

- **`GET /`**: Renders the main dashboard input screen.
- **`POST /generate`**: Handles classic synchronous form submissions to output the static storyboard.
- **`POST /api/generate-stream`**: Server-Sent Events (SSE) streaming API used by the frontend to segment narratives, refine prompts, and load images sequentially for real-time progress.
- **`POST /export/json`**: Packages the storyboard metadata into a JSON format download.
- **`POST /export/pdf`**: Converts the active storyboard into a multi-page PDF presentation.
