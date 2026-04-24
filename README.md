# The Society: AI Agent Simulation

## The Story
**The Society** is a micro-simulation of autonomous, LLM-powered agents living in a shared world. Each agent is born with a specific identity, role, and set of skills (e.g., Farming, Water Management, Engineering). To survive, they must navigate a dynamic task market, manage decaying personal needs (Food, Money, Knowledge, Social), and interact with one another.

As the days (ticks) pass, the environment goes through economic cycles. Agents evaluate their current needs and make decisions driven by LLMs. They can choose to work, research, socialize, or rest. Along the way, they form localized memories, share discoveries in a collective Library, and build social networks based on their interactions. Will they cooperate to build a stable society, or will they fail to manage their resources and starve?

## Features & Architecture
- `agent.py`: The `HybridAgent` logic. Handlers for LLM decision-making, fallback rules, memory storage, and executing actions.
- `models.py`: Pydantic data models defining `AgentState`, `Needs`, `Identity`, and `MemoryEvent`.
- `environment.py`: Manages the world state, resources, economic indices, and the active task market.
- `institutions.py`: Shared societal constructs, like the `Library` (a mock vector database for collective knowledge).
- `main.py`: The society builder. Initializes the environment and seeds the world with its first citizens.
- `visualizer.py`: A live Streamlit dashboard to watch the society's needs, economy, and social graph evolve in real-time.

## Setup & Installation

1. **Install dependencies:**
   Ensure you have Python 3.9+ installed, then run:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment:**
   The agents require an LLM "brain" to make complex decisions. The system prefers a local LLM but will seamlessly fall back to a cloud model if the local server is unreachable.
   
   Copy the `.env.example` file to create your own `.env`:
   ```bash
   cp .env.example .env
   ```
   
   Open `.env` and adjust the variables:
   - **Local LLM (Primary):** Install [Ollama](https://ollama.ai/), pull a model (e.g., `ollama run llama3`), and configure `OLLAMA_BASE_URL` and `OLLAMA_MODEL`.
   - **Cloud LLM (Fallback):** The agents fall back to NVIDIA NIM models if local models aren't available. Insert your `NVIDIA_API_KEY`.
   - **OpenAI (Optional):** Add `OPENAI_API_KEY` if you wish to swap in standard OpenAI integration.

## Run Simulation

Launch the live Streamlit visualizer to observe the agents making decisions:
```bash
streamlit run visualizer.py
```
