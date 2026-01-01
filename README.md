# Memories

**Memories** is a simple, intelligent CLI tool that helps you record and recall personal facts, tasks, or random thoughts. It uses a local vector database (ChromaDB) to store your memories and an LLM (Large Language Model) to retrieve and chat about them naturally.

Powered by `litellm`, it supports almost any LLM provider (OpenAI, Anthropic, Google Gemini, etc.) out of the box.

## Features

- 🧠 **Natural Language Recall**: Chat with your memories as if talking to a personal assistant.
- 💾 **Local Storage**: Your data stays on your machine in a local ChromaDB instance.
- 🏷️ **Context Modes**: Switch between contexts like `--mode personal` or `--mode work`.
- ⚡ **Fast & Fuzzy Deletion**: Delete memories easily with partial ID matching (e.g., `mem -d 546`).
- 🛠️ **Model Agnostic**: Use GPT-5.2, Claude 4.5, Gemini Pro, or any model supported by LiteLLM.

## Prerequisites

This project is managed with [uv](https://github.com/astral-sh/uv), an extremely fast Python package manager.

**To install `uv`:**

```bash
# MacOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

`uv` automatically manages Python versions for you. This project requires Python 3.12 (due to ChromaDB dependencies), and `uv` will download and use it locally without messing up your system Python.

## Installation

1.  **Clone the repository:**
    ```bash
    git clone git@github.com:ohnotnow/memories.git
    cd memories
    ```

2.  **Install dependencies:**
    ```bash
    uv sync
    ```

## Configuration

1.  **Create a `.env` file** in the project root:

2.  **Add your API keys and Model selection**:
    ```ini
    # Example .env content
    
    # Select your provider and model (format: provider/model)
    LLM_MODEL=openai/gpt-5.2
    # LLM_MODEL=anthropic/claude-3-5-sonnet-20240620
    # LLM_MODEL=gemini/gemini-1.5-pro

    # Add the corresponding API keys
    OPENAI_API_KEY=sk-...
    # ANTHROPIC_API_KEY=sk-ant-...
    # GEMINI_API_KEY=...
    ```

## Usage

You can run the tool directly using `uv run main.py`, but we recommend setting up the [shell alias](#shell-alias-convenience) below for a smoother experience.

### 1. Save a Memory
Simply type your memory as an argument.
```bash
uv run main.py "Ordered fancy olives - delivery due on the 5th"
```

### 2. Chat with Memories
Run without arguments to start an interactive session.
```bash
uv run main.py
```
> **You:** When are my olives coming?
>
> **Rem:** Your fancy olives are due for delivery on the 5th.

### 3. List Memories
View recent entries with their IDs.
```bash
uv run main.py --list
```

### 4. Delete a Memory
You can delete by full ID or any unique partial ID.
```bash
# If ID is "mem_1767300893.54686"
uv run main.py --delete 546
```

### 5. Context Modes
Keep work and personal life separate.
```bash
uv run main.py --mode work "Meeting with bob at 2pm"
uv run main.py --mode work  # Starts chat with ONLY work memories
```

## Shell Alias (Convenience)

To use `mem` from anywhere in your terminal, add this function to your shell config (`~/.zshrc` or `~/.bashrc`).

**Note:** Update `/path/to/memories` to the actual location where you cloned the repo.

```bash
function mem() {
  # Save current directory
  current_dir=$(pwd)
  
  # Go to project dir to ensure environment is loaded correctly
  cd /path/to/memories
  
  # Run the command
  uv run main.py "$@"
  
  # Return to original directory
  cd "$current_dir"
}
```

Reload your shell (`source ~/.zshrc`), and now you can just do:

```bash
mem "Remember to buy milk"
mem --list
mem
```

## Technical Note

This project is pinned to **Python 3.12**. This is because `chromadb` (specifically its `onnxruntime` dependency) does not yet support Python 3.14. `uv` handles this requirement automatically, so you don't need to manually downgrade your system Python.

## License

MIT License. See [LICENSE](LICENSE) for details.

