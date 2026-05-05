"""
Click-based CLI interface for the customer support chat agent.
"""
import click
from pathlib import Path
from typing import Optional

from config import SAMPLE_DATA_DIR
from vector_db import VectorDB
from chat_agent import RAGChatAgent
from llm_client import LLMClient
from sample_data import generate_sample_data


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """TechFlow Customer Support Chat Agent - RAG-powered CLI tool."""
    pass


@cli.command()
@click.argument('directory', type=click.Path(exists=True, file_okay=False, dir_okay=True))
@click.option('--clear', is_flag=True, help='Clear existing documents before ingestion')
@click.option('--verbose', '-v', is_flag=True, help='Show verbose output')
def ingest(directory: str, clear: bool, verbose: bool):
    """
    Ingest documents from a directory into the vector database.
    
    Supports PDF, TXT, MD, and DOCX files recursively.
    """
    db = VectorDB()
    
    if clear:
        click.confirm("Are you sure you want to clear all existing documents?", abort=True)
        db.clear_collection()
        click.echo("✓ Cleared existing documents")
    
    click.echo(f"Ingesting documents from: {directory}")
    
    try:
        total_chunks = db.ingest_documents(Path(directory), show_progress=verbose)
        click.echo(f"✓ Successfully ingested {total_chunks} chunks from documents")
        
        stats = db.get_collection_stats()
        click.echo(f"\nDatabase stats:")
        click.echo(f"  Total documents: {stats['total_documents']}")
        click.echo(f"  Collection: {stats['collection_name']}")
        click.echo(f"  Path: {stats['db_path']}")
        
    except Exception as e:
        click.echo(f"✗ Error during ingestion: {e}", err=True)
        raise click.Abort()


@cli.command()
@click.option('--source', '-s', type=click.Choice(['sample', 'custom']), default='sample',
              help='Data source to ingest')
@click.option('--directory', '-d', type=click.Path(exists=True, file_okay=False, dir_okay=True),
              help='Custom directory to ingest (required if source=custom)')
def setup(source: str, directory: Optional[str]):
    """
    Set up the chat agent with initial data.
    
    Generates sample data and ingests it into the vector database.
    """
    if source == 'custom' and not directory:
        click.echo("✗ --directory is required when using --source=custom", err=True)
        raise click.Abort()
    
    if source == 'sample':
        click.echo("Generating sample company data...")
        count = generate_sample_data()
        click.echo(f"✓ Generated {count} sample documents")
        ingest_dir = SAMPLE_DATA_DIR
    else:
        ingest_dir = Path(directory)
    
    click.echo(f"\nIngesting documents into vector database...")
    db = VectorDB()
    
    try:
        total_chunks = db.ingest_documents(ingest_dir, show_progress=True)
        click.echo(f"\n✓ Setup complete! Ingested {total_chunks} chunks")
        
        stats = db.get_collection_stats()
        click.echo(f"\nYour chat agent is ready!")
        click.echo(f"  Total documents in DB: {stats['total_documents']}")
        click.echo(f"\nStart chatting with: python cli.py chat")
        
    except Exception as e:
        click.echo(f"✗ Error during setup: {e}", err=True)
        raise click.Abort()


@cli.command()
@click.option('--no-sources', is_flag=True, help='Hide source citations in responses')
@click.option('--session-id', help='Resume an existing session by ID')
def chat(no_sources: bool, session_id: str):
    """
    Start an interactive chat session with the support agent.
    
    Each session gets a unique ID and dedicated trace log file.
    Type 'exit', 'quit', or press Ctrl+C to end the session.
    Commands:
      /stats    - Show conversation and system statistics
      /clear    - Clear conversation history
      /help     - Show available commands
      /session  - Show current session info
    """
    from session_logger import SessionLogger
    
    # Create or resume session
    if session_id:
        session_data = SessionLogger.load_session(session_id)
        if session_data:
            session_logger = SessionLogger(session_id=session_id)
            click.echo(f"📂 Resuming session: {session_id[:8]}...")
        else:
            click.echo(f"⚠ Session {session_id} not found. Starting new session.")
            session_logger = SessionLogger()
    else:
        session_logger = SessionLogger()
    
    agent = RAGChatAgent(session_logger=session_logger)
    
    # Check if database has documents
    stats = agent.get_stats()
    if stats['vector_db']['total_documents'] == 0:
        click.echo("⚠ No documents found in the database.")
        click.echo("Run 'python cli.py setup' first to ingest sample data,")
        click.echo("or 'python cli.py ingest <directory>' to add your own documents.")
        raise click.Abort()
    
    click.echo("=" * 60)
    click.echo("🤖 TechFlow Customer Support Agent")
    click.echo("=" * 60)
    click.echo(f"📚 Documents in knowledge base: {stats['vector_db']['total_documents']}")
    click.echo(f"🆔 Session ID: {agent.session_id[:8]}...")
    click.echo(f"📝 Log file: {agent.get_session_log_path()}")
    click.echo("Type your question or '/help' for commands. Type 'exit' to quit.")
    click.echo("-" * 60)
    
    while True:
        try:
            user_input = click.prompt("\nYou", type=str).strip()
            
            if not user_input:
                continue
            
            # Handle exit
            if user_input.lower() in ('exit', 'quit', 'bye'):
                click.echo("\n👋 Goodbye!")
                break
            
            # Handle commands
            if user_input.startswith('/'):
                if user_input == '/stats':
                    stats = agent.get_stats()
                    click.echo("\n📊 Statistics:")
                    click.echo(f"  Documents: {stats['vector_db']['total_documents']}")
                    click.echo(f"  Session ID: {stats['session']['session_id'][:8]}...")
                    click.echo(f"  Messages: {stats['session']['message_count']}")
                    click.echo(f"  LLM calls: {stats['session']['llm_call_count']}")
                    click.echo(f"  Conversation turns: {stats['conversation_turns']}")
                
                elif user_input == '/session':
                    summary = agent.session_logger.get_session_summary()
                    click.echo("\n📝 Session Info:")
                    click.echo(f"  Session ID: {summary['session_id']}")
                    click.echo(f"  Started: {summary['start_time']}")
                    click.echo(f"  Messages: {summary['message_count']}")
                    click.echo(f"  LLM calls: {summary['llm_call_count']}")
                    click.echo(f"  Log file: {summary['log_file']}")
                
                elif user_input == '/clear':
                    agent.clear_history()
                    click.echo("✓ Conversation history cleared")
                
                elif user_input == '/help':
                    click.echo("\n📖 Available commands:")
                    click.echo("  /stats   - Show system statistics")
                    click.echo("  /session - Show current session info")
                    click.echo("  /clear   - Clear conversation history")
                    click.echo("  /help    - Show this help message")
                    click.echo("  exit     - Quit the chat")
                
                else:
                    click.echo(f"Unknown command: {user_input}. Type /help for available commands.")
                
                continue
            
            # Process chat message
            with click.progressbar(length=1, label="Thinking", show_eta=False) as bar:
                response = agent.chat(user_input, include_sources=not no_sources)
                bar.update(1)
            
            click.echo(f"\n🤖 Agent: {response['response']}")
            
            if response['sources'] and not no_sources:
                click.echo("\n📚 Sources:")
                for i, source in enumerate(response['sources'], 1):
                    similarity = source['similarity_score'] * 100
                    click.echo(f"  {i}. {source['source']} (relevance: {similarity:.1f}%)")
            
            click.echo(f"\n⏱️  Response time: {response['latency_ms']}ms")
            
        except click.Abort:
            click.echo("\n👋 Goodbye!")
            break
        except KeyboardInterrupt:
            click.echo("\n👋 Goodbye!")
            break
        except Exception as e:
            click.echo(f"\n✗ Error: {e}", err=True)


@cli.command()
def stats():
    """Show system statistics and status."""
    try:
        db = VectorDB()
        db_stats = db.get_collection_stats()
        
        click.echo("📊 System Statistics")
        click.echo("=" * 40)
        
        click.echo("\n🗄️ Vector Database:")
        click.echo(f"  Collection: {db_stats['collection_name']}")
        click.echo(f"  Documents: {db_stats['total_documents']}")
        click.echo(f"  Path: {db_stats['db_path']}")
        
        # Show recent sessions
        from session_logger import SessionLogger
        sessions = SessionLogger.list_sessions()
        if sessions:
            click.echo(f"\n📝 Recent Sessions:")
            for session in sessions[:5]:
                click.echo(f"  {session['session_id'][:8]}... - {session['message_count']} messages")
        
    except Exception as e:
        click.echo(f"✗ Error getting stats: {e}", err=True)
        raise click.Abort()


@cli.command()
@click.confirmation_option(prompt='Are you sure you want to clear all documents?')
def clear():
    """Clear all documents from the vector database."""
    try:
        db = VectorDB()
        db.clear_collection()
        click.echo("✓ All documents cleared from the database")
    except Exception as e:
        click.echo(f"✗ Error clearing database: {e}", err=True)
        raise click.Abort()


if __name__ == '__main__':
    cli()
