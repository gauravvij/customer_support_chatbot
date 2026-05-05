# Customer Support Chat Agent with RAG

A Retrieval-Augmented Generation (RAG) powered customer support chat system using ChromaDB and OpenRouter.

## Features

- **Vector Database**: ChromaDB for local document storage and semantic search
- **LLM Integration**: OpenRouter API with google/gemini-3.1-flash-lite
- **Document Support**: PDF, TXT, MD, DOCX file ingestion
- **Embeddings**: sentence-transformers (all-MiniLM-L6-v2)
- **CLI Interface**: Click-based command-line interface
- **Trace Logging**: Complete LLM call logging with prompts, responses, timestamps
- **Sample Data**: Pre-generated fictional TechFlow Solutions company docs

## Project Structure

```
customer_support_chatbot/
├── config.py           # Configuration settings
├── document_loader.py  # PDF, TXT, MD, DOCX text extraction
├── vector_db.py        # ChromaDB wrapper with embeddings
├── llm_client.py       # OpenRouter client with trace logging
├── chat_agent.py       # RAG orchestrator
├── sample_data.py      # Generate sample company docs
├── cli.py              # Click CLI interface
├── main.py             # Entry point
├── requirements.txt    # Dependencies
├── data/
│   ├── chroma_db/      # Vector database storage
│   └── sample/         # Sample company documents
└── logs/
    └── llm_trace.jsonl # LLM call traces
```

## Installation

1. Create virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up OpenRouter API key:
```bash
export OPENROUTER_API_KEY="your-api-key-here"
```

Or create a `.env` file:
```
OPENROUTER_API_KEY=your-api-key-here
```

## Usage

### Quick Start with Sample Data

```bash
# Generate and ingest sample company data
python cli.py setup

# Start chatting
python cli.py chat
```

### Ingest Custom Documents

```bash
# Ingest documents from a directory
python cli.py ingest /path/to/documents

# Clear existing documents first
python cli.py ingest /path/to/documents --clear
```

### Chat Commands

During chat session:
- `/stats` - Show system statistics
- `/clear` - Clear conversation history
- `/help` - Show available commands
- `exit` or `quit` - End session

### Other Commands

```bash
# Show system statistics
python cli.py stats

# Clear all documents
python cli.py clear

# Show help
python cli.py --help
```

## Sample Data

The system includes fictional company documentation for TechFlow Solutions:
- Company Overview
- Pricing Plans
- Getting Started Guide
- Troubleshooting Guide
- Security Policy
- API Documentation
- FAQ

## Trace Logging

All LLM calls are logged to `logs/llm_trace.jsonl` with:
- Full request payload (prompts, model, parameters)
- Full response content
- Timestamps
- Latency metrics
- Error details (if any)

## Configuration

Edit `config.py` to customize:
- `LLM_MODEL` - Model selection (default: google/gemini-3.1-flash-lite)
- `EMBEDDING_MODEL` - Embedding model (default: all-MiniLM-L6-v2)
- `CHUNK_SIZE` - Document chunk size (default: 512)
- `TOP_K_RESULTS` - Number of retrieved documents (default: 5)

## Requirements

- Python 3.8+
- ChromaDB
- sentence-transformers
- openai (for OpenRouter)
- PyPDF2
- python-docx
- click
- python-dotenv
