# The Personal Shopper

A personal shopping tool powered by Claude Opus 4.6. Three opinionated fashion personas — Lucy Williams, Gwyneth Paltrow, and Kim Kardashian — debate and recommend clothing and homeware options tailored to your wife's exact taste and sizes.

## Features

- **Three distinct personas** with genuine, clashing opinions
- **Live web search** — Claude searches for real, current products with direct links
- **Size-aware** — recommendations scoped to UK S tops, waist 27 trousers, M pants, 32DD bras
- **Clothing & Homeware** modes
- **Real-time streaming** debate with persona-coloured responses
- **Preference memory** — approved brands, loved pieces, and things to avoid are baked in

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set your API key
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY

# 3. Run
python app.py
```

Then open **http://localhost:5000**

## Usage

1. Select **Clothing** or **Homeware**
2. Type what you're looking for (e.g. *"silk tops for summer"*, *"linen trousers"*, *"bedroom candles"*)
3. Hit **Find options →**
4. Watch Lucy, Gwyneth, and Kim debate live — each with 5 picks and direct links

## Architecture

| File | Purpose |
|------|---------|
| `app.py` | Flask server, SSE streaming endpoint, agentic loop |
| `personas.py` | System prompt encoding all three personas, preferences, and output format |
| `templates/index.html` | Single-page UI with real-time markdown rendering |
| `requirements.txt` | Python dependencies |

The backend uses **Claude Opus 4.6** with the server-side **web_search** tool and adaptive thinking. Responses stream via **Server-Sent Events** so the debate appears in real time as Claude generates it.