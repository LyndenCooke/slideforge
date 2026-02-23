#!/usr/bin/env python3
"""
SlideForge - AI Lesson Slide Generator
=======================================
Main entry point for SlideForge.

Usage:
    python main.py server       # Run webhook server (for OpenClaw)
    python main.py bot          # Run Telegram bot (standalone)
    python main.py generate     # Run demo generation
    python main.py test         # Run tests

Environment:
    Set OPENCLAW_BOT_TOKEN in .env for OpenClaw integration
    Set ANTHROPIC_API_KEY for content generation
"""

import sys
import asyncio
from pathlib import Path

# Add execution to path
sys.path.insert(0, str(Path(__file__).parent / "execution"))


def run_server():
    """Start the webhook server for OpenClaw integration."""
    from openclaw_adapter import main as server_main
    server_main()


def run_bot():
    """Start the Telegram bot (standalone mode)."""
    from telegram_bot import main as bot_main
    bot_main()


async def run_demo():
    """Run a demo lesson generation."""
    from orchestrate_pipeline import SlideForgeOrchestrator

    print("SlideForge Demo Generation")
    print("=" * 60)

    orchestrator = SlideForgeOrchestrator(
        output_dir=str(Path(__file__).parent / ".tmp")
    )

    result = await orchestrator.run_pipeline(
        teacher_id="demo_user",
        topic="Adding and Subtracting Fractions with the Same Denominator",
        year_group="Year 4",
        subject="Mathematics",
        scheme_of_work="White Rose Maths",
        framework="i_do_we_do_you_do",
        export_format="pptx"
    )

    if result.success:
        print(f"\nSuccess! Output file: {result.output_file}")
        print(f"Generated {result.slides_count} slides in {result.duration_seconds:.1f}s")
    else:
        print(f"\nFailed at stage: {result.stage_reached.value}")
        print(f"Errors: {result.errors}")

    return result.success


def run_tests():
    """Run the test suite."""
    from tests.test_pipeline import run_all_tests
    return run_all_tests()


def run_html_preview():
    """Generate HTML preview from example data."""
    import json
    from render_html import HTMLRenderer
    from build_slides import SlideBuilder

    templates_dir = Path(__file__).parent / "templates"

    with open(templates_dir / "example_template_dna.json") as f:
        template_data = json.load(f)

    with open(templates_dir / "example_lesson_content.json") as f:
        lesson_content = json.load(f)

    template_dna = template_data.get("layouts", [])

    # Build slides
    builder = SlideBuilder(template_dna, lesson_content)
    slides = builder.build_slides()

    # Render to HTML
    renderer = HTMLRenderer(str(Path(__file__).parent / ".tmp" / "preview"))
    output = renderer.save_preview(slides, "lesson_preview.html")

    print(f"HTML preview generated: {output}")
    return True


def print_usage():
    """Print usage information."""
    print("""
SlideForge - AI Lesson Slide Generator

Usage:
    python main.py <command>

Commands:
    server      Start webhook server (OpenClaw integration) - PORT 5000
    bot         Start standalone Telegram bot
    generate    Run demo lesson generation
    preview     Generate HTML preview from example data
    test        Run the test suite
    help        Show this help message

Environment Variables:
    OPENCLAW_BOT_TOKEN      Bot token for sending files via Telegram
    ANTHROPIC_API_KEY       Claude API key (for content generation)
    OPENAI_API_KEY          OpenAI key (for Whisper/DALL-E)
    GOOGLE_API_KEY          Gemini key (for image analysis/generation)
    PERPLEXITY_API_KEY      Perplexity key (for curriculum research)

OpenClaw Integration:
    1. Set OPENCLAW_BOT_TOKEN in .env
    2. Run: python main.py server
    3. Jeff (OpenClaw) POSTs to http://<your-ip>:5000/lesson-request
    4. SlideForge sends files back via Telegram

Standalone Mode:
    1. Set TELEGRAM_BOT_TOKEN in .env
    2. Run: python main.py bot
""")


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print_usage()
        return

    command = sys.argv[1].lower()

    if command == "server":
        run_server()

    elif command == "bot":
        run_bot()

    elif command == "generate":
        success = asyncio.run(run_demo())
        sys.exit(0 if success else 1)

    elif command == "preview":
        run_html_preview()

    elif command == "test":
        success = run_tests()
        sys.exit(0 if success else 1)

    elif command in ("help", "-h", "--help"):
        print_usage()

    else:
        print(f"Unknown command: {command}")
        print_usage()
        sys.exit(1)


if __name__ == "__main__":
    main()
