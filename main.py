import os
os.environ["TOKENIZERS_PARALLELISM"] = "false"
import datetime
import typer
import chromadb
from litellm import completion
from dotenv import load_dotenv
from typing import Optional, List
from rich.console import Console
from rich.table import Table
from rich import print as rprint

# Load environment variables from .env
load_dotenv()

app = typer.Typer(help="Memories: A simple CLI to record and recall personal facts.", add_completion=False)
console = Console()

# Initialize ChromaDB persistent storage
DB_PATH = os.path.join(os.getcwd(), ".chroma_db")
client = chromadb.PersistentClient(path=DB_PATH)

def get_collection(mode: str):
    """Get the collection for the specified mode (default: memories)."""
    return client.get_or_create_collection(name=mode)

def get_model():
    return os.getenv("LLM_MODEL", "openai/gpt-4o-mini")

def add_memory(text: str, mode: str):
    """Adds a new memory to the vector database with a timestamp."""
    collection = get_collection(mode)
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    full_text = f"[{timestamp}] {text}"
    # Use a human-readable ID prefix + timestamp for uniqueness
    mem_id = f"{mode}_{int(datetime.datetime.now().timestamp())}"
    
    collection.add(
        documents=[full_text],
        metadatas=[{"timestamp": timestamp, "original_text": text}],
        ids=[mem_id]
    )
    return mem_id

def query_memories(query_text: str, mode: str, n_results: int = 10) -> str:
    """Retrieves relevant memories for a given query."""
    collection = get_collection(mode)
    # Check if collection is empty to avoid errors
    if collection.count() == 0:
        return "No memories found."

    results = collection.query(
        query_texts=[query_text],
        n_results=n_results
    )
    
    docs = results.get("documents", [[]])[0]
    if not docs:
        return "No relevant memories found."
    
    return "\n".join(docs)

def list_memories(mode: str):
    """Lists recent memories in a table."""
    collection = get_collection(mode)
    count = collection.count()
    if count == 0:
        rprint(f"[yellow]No memories found in collection '{mode}'.[/yellow]")
        return

    # Retrieve all (or limit to last 20 for sanity if huge)
    # ChromaDB get() without args returns everything (limit applies)
    results = collection.get(limit=20) 
    
    ids = results["ids"]
    metadatas = results["metadatas"]
    documents = results["documents"]

    table = Table(title=f"Recent Memories ({mode})")
    table.add_column("ID", style="cyan", no_wrap=True)
    table.add_column("Timestamp", style="magenta")
    table.add_column("Memory", style="green")

    for i, doc in enumerate(documents):
        meta = metadatas[i] if metadatas else {}
        timestamp = meta.get("timestamp", "Unknown") if meta else "Unknown"
        # If we have original text in metadata, use it, otherwise display doc
        text = meta.get("original_text", doc) if meta else doc
        table.add_row(ids[i], timestamp, text)

    console.print(table)

def delete_memory(partial_id: str, mode: str):
    """Deletes a memory by fuzzy ID matching."""
    collection = get_collection(mode)
    
    # Fetch all IDs to perform the search
    all_memories = collection.get()
    all_ids = all_memories["ids"]
    
    # Find matches (substring)
    matches = [mid for mid in all_ids if partial_id in mid]
    
    if len(matches) == 0:
        rprint(f"[red]No memory found matching ID '{partial_id}'[/red]")
    elif len(matches) == 1:
        full_id = matches[0]
        try:
            collection.delete(ids=[full_id])
            rprint(f"[green]Deleted memory:[/green] {full_id}")
        except Exception as e:
            rprint(f"[red]Error deleting memory: {e}[/red]")
    else:
        rprint(f"[yellow]Ambiguous ID '{partial_id}'. Matches found:[/yellow]")
        for m in matches:
            rprint(f" - {m}")
        rprint("[yellow]Please provide a more specific ID.[/yellow]")

def reset_memories(mode: str):
    """Resets the collection."""
    try:
        client.delete_collection(name=mode)
        rprint(f"[bold red]Collection '{mode}' has been deleted.[/bold red]")
    except Exception as e:
        rprint(f"[red]Error resetting collection: {e}[/red]")

@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    text: Optional[List[str]] = typer.Argument(None, help="The memory text to save."),
    mode: str = typer.Option("memories", "--mode", "-m", help="The memory context/collection to use."),
    list_flag: bool = typer.Option(False, "--list", "-l", help="List recent memories."),
    delete_id: Optional[str] = typer.Option(None, "--delete", "-d", help="Delete a memory by ID."),
    reset_flag: bool = typer.Option(False, "--reset", help="Delete all memories in this mode.")
):
    """
    Memories: Record and recall personal facts.
    
    Examples:
      rem "My favorite color is blue"       # Save a memory
      rem                                   # Chat with your memories
      rem --list                            # See recent memories
      rem --delete mem_12345                # Delete a specific memory
      rem --mode work "Meeting at 2pm"      # Save to 'work' collection
      rem --mode work                       # Chat with 'work' memories
    """
    
    # Handle flags first
    if reset_flag:
        if typer.confirm(f"Are you sure you want to delete ALL memories in '{mode}'?"):
            reset_memories(mode)
        return

    if delete_id:
        delete_memory(delete_id, mode)
        return

    if list_flag:
        list_memories(mode)
        return

    # Handle text argument (Add Memory)
    if text:
        memory_content = " ".join(text)
        mem_id = add_memory(memory_content, mode)
        rprint(f"[green]Memory saved ({mode}):[/green] \"{memory_content}\" [dim]({mem_id})[/dim]")
        return

    # Default: Chat Mode
    if ctx.invoked_subcommand is None:
        interactive_chat(mode)

def interactive_chat(mode: str):
    """Starts an interactive RAG chat session."""
    model = get_model()
    rprint(f"[bold cyan]--- Memories Chat ({mode}) ---[/bold cyan]")
    rprint(f"[dim]Model: {model}[/dim]")
    rprint("Type 'exit' or 'quit' to end.\n")
    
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
        context = query_memories(user_input, mode)
        
        prompt_with_context = (
            f"Context from memories:\n{context}\n\n"
            f"User query: {user_input}"
        )
        
        current_messages = messages + [{"role": "user", "content": prompt_with_context}]

        try:
            with typer.progressbar(length=1, label="Thinking...") as bar:
                response = completion(model=model, messages=current_messages)
                bar.update(1)
            
            assistant_message = response.choices[0].message.content
            rprint(f"[bold green]Rem:[/bold green] {assistant_message}")
            
            messages.append({"role": "user", "content": user_input})
            messages.append({"role": "assistant", "content": assistant_message})
            
        except Exception as e:
            rprint(f"[bold red]Error: {e}[/bold red]")

if __name__ == "__main__":
    app()