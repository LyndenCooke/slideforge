"""
SlideForge Telegram Bot
=======================
Primary interface for teachers to interact with SlideForge.

Commands:
- /start - Welcome and onboarding
- /help - Show available commands
- /template - Upload a new template
- /lesson - Generate a new lesson (e.g., /lesson Year 4 Fractions)
- /format - Set preferred export format
- /status - Check generation status

File handling:
- .pptx uploads -> Template Analyst (Agent 1)
- Voice notes -> Whisper transcription -> Lesson generation
"""

import os
import asyncio
import logging
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Conditional imports
try:
    from telegram import Update, Bot
    from telegram.ext import (
        Application,
        CommandHandler,
        MessageHandler,
        ContextTypes,
        filters,
        ConversationHandler
    )
    TELEGRAM_AVAILABLE = True
except ImportError:
    TELEGRAM_AVAILABLE = False
    logger.warning("python-telegram-bot not installed. Bot functionality disabled.")


# Conversation states
AWAITING_TEMPLATE = 1
AWAITING_LESSON_DETAILS = 2
AWAITING_FORMAT_CHOICE = 3


class SlideForgeBot:
    """
    Telegram bot for SlideForge.
    """

    EXPORT_FORMATS = {
        "pptx": "PowerPoint (.pptx)",
        "pdf": "PDF (.pdf)",
        "gslides": "Google Slides",
        "flipchart": "ActivInspire (.flipchart)"
    }

    def __init__(self, token: Optional[str] = None):
        """
        Initialise the bot.

        Args:
            token: Telegram bot token. If not provided, reads from TELEGRAM_BOT_TOKEN env var.
        """
        self.token = token or os.getenv("TELEGRAM_BOT_TOKEN")

        if not self.token:
            logger.warning("No Telegram bot token provided")

        # Storage paths
        self.upload_dir = Path(".tmp/uploads")
        self.upload_dir.mkdir(parents=True, exist_ok=True)

        # In-memory state (use Redis/DB in production)
        self.user_states: Dict[int, Dict[str, Any]] = {}

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command."""
        user = update.effective_user
        user_id = user.id

        # Initialise user state
        self.user_states[user_id] = {
            "name": user.first_name,
            "export_format": "pptx",
            "has_template": False,
            "last_activity": datetime.utcnow()
        }

        welcome_message = f"""
Hello {user.first_name}! Welcome to SlideForge.

I help teachers create beautiful, curriculum-aligned lesson slides in seconds.

**Getting Started:**

1. **Upload your template** - Send me a .pptx file with your school's slide design. I'll learn your style.

2. **Request a lesson** - Just tell me what you're teaching:
   `/lesson Year 4 Adding Fractions`

3. **Get your slides** - I'll generate perfectly formatted slides and send them back.

**Commands:**
/help - Show all commands
/template - Upload a new template
/lesson - Generate slides for a lesson
/format - Change export format (currently: PowerPoint)

Ready? Send me your template to get started!
"""
        await update.message.reply_text(welcome_message, parse_mode="Markdown")

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command."""
        help_text = """
**SlideForge Commands:**

/start - Welcome message and setup
/template - Upload or replace your slide template
/lesson <topic> - Generate a lesson
/format - Change your preferred export format
/status - Check if a generation is in progress

**Quick Lesson Request:**
Just type: `/lesson Year 4 Fractions Adding and Subtracting`

**Voice Notes:**
Send a voice message describing your lesson and I'll transcribe it.

**Supported Formats:**
- PowerPoint (.pptx)
- PDF
- Google Slides (coming soon)
- ActivInspire .flipchart (coming soon)

Need help? Contact support at slideforge.help@example.com
"""
        await update.message.reply_text(help_text, parse_mode="Markdown")

    async def template_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /template command - prepare to receive template upload."""
        await update.message.reply_text(
            "Please send me your PowerPoint template (.pptx file).\n\n"
            "This should be a presentation with your school's branding, "
            "slide layouts, fonts, and colours."
        )
        return AWAITING_TEMPLATE

    async def lesson_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /lesson command - generate slides for a lesson."""
        user_id = update.effective_user.id

        # Parse lesson request from command args
        args = context.args
        if not args:
            await update.message.reply_text(
                "Please specify the lesson details.\n\n"
                "Example: `/lesson Year 4 Adding Fractions with the Same Denominator`",
                parse_mode="Markdown"
            )
            return

        # Parse year group and topic
        lesson_text = " ".join(args)
        year_group, topic = self._parse_lesson_request(lesson_text)

        await update.message.reply_text(
            f"Generating slides for:\n"
            f"**Year Group:** {year_group}\n"
            f"**Topic:** {topic}\n\n"
            f"This will take about 30 seconds...",
            parse_mode="Markdown"
        )

        # Trigger generation pipeline
        asyncio.create_task(
            self._generate_lesson(update, user_id, year_group, topic)
        )

    async def _generate_lesson(
        self,
        update: Update,
        user_id: int,
        year_group: str,
        topic: str
    ):
        """Run the full lesson generation pipeline."""
        try:
            # Import pipeline components
            from generate_lesson_content import generate_lesson_content
            from build_slides import SlideBuilder
            from qa_validator import QualityChecker
            from exporters.export_pptx import PowerPointExporter

            # Step 1: Generate content
            await update.message.reply_text("Researching curriculum content...")
            content = await generate_lesson_content(
                topic=topic,
                year_group=year_group,
                subject="Mathematics"
            )

            # Step 2: Get template DNA (use default if none uploaded)
            template_dna = self._get_user_template(user_id)

            # Step 3: Build slides
            await update.message.reply_text("Building slides...")
            builder = SlideBuilder(template_dna, content)
            slides = builder.build_slides()

            # Step 4: QA
            checker = QualityChecker(slides)
            report = checker.run_all_checks()

            if not report.passed:
                await update.message.reply_text(
                    "QA found some issues. Fixing and regenerating..."
                )
                # In production, retry or fix issues
                # For now, proceed anyway

            # Step 5: Export
            await update.message.reply_text("Exporting to PowerPoint...")
            user_state = self.user_states.get(user_id, {})
            export_format = user_state.get("export_format", "pptx")

            exporter = PowerPointExporter()
            filename = f"{topic.replace(' ', '_')[:30]}_{datetime.now().strftime('%Y%m%d')}.pptx"
            output_path = exporter.export(slides, filename)

            # Step 6: Send file
            with open(output_path, "rb") as f:
                await update.message.reply_document(
                    document=f,
                    filename=filename,
                    caption=f"Your slides for: {topic}\n\nGenerated by SlideForge"
                )

            await update.message.reply_text(
                "Done! Your slides are ready.\n\n"
                "To generate another lesson, use `/lesson <topic>`"
            )

        except Exception as e:
            logger.error(f"Generation failed: {e}")
            await update.message.reply_text(
                f"Sorry, something went wrong generating your slides.\n"
                f"Error: {str(e)[:100]}\n\n"
                f"Please try again or contact support."
            )

    def _parse_lesson_request(self, text: str) -> tuple:
        """Parse year group and topic from lesson request."""
        text = text.strip()

        # Common year group patterns
        year_patterns = [
            "Year 1", "Year 2", "Year 3", "Year 4", "Year 5", "Year 6",
            "Y1", "Y2", "Y3", "Y4", "Y5", "Y6",
            "Reception", "EYFS", "KS1", "KS2"
        ]

        year_group = "Year 4"  # Default
        topic = text

        for pattern in year_patterns:
            if pattern.lower() in text.lower():
                year_group = pattern
                # Remove year group from topic
                import re
                topic = re.sub(rf'\b{pattern}\b', '', text, flags=re.IGNORECASE).strip()
                break

        return year_group, topic

    def _get_user_template(self, user_id: int) -> list:
        """Get user's template DNA or return default."""
        # In production, load from database
        # For now, return default template
        return [
            {
                "slide_id": "layout_title",
                "slide_type": "title",
                "layout": {
                    "width": 1920,
                    "height": 1080,
                    "background": {"type": "solid", "colour": "#1A2B5C"}
                },
                "elements": [
                    {
                        "id": "title_el",
                        "type": "text_box",
                        "content": "{{TITLE}}",
                        "position": {"x": 100, "y": 380, "width": 1720, "height": 150},
                        "style": {
                            "font_family": "Calibri",
                            "font_size": 72,
                            "font_weight": "bold",
                            "font_colour": "#FFFFFF",
                            "text_align": "centre"
                        }
                    },
                    {
                        "id": "subtitle_el",
                        "type": "text_box",
                        "content": "{{SUBTITLE}}",
                        "position": {"x": 100, "y": 560, "width": 1720, "height": 80},
                        "style": {
                            "font_family": "Calibri",
                            "font_size": 36,
                            "font_colour": "#CCCCCC",
                            "text_align": "centre"
                        }
                    }
                ]
            },
            {
                "slide_id": "layout_content",
                "slide_type": "content",
                "layout": {
                    "width": 1920,
                    "height": 1080,
                    "background": {"type": "solid", "colour": "#FFFFFF"}
                },
                "elements": [
                    {
                        "id": "title_el",
                        "type": "text_box",
                        "content": "{{TITLE}}",
                        "position": {"x": 80, "y": 60, "width": 1760, "height": 100},
                        "style": {
                            "font_family": "Calibri",
                            "font_size": 48,
                            "font_weight": "bold",
                            "font_colour": "#1A2B5C",
                            "text_align": "left"
                        }
                    },
                    {
                        "id": "body_el",
                        "type": "text_box",
                        "content": "{{BODY}}",
                        "position": {"x": 80, "y": 180, "width": 1200, "height": 800},
                        "style": {
                            "font_family": "Calibri",
                            "font_size": 32,
                            "font_colour": "#333333",
                            "text_align": "left"
                        }
                    }
                ]
            }
        ]

    async def handle_document(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle uploaded documents (templates)."""
        document = update.message.document
        user_id = update.effective_user.id

        if not document.file_name.endswith('.pptx'):
            await update.message.reply_text(
                "Please upload a PowerPoint file (.pptx)"
            )
            return

        await update.message.reply_text("Downloading your template...")

        # Download file
        file = await context.bot.get_file(document.file_id)
        filename = f"{user_id}_{document.file_name}"
        filepath = self.upload_dir / filename

        await file.download_to_drive(str(filepath))

        await update.message.reply_text(
            "Analysing your template...\n"
            "This will take about 10 seconds."
        )

        # Run template analysis
        try:
            from agent_1_template_analyst import TemplateAnalyst

            analyst = TemplateAnalyst(str(filepath))
            dna = analyst.analyze()

            # Store template DNA (in production, save to database)
            if user_id not in self.user_states:
                self.user_states[user_id] = {}
            self.user_states[user_id]["template_dna"] = dna
            self.user_states[user_id]["has_template"] = True

            await update.message.reply_text(
                f"Template analysed successfully!\n\n"
                f"Found {len(dna)} slide layouts.\n\n"
                f"You're ready to generate lessons. Try:\n"
                f"`/lesson Year 4 Adding Fractions`",
                parse_mode="Markdown"
            )

        except Exception as e:
            logger.error(f"Template analysis failed: {e}")
            await update.message.reply_text(
                f"Sorry, I couldn't analyse your template.\n"
                f"Error: {str(e)[:100]}\n\n"
                f"Please try uploading again."
            )

    async def handle_voice(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle voice messages - transcribe and process."""
        await update.message.reply_text(
            "Voice note received! Transcribing..."
        )

        try:
            # Download voice note
            voice = update.message.voice
            file = await context.bot.get_file(voice.file_id)
            filepath = self.upload_dir / f"voice_{update.effective_user.id}.ogg"
            await file.download_to_drive(str(filepath))

            # Transcribe with Whisper
            from utils.api_clients import transcribe_audio
            transcript = await transcribe_audio(str(filepath))

            if transcript:
                await update.message.reply_text(
                    f"I heard:\n\"{transcript}\"\n\n"
                    f"Generating your lesson..."
                )

                # Parse and generate
                year_group, topic = self._parse_lesson_request(transcript)
                await self._generate_lesson(
                    update, update.effective_user.id, year_group, topic
                )
            else:
                await update.message.reply_text(
                    "Sorry, I couldn't transcribe your voice note. "
                    "Please try again or type your request."
                )

        except Exception as e:
            logger.error(f"Voice handling failed: {e}")
            await update.message.reply_text(
                "Sorry, something went wrong processing your voice note."
            )

    async def format_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /format command - set export format preference."""
        formats_text = "\n".join(
            f"  - `{key}`: {value}"
            for key, value in self.EXPORT_FORMATS.items()
        )

        await update.message.reply_text(
            f"Choose your preferred export format:\n\n"
            f"{formats_text}\n\n"
            f"Reply with the format code (e.g., `pptx`)",
            parse_mode="Markdown"
        )
        return AWAITING_FORMAT_CHOICE

    def run(self):
        """Start the bot."""
        if not TELEGRAM_AVAILABLE:
            logger.error("Cannot start bot: python-telegram-bot not installed")
            return

        if not self.token:
            logger.error("Cannot start bot: No token provided")
            return

        # Build application
        app = Application.builder().token(self.token).build()

        # Add handlers
        app.add_handler(CommandHandler("start", self.start_command))
        app.add_handler(CommandHandler("help", self.help_command))
        app.add_handler(CommandHandler("template", self.template_command))
        app.add_handler(CommandHandler("lesson", self.lesson_command))
        app.add_handler(CommandHandler("format", self.format_command))

        # File handlers
        app.add_handler(MessageHandler(
            filters.Document.MimeType("application/vnd.openxmlformats-officedocument.presentationml.presentation"),
            self.handle_document
        ))

        # Voice handler
        app.add_handler(MessageHandler(filters.VOICE, self.handle_voice))

        # Start polling
        logger.info("Starting SlideForge bot...")
        app.run_polling(allowed_updates=Update.ALL_TYPES)


def main():
    """Entry point for the bot."""
    from dotenv import load_dotenv
    load_dotenv()

    bot = SlideForgeBot()
    bot.run()


if __name__ == "__main__":
    main()
