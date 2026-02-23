"""
OpenCore Tools API
==================
Exposes SlideForge capabilities as callable tools for OpenCore.

Each tool follows a consistent pattern:
- Takes JSON input
- Returns JSON output with {success: bool, ...data or error}
- Can be called via HTTP API or directly imported

This is the "parameters environment" for OpenCore to operate within.
"""

import json
import asyncio
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, asdict
import sys

# Add paths
sys.path.insert(0, str(Path(__file__).parent))


# =============================================================================
# Tool Response Wrapper
# =============================================================================

@dataclass
class ToolResponse:
    """Standard response from any tool."""
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        if self.success:
            return {"success": True, **self.data}
        return {
            "success": False,
            "error": self.error
        }


def tool_error(code: str, message: str, recoverable: bool = True, suggestion: str = None) -> ToolResponse:
    """Create a standardised error response."""
    return ToolResponse(
        success=False,
        error={
            "code": code,
            "message": message,
            "recoverable": recoverable,
            "suggestion": suggestion
        }
    )


# =============================================================================
# Tool 1: Analyze Template
# =============================================================================

async def analyze_template(
    template_path: str,
    teacher_id: str,
    extract_images: bool = True
) -> ToolResponse:
    """
    Extract Template DNA from a PowerPoint file.

    Args:
        template_path: Path to .pptx file
        teacher_id: Teacher identifier for asset storage

    Returns:
        ToolResponse with layouts and metadata
    """
    try:
        from agent_1_template_analyst import TemplateAnalyst

        if not Path(template_path).exists():
            return tool_error(
                "TEMPLATE_NOT_FOUND",
                f"Template file not found: {template_path}",
                recoverable=False
            )

        # Create assets directory for this teacher
        assets_dir = Path(__file__).parent.parent / ".tmp" / teacher_id / "template_assets"

        analyst = TemplateAnalyst(
            template_path,
            str(assets_dir) if extract_images else None
        )
        layouts = analyst.analyze()
        metadata = analyst.get_template_metadata()

        return ToolResponse(
            success=True,
            data={
                "template_id": f"tpl_{teacher_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                "layouts": layouts,
                "metadata": metadata,
                "layout_count": len(layouts)
            }
        )

    except Exception as e:
        return tool_error(
            "TEMPLATE_ANALYSIS_FAILED",
            str(e),
            recoverable=False
        )


# =============================================================================
# Tool 2: Generate Lesson Content
# =============================================================================

async def generate_lesson_content(
    topic: str,
    year_group: str,
    subject: str = "Mathematics",
    scheme_of_work: str = "National Curriculum",
    framework: str = "i_do_we_do_you_do",
    additional_instructions: str = ""
) -> ToolResponse:
    """
    Generate curriculum-aligned lesson content.

    Args:
        topic: Lesson topic
        year_group: Target year group
        subject: Subject area
        scheme_of_work: Curriculum scheme
        framework: Pedagogical framework
        additional_instructions: Extra teacher notes

    Returns:
        ToolResponse with lesson content
    """
    try:
        from generate_lesson_content import CurriculumResearcher

        researcher = CurriculumResearcher(
            topic=topic,
            year_group=year_group,
            subject=subject,
            scheme_of_work=scheme_of_work,
            framework=framework,
            additional_instructions=additional_instructions
        )

        content = await researcher.research_and_generate()

        return ToolResponse(
            success=True,
            data={
                "lesson_content": content,
                "sections_count": len(content.get("lesson_structure", [])),
                "objectives_count": len(content.get("learning_objectives", []))
            }
        )

    except Exception as e:
        return tool_error(
            "CONTENT_GENERATION_FAILED",
            str(e),
            recoverable=True,
            suggestion="Try simplifying the topic or check API keys"
        )


# =============================================================================
# Tool 3: Build Slides
# =============================================================================

async def build_slides(
    template_dna: List[Dict[str, Any]],
    lesson_content: Dict[str, Any],
    output_dir: Optional[str] = None
) -> ToolResponse:
    """
    Assemble slides from template DNA and lesson content.

    Args:
        template_dna: Template layouts from analyze_template
        lesson_content: Content from generate_lesson_content
        output_dir: Optional directory for intermediate files

    Returns:
        ToolResponse with assembled slides
    """
    try:
        from build_slides import SlideBuilder

        if output_dir is None:
            output_dir = str(Path(__file__).parent.parent / ".tmp" / "slides")

        builder = SlideBuilder(template_dna, lesson_content, output_dir)
        slides = builder.build_slides()

        return ToolResponse(
            success=True,
            data={
                "slides": slides,
                "slides_count": len(slides),
                "builder_ref": id(builder),  # For clone export later
                "manifest": {
                    "total_slides": len(slides),
                    "generated_at": datetime.utcnow().isoformat() + "Z"
                }
            }
        )

    except Exception as e:
        return tool_error(
            "SLIDE_BUILD_FAILED",
            str(e),
            recoverable=True
        )


# =============================================================================
# Tool 4: Validate Slides
# =============================================================================

async def validate_slides(
    slides: List[Dict[str, Any]],
    template_dna: Optional[List[Dict[str, Any]]] = None,
    lesson_content: Optional[Dict[str, Any]] = None,
    strict_mode: bool = False
) -> ToolResponse:
    """
    Run QA checks on assembled slides.

    Args:
        slides: Assembled slides to validate
        template_dna: Original template for fidelity checks
        lesson_content: Lesson content for completeness checks
        strict_mode: If True, warnings become failures

    Returns:
        ToolResponse with QA report
    """
    try:
        from qa_validator import QualityChecker

        checker = QualityChecker(slides, template_dna, lesson_content)
        report = checker.run_all_checks()

        # In strict mode, fail on warnings
        passed = report.passed
        if strict_mode and report.warnings > 0:
            passed = False

        recommendation = "proceed" if passed else "review"
        if report.failures > 0:
            recommendation = "fix_required"

        return ToolResponse(
            success=True,
            data={
                "passed": passed,
                "summary": {
                    "total_checks": report.total_checks,
                    "passed": report.passed_checks,
                    "warnings": report.warnings,
                    "failures": report.failures
                },
                "results": [
                    {
                        "check": r.check_name,
                        "status": r.status.value,
                        "message": r.message,
                        "details": r.details
                    }
                    for r in report.results
                ],
                "recommendation": recommendation
            }
        )

    except Exception as e:
        return tool_error(
            "VALIDATION_FAILED",
            str(e),
            recoverable=True
        )


# =============================================================================
# Tool 5: Export Presentation
# =============================================================================

async def export_presentation(
    slides: List[Dict[str, Any]],
    format: str = "pptx",
    template_path: Optional[str] = None,
    filename: Optional[str] = None,
    output_dir: Optional[str] = None
) -> ToolResponse:
    """
    Export slides to final format.

    Args:
        slides: Assembled slides
        format: Output format (pptx, pdf)
        template_path: Original template for high-fidelity export
        filename: Output filename (auto-generated if not provided)
        output_dir: Output directory

    Returns:
        ToolResponse with output file path
    """
    try:
        if output_dir is None:
            output_dir = str(Path(__file__).parent.parent / ".tmp" / "exports")

        Path(output_dir).mkdir(parents=True, exist_ok=True)

        # Generate filename if not provided
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"slides_{timestamp}"

        if format == "pptx":
            try:
                from exporters.export_pptx import PowerPointExporter
            except ImportError:
                from export_pptx import PowerPointExporter

            exporter = PowerPointExporter(output_dir)

            if template_path and Path(template_path).exists():
                exporter.set_template(template_path)

            output_file = exporter.export(slides, f"{filename}.pptx")
            method = "clone_based" if template_path else "generated"

        elif format == "pdf":
            try:
                from exporters.export_pdf import PDFExporter
            except ImportError:
                from export_pdf import PDFExporter

            exporter = PDFExporter(output_dir)
            output_file = await exporter.export(slides, f"{filename}.pdf")
            method = "generated"

        else:
            return tool_error(
                "INVALID_FORMAT",
                f"Unsupported format: {format}",
                recoverable=True,
                suggestion="Use 'pptx' or 'pdf'"
            )

        return ToolResponse(
            success=True,
            data={
                "output_file": str(output_file),
                "format": format,
                "file_size_bytes": output_file.stat().st_size,
                "slides_count": len(slides),
                "method": method
            }
        )

    except Exception as e:
        return tool_error(
            "EXPORT_FAILED",
            str(e),
            recoverable=True
        )


# =============================================================================
# Tool 6: Send File (Telegram)
# =============================================================================

async def send_file(
    teacher_id: str,
    file_path: str,
    caption: str = ""
) -> ToolResponse:
    """
    Send a file to teacher via Telegram.

    Args:
        teacher_id: Telegram chat ID
        file_path: Path to file to send
        caption: Optional caption

    Returns:
        ToolResponse with message ID
    """
    import os
    import httpx

    bot_token = os.getenv("OPENCLAW_BOT_TOKEN")
    if not bot_token:
        return tool_error(
            "BOT_TOKEN_MISSING",
            "OPENCLAW_BOT_TOKEN not set",
            recoverable=False,
            suggestion="Set OPENCLAW_BOT_TOKEN environment variable"
        )

    if not Path(file_path).exists():
        return tool_error(
            "FILE_NOT_FOUND",
            f"File not found: {file_path}",
            recoverable=False
        )

    try:
        url = f"https://api.telegram.org/bot{bot_token}/sendDocument"

        async with httpx.AsyncClient() as client:
            with open(file_path, 'rb') as f:
                files = {'document': (Path(file_path).name, f)}
                data = {'chat_id': teacher_id, 'caption': caption}
                response = await client.post(url, files=files, data=data, timeout=60)

            if response.status_code == 200:
                result = response.json()
                return ToolResponse(
                    success=True,
                    data={
                        "message_id": result.get("result", {}).get("message_id"),
                        "file_id": result.get("result", {}).get("document", {}).get("file_id")
                    }
                )
            else:
                return tool_error(
                    "TELEGRAM_API_ERROR",
                    f"Telegram API returned {response.status_code}: {response.text}",
                    recoverable=True
                )

    except Exception as e:
        return tool_error(
            "NETWORK_ERROR",
            str(e),
            recoverable=True
        )


# =============================================================================
# Tool 7: Send Message (Telegram)
# =============================================================================

async def send_message(
    teacher_id: str,
    text: str,
    parse_mode: str = "Markdown"
) -> ToolResponse:
    """
    Send a text message to teacher via Telegram.

    Args:
        teacher_id: Telegram chat ID
        text: Message text
        parse_mode: Markdown or HTML

    Returns:
        ToolResponse with message ID
    """
    import os
    import httpx

    bot_token = os.getenv("OPENCLAW_BOT_TOKEN")
    if not bot_token:
        return tool_error(
            "BOT_TOKEN_MISSING",
            "OPENCLAW_BOT_TOKEN not set",
            recoverable=False
        )

    try:
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"

        async with httpx.AsyncClient() as client:
            response = await client.post(url, json={
                'chat_id': teacher_id,
                'text': text,
                'parse_mode': parse_mode
            })

            if response.status_code == 200:
                result = response.json()
                return ToolResponse(
                    success=True,
                    data={
                        "message_id": result.get("result", {}).get("message_id")
                    }
                )
            else:
                return tool_error(
                    "TELEGRAM_API_ERROR",
                    f"Telegram API returned {response.status_code}",
                    recoverable=True
                )

    except Exception as e:
        return tool_error(
            "NETWORK_ERROR",
            str(e),
            recoverable=True
        )


# =============================================================================
# Tool 8: Parse Lesson Brief
# =============================================================================

async def parse_lesson_brief(
    text: str,
    voice_file_path: Optional[str] = None,
    teacher_id: Optional[str] = None
) -> ToolResponse:
    """
    Parse a lesson request from natural language.

    Args:
        text: Natural language request
        voice_file_path: Optional audio file to transcribe first
        teacher_id: For context lookup

    Returns:
        ToolResponse with parsed lesson parameters
    """
    try:
        from utils.api_clients import call_claude

        # If voice file provided, transcribe first
        if voice_file_path and Path(voice_file_path).exists():
            # TODO: Implement Whisper transcription
            # For now, assume text is provided
            pass

        prompt = f"""
        Parse this teacher's lesson request and extract structured parameters.

        Request: "{text}"

        Extract:
        - topic: The main lesson topic
        - year_group: Year group (e.g., "Year 4")
        - subject: Subject area (default: Mathematics)
        - scheme_of_work: Curriculum scheme mentioned (default: National Curriculum)
        - framework: Pedagogical framework if mentioned (default: i_do_we_do_you_do)
        - additional_instructions: Any extra requirements

        Return as JSON:
        {{
            "topic": "...",
            "year_group": "...",
            "subject": "...",
            "scheme_of_work": "...",
            "framework": "...",
            "additional_instructions": "..."
        }}

        Return ONLY the JSON, no other text.
        """

        result = await call_claude(prompt)

        if result:
            try:
                start = result.find("{")
                end = result.rfind("}") + 1
                if start >= 0 and end > start:
                    parsed = json.loads(result[start:end])

                    # Fill in defaults
                    parsed.setdefault("subject", "Mathematics")
                    parsed.setdefault("scheme_of_work", "National Curriculum")
                    parsed.setdefault("framework", "i_do_we_do_you_do")
                    parsed.setdefault("additional_instructions", "")

                    return ToolResponse(
                        success=True,
                        data={
                            "parsed": parsed,
                            "confidence": 0.9,
                            "original_text": text
                        }
                    )
            except json.JSONDecodeError:
                pass

        # Fallback: simple extraction
        return ToolResponse(
            success=True,
            data={
                "parsed": {
                    "topic": text,
                    "year_group": "Year 4",
                    "subject": "Mathematics",
                    "scheme_of_work": "National Curriculum",
                    "framework": "i_do_we_do_you_do",
                    "additional_instructions": ""
                },
                "confidence": 0.5,
                "original_text": text
            }
        )

    except Exception as e:
        return tool_error(
            "PARSE_FAILED",
            str(e),
            recoverable=True
        )


# =============================================================================
# Tool Registry (for OpenCore integration)
# =============================================================================

TOOL_REGISTRY = {
    "analyze_template": {
        "function": analyze_template,
        "description": "Extract Template DNA from a PowerPoint file",
        "parameters": {
            "template_path": {"type": "string", "required": True},
            "teacher_id": {"type": "string", "required": True},
            "extract_images": {"type": "boolean", "default": True}
        }
    },
    "generate_lesson_content": {
        "function": generate_lesson_content,
        "description": "Generate curriculum-aligned lesson content",
        "parameters": {
            "topic": {"type": "string", "required": True},
            "year_group": {"type": "string", "required": True},
            "subject": {"type": "string", "default": "Mathematics"},
            "scheme_of_work": {"type": "string", "default": "National Curriculum"},
            "framework": {"type": "string", "default": "i_do_we_do_you_do"},
            "additional_instructions": {"type": "string", "default": ""}
        }
    },
    "build_slides": {
        "function": build_slides,
        "description": "Assemble slides from template DNA and lesson content",
        "parameters": {
            "template_dna": {"type": "array", "required": True},
            "lesson_content": {"type": "object", "required": True},
            "output_dir": {"type": "string", "default": None}
        }
    },
    "validate_slides": {
        "function": validate_slides,
        "description": "Run QA checks on assembled slides",
        "parameters": {
            "slides": {"type": "array", "required": True},
            "template_dna": {"type": "array", "default": None},
            "lesson_content": {"type": "object", "default": None},
            "strict_mode": {"type": "boolean", "default": False}
        }
    },
    "export_presentation": {
        "function": export_presentation,
        "description": "Export slides to PPTX or PDF",
        "parameters": {
            "slides": {"type": "array", "required": True},
            "format": {"type": "string", "default": "pptx"},
            "template_path": {"type": "string", "default": None},
            "filename": {"type": "string", "default": None},
            "output_dir": {"type": "string", "default": None}
        }
    },
    "send_file": {
        "function": send_file,
        "description": "Send a file to teacher via Telegram",
        "parameters": {
            "teacher_id": {"type": "string", "required": True},
            "file_path": {"type": "string", "required": True},
            "caption": {"type": "string", "default": ""}
        }
    },
    "send_message": {
        "function": send_message,
        "description": "Send a text message to teacher via Telegram",
        "parameters": {
            "teacher_id": {"type": "string", "required": True},
            "text": {"type": "string", "required": True},
            "parse_mode": {"type": "string", "default": "Markdown"}
        }
    },
    "parse_lesson_brief": {
        "function": parse_lesson_brief,
        "description": "Parse a lesson request from natural language",
        "parameters": {
            "text": {"type": "string", "required": True},
            "voice_file_path": {"type": "string", "default": None},
            "teacher_id": {"type": "string", "default": None}
        }
    }
}


async def call_tool(tool_name: str, **kwargs) -> Dict[str, Any]:
    """
    Call a tool by name with parameters.

    This is the main entry point for OpenCore to call tools.

    Args:
        tool_name: Name of the tool to call
        **kwargs: Tool parameters

    Returns:
        Tool response as dictionary
    """
    if tool_name not in TOOL_REGISTRY:
        return {
            "success": False,
            "error": {
                "code": "UNKNOWN_TOOL",
                "message": f"Tool '{tool_name}' not found",
                "recoverable": False
            }
        }

    tool_info = TOOL_REGISTRY[tool_name]
    tool_fn = tool_info["function"]

    try:
        result = await tool_fn(**kwargs)
        return result.to_dict()
    except TypeError as e:
        return {
            "success": False,
            "error": {
                "code": "INVALID_PARAMETERS",
                "message": str(e),
                "recoverable": True
            }
        }


def get_tool_definitions() -> List[Dict[str, Any]]:
    """
    Get tool definitions in OpenAI function-calling format.

    Returns:
        List of tool definitions for AI model
    """
    definitions = []

    for name, info in TOOL_REGISTRY.items():
        properties = {}
        required = []

        for param_name, param_info in info["parameters"].items():
            properties[param_name] = {
                "type": param_info["type"],
                "description": param_name.replace("_", " ").title()
            }
            if param_info.get("required", False):
                required.append(param_name)

        definitions.append({
            "type": "function",
            "function": {
                "name": name,
                "description": info["description"],
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": required
                }
            }
        })

    return definitions


# =============================================================================
# Demo
# =============================================================================

if __name__ == "__main__":
    async def demo():
        print("OpenCore Tools Demo")
        print("=" * 50)

        # List available tools
        print("\nAvailable Tools:")
        for name, info in TOOL_REGISTRY.items():
            print(f"  - {name}: {info['description']}")

        # Demo: parse a lesson brief
        print("\n\nDemo: parse_lesson_brief")
        print("-" * 50)
        result = await call_tool(
            "parse_lesson_brief",
            text="Make slides for adding fractions year 4"
        )
        print(json.dumps(result, indent=2))

    asyncio.run(demo())
