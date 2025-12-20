# LiveJournal AI Research

A tool for analyzing the evolution of AI discussions on LiveJournal. It traverses posts backward in time, extracts AI-related content, and caches results for efficient re-processing.

## Features

- **Backward time traversal**: Iterates through posts from newest to oldest
- **Keyword filtering**: Extracts posts and comments containing AI-related keywords (GPT, LLM, AI, нейросеть, etc.)
- **AI Opinion Analysis**: Uses OpenAI LLM to extract brief phrases characterizing people's opinions about AI
- **Caching**: Stores processed posts locally to avoid redundant API calls
- **Configurable**: All settings manageable via `.env` file
- **Rate limiting**: Built-in delays to respect API limits

## Installation

1. Clone the repository
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and configure your credentials

## Configuration

Copy `.env.example` to `.env` and set the following variables:

### Required

| Variable | Description |
|----------|-------------|
| `LJ_USERNAME` | Your LiveJournal username |
| `LJ_PASSWORD` | Your LiveJournal password |
| `LJ_USEJOURNAL` | Target journal to analyze |
| `OPENAI_API_KEY` | OpenAI API key (for AI Opinion Analyzer) |

### Optional

| Variable | Default | Description |
|----------|---------|-------------|
| `LJ_USER_AGENT_EMAIL` | `bot@example.com` | Email for User-Agent header (avoids 503 errors) |
| `LJ_START_DATE` | `2024-01-01` | Oldest date to fetch (YYYY-MM-DD) |
| `LJ_BATCH_SIZE` | `50` | Posts per API call (max 50) |
| `LJ_MAX_COMMENT_LEVEL` | `3` | Max comment thread depth |
| `LJ_REQUEST_DELAY` | `1.0` | Seconds between API requests |
| `LJ_MAX_POSTS` | `0` | Max posts to process (0 = unlimited) |
| `LJ_SERVER_URL` | `https://www.livejournal.com/interface/xmlrpc` | LiveJournal XML-RPC endpoint |
| `AZURE_OPENAI_ENDPOINT` | `None` | Azure OpenAI Endpoint (if using Azure) |

## Usage

### Collecting Posts

```bash
python lj_ai_research.py
```

The app will:

1. Connect to LiveJournal using your credentials
2. Iterate through posts from the target journal
3. Filter for AI-related content
4. Cache results in the `cache/` directory
5. Display progress and summaries

## Project Structure

```text
├── lj_ai_research.py      # Main application
├── ai_opinion_analyzer.py # OpenAI-based opinion extraction
├── ai_opinion_analysis.py # Data structures for opinion analysis
├── post_iterator.py       # Post traversal logic
├── lj_authenticator.py    # LiveJournal authentication
├── lj_xml_client.py       # LiveJournal XML-RPC client
├── lj_transport.py        # Custom XML-RPC transport
├── lj_cache.py            # Local caching system for posts
├── opinion_cache.py       # Caching system for opinion analysis
├── lj_data.py             # Data models
├── config.py              # Configuration management
├── utils.py               # Helper utilities
├── requirements.txt       # Python dependencies
├── .env.example           # Configuration template
└── cache/                 # Cached data (JSON)
```

## Keywords

The app filters content for these AI-related terms:

- English: Chat GPT, GPT, LLM, AI
- Russian: БЯМ, ИИ, нейросеть

## License

MIT

## Acknowledgments

This app was vibecoded under human supervision.
