# LangChain Multi-Agent Research System

A research assistant that searches the web, extracts useful page content, writes a report, and asks a critic chain to review it. The language model provider is Groq; Tavily is used separately for web search.

## Architecture

```text
                         ┌─────────────────────────────┐
                         │ User enters a research topic│
                         └──────────────┬──────────────┘
                                        │
                  ┌─────────────────────┴────────────────────┐
                  │                                          │
          Streamlit: app.py                          CLI: main.py
       UI + per-step progress                  fixed topic + terminal output
                  │                                          │
                  │                                  pipeline.py
                  │                              run_research_pipeline()
                  └─────────────────────┬────────────────────┘
                                        │
                             Shared components in agents.py
                                        │
       ┌────────────────┬───────────────┼─────────────────┐
       │                │               │                 │
  Search Agent     Reader Agent     Writer Chain     Critic Chain
  Groq model        Groq model       Groq model        Groq model
       │                │
  web_search()     scrape_url()
       │                │
  Tavily API       HTTP page fetch
                    ├─ Trafilatura extraction
                    ├─ Readability + BeautifulSoup fallback
                    └─ Plain page-text fallback
```

### Request flow

1. The user supplies a topic in `app.py`, or the fixed `topic` in `main.py` is used.
2. The **Search Agent** asks the Groq model to use `web_search(query)`. The tool calls Tavily and returns up to five results with titles, URLs, and short snippets.
3. The **Reader Agent** reviews those results, selects a relevant URL, and uses `scrape_url(url)`. The tool fetches the page and tries Trafilatura first, then Readability with BeautifulSoup, then plain HTML text. Extracted content is limited to 5,000 characters.
4. The **Writer Chain** combines the search and extracted text and asks Groq for a structured report with an introduction, findings, conclusion, and sources.
5. The **Critic Chain** asks Groq to score the report and list strengths, areas to improve, and a verdict.
6. The Streamlit UI displays the search results, extracted content, report, and critique. The report can be downloaded as Markdown. The CLI pipeline prints each stage and returns the collected results.

Groq provides reasoning, tool selection, writing, and review. Tavily performs web search. The page scraper uses HTTP and local extraction libraries; it does not use either model provider.

## Project structure

```text
LangChainMultiAgentResearchSystem/
├── app.py                       # Streamlit UI and interactive pipeline
├── main.py                      # CLI entry point and default topic
├── requirements.txt             # Runtime dependencies
├── README.md
├── LICENSE
└── src/
    ├── __init__.py
    ├── agents/
    │   ├── __init__.py
    │   └── agents.py            # Groq model, agents, writer and critic chains
    ├── pipelines/
    │   ├── __init__.py
    │   └── pipeline.py          # CLI orchestration of the four research stages
    └── tools/
        ├── __init__.py
        └── tools.py             # Tavily web_search and scrape_url tools
```

If you use the local `.groq/` virtual environment, it is generated locally and is not application source code.

## Setup

Requires Python 3.11 or newer.

From the project directory, create and activate a virtual environment in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create a `.env` file in the project root:

```dotenv
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
GROQ_MODEL=llama-3.3-70b-versatile
```

`GROQ_MODEL` is optional; the application uses the value shown above when it is not set. Obtain credentials from [Groq](https://console.groq.com/keys) and [Tavily](https://tavily.com/). Keep `.env` private and do not commit real keys.

## Run

Start the interactive UI:

```powershell
python -m streamlit run app.py
```

Run the command-line version:

```powershell
python main.py
```

Change the `topic` variable in `main.py` to use a different CLI topic. Both entry points require valid Groq and Tavily credentials.

## Main components

### `src/tools/tools.py`

- `web_search(query)` checks for `TAVILY_API_KEY`, requests up to five Tavily results, and formats the result title, URL, and snippet for the Search Agent.
- `scrape_url(url)` fetches a page with a timeout and extracts readable text through its fallback strategies. Network and extraction problems are returned as readable tool output so the Reader Agent can respond.

### `src/agents/agents.py`

- Loads `.env` and configures one shared `ChatGroq` model using `GROQ_API_KEY` and `GROQ_MODEL`.
- `build_search_agent()` gives the model the `web_search` tool.
- `build_reader_agent()` gives the model the `scrape_url` tool.
- `writer_chain` turns the research evidence into a structured report.
- `critic_chain` reviews the report and produces a score and feedback.

### `src/pipelines/pipeline.py`

`run_research_pipeline(topic)` runs search, reading, writing, and critique in order, prints progress and intermediate results, and returns a dictionary containing the search results, scraped content, report, and feedback. `main.py` calls this function.

### `app.py`

Provides the browser UI, topic input, progress indicators, result panels, and Markdown download. It invokes the shared agents and chains directly so it can update the UI after each stage.

## Troubleshooting

- **Missing `GROQ_API_KEY`**: add it to the project-root `.env` file. The research agents cannot initialize without it.
- **Missing `TAVILY_API_KEY`**: add it to `.env`; the Search Agent needs it to call Tavily.
- **Dependency installation issues**: activate the intended virtual environment and run `python -m pip install -r requirements.txt` so `pip` targets that interpreter.

## License

See [LICENSE](LICENSE).
