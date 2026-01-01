import os
os.environ["TOKENIZERS_PARALLELISM"] = "false"
import datetime
import typer
import chromadb
from litellm import completion
from dotenv import load_dotenv
from typing import Optional, List

# Load environment variables from .env
load_dotenv()

app = typer.Typer(help="Memories: A simple CLI to record and recall personal facts.", add_completion=False)

# Initialize ChromaDB persistent storage
DB_PATH = os.path.join(os.getcwd(), ".chroma_db")
client = chromadb.PersistentClient(path=DB_PATH)
# ChromaDB 0.3.x might behave differently, but PersistentClient is standard now.
collection = client.get_or_create_collection(name="memories")

def get_model():
    return os.getenv("LLM_MODEL", "openai/gpt-4o-mini")

def add_memory(text: str):
    """Adds a new memory to the vector database with a timestamp."""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    full_text = f"[{timestamp}] {text}"
    collection.add(
        documents=[full_text],
        metadatas=[{"timestamp": timestamp, "original_text": text}],
        ids=[f"mem_{datetime.datetime.now().timestamp()}"]
    )

def query_memories(query_text: str, n_results: int = 10) -> str:
    """Retrieves relevant memories for a given query."""
    results = collection.query(
        query_texts=[query_text],
        n_results=n_results
    )
    
    docs = results.get("documents", [[]])[0]
    if not docs:
        return "No relevant memories found."
    
    return "\n".join(docs)

@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    text: Optional[List[str]] = typer.Argument(None, help="The memory text to save.")
):
    """
    If text is provided, save it as a memory.
    If no text is provided, start an interactive chat session.
    """
    if text:
        memory_content = " ".join(text)
        add_memory(memory_content)
        typer.echo(f"Memory saved: \"{memory_content}\"")
        return

    if ctx.invoked_subcommand is None:
        interactive_chat()

def interactive_chat():
    """Starts an interactive RAG chat session."""
    model = get_model()
    typer.secho(f"--- Memories Chat (Model: {model}) ---", fg=typer.colors.CYAN)
    typer.echo("Type 'exit' or 'quit' to end.\n")
    
    # We'll keep a simple chat history
    messages = [
        {
            "role": "system", 
            "content": (
                f"You are a personal memory assistant. Today is {datetime.date.today().strftime('%A, %d %B %Y')}. "
                "Use the provided context from the user's past memories to answer their questions. "
                "If the context doesn't contain the answer, say you don't know based on their memories. "
                "Keep responses conversational and concise."
            )
        }
    ]

    while True:
        user_input = typer.prompt("You", prompt_suffix=" > ")
        if user_input.lower() in ["exit", "quit"]:
            break

        # RAG: Retrieve context
        context = query_memories(user_input)
        
        # Build prompt with context
        prompt_with_context = (
            f"Context from memories:\n{context}\n\n"
            f"User query: {user_input}"
        )
        
        # We don't want to bloat the chat history with the raw context for every turn,
        # but we need it for the current turn.
        current_messages = messages + [{"role": "user", "content": prompt_with_context}]

        try:
            with typer.progressbar(length=1, label="Thinking...") as bar:
                response = completion(model=model, messages=current_messages)
                bar.update(1)
            
            assistant_message = response.choices[0].message.content
            typer.secho(f"Rem: {assistant_message}", fg=typer.colors.GREEN)
            
            # Persist the actual conversation (without the injected context block)
            messages.append({"role": "user", "content": user_input})
            messages.append({"role": "assistant", "content": assistant_message})
            
        except Exception as e:
            typer.secho(f"Error: {e}", fg=typer.colors.RED)

if __name__ == "__main__":
    app()
