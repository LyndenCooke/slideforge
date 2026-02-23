"""
SlideForge Orchestrator
=======================
Agent 5: Manages the entire end-to-end pipeline.

Flow:
1. Template DNA lookup (or generation) -> [JSON Blueprint]
2. Curriculum Research -> [Raw Content]
3. Slide Assembly -> [Final JSON Spec]
4. QA Verification -> [Pass/Fail]
5. Native Export -> [File Delivery]
"""

import json
import asyncio
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass
from enum import Enum
import sys

# Add paths for imports
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / "exporters"))


class PipelineStage(Enum):
    TEMPLATE_ANALYSIS = "template_analysis"
    CONTENT_GENERATION = "content_generation"
    SLIDE_ASSEMBLY = "slide_assembly"
    QUALITY_CHECK = "quality_check"
    EXPORT = "export"
    COMPLETE = "complete"
    FAILED = "failed"


@dataclass
class PipelineResult:
    """Result of a pipeline run."""
    success: bool
    stage_reached: PipelineStage
    output_file: Optional[Path] = None
    slides_count: int = 0
    qa_passed: bool = False
    errors: List[str] = None
    duration_seconds: float = 0

    def __post_init__(self):
        if self.errors is None:
            self.errors = []


class SlideForgeOrchestrator:
    """
    Coordinates all agents in the SlideForge pipeline.
    """

    MAX_RETRY_LOOPS = 2

    def __init__(
        self,
        output_dir: str = ".tmp",
        storage_backend: str = "sqlite"
    ):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.storage_backend = storage_backend
        self.current_stage = PipelineStage.TEMPLATE_ANALYSIS
        self.template_path = None  # Store for high-fidelity export
        self.slide_builder = None  # Store builder for content map generation

    async def run_pipeline(
        self,
        teacher_id: str,
        topic: str,
        year_group: str,
        subject: str = "Mathematics",
        scheme_of_work: str = "White Rose Maths",
        framework: str = "i_do_we_do_you_do",
        template_path: Optional[str] = None,
        export_format: str = "pptx"
    ) -> PipelineResult:
        """
        Run the complete SlideForge pipeline.

        Args:
            teacher_id: Unique teacher identifier
            topic: Lesson topic
            year_group: Target year group
            subject: Subject area
            scheme_of_work: Curriculum scheme
            framework: Pedagogical framework
            template_path: Optional path to .pptx template
            export_format: Output format (pptx, pdf)

        Returns:
            PipelineResult with outcome and output file
        """
        start_time = datetime.utcnow()
        errors = []

        print("=" * 60)
        print("SlideForge Pipeline")
        print("=" * 60)
        print(f"Teacher: {teacher_id}")
        print(f"Topic: {topic}")
        print(f"Year Group: {year_group}")
        print(f"Format: {export_format}")
        print("=" * 60)

        try:
            # Stage 1: Template DNA
            print("\n[STAGE 1] Template DNA...")
            self.current_stage = PipelineStage.TEMPLATE_ANALYSIS
            # Store template path for high-fidelity export later
            if template_path and Path(template_path).exists():
                self.template_path = template_path
            template_dna = await self._get_template_dna(teacher_id, template_path)
            print(f"  -> {len(template_dna)} layouts available")

            # Stage 2: Content Generation
            print("\n[STAGE 2] Generating Curriculum Content...")
            self.current_stage = PipelineStage.CONTENT_GENERATION
            lesson_content = await self._generate_content(
                topic, year_group, subject, scheme_of_work, framework
            )
            print(f"  -> {len(lesson_content.get('lesson_structure', []))} sections generated")

            # Stage 3: Slide Assembly
            print("\n[STAGE 3] Assembling Slides...")
            self.current_stage = PipelineStage.SLIDE_ASSEMBLY
            slides = await self._build_slides(template_dna, lesson_content)
            print(f"  -> {len(slides)} slides assembled")

            # Stage 4: Quality Check
            print("\n[STAGE 4] Quality Assurance...")
            self.current_stage = PipelineStage.QUALITY_CHECK
            qa_passed, qa_report = await self._run_qa(
                slides, template_dna, lesson_content
            )

            # Log QA results
            if qa_passed:
                print(f"  -> QA passed: {qa_report.passed_checks}/{qa_report.total_checks} checks")
            else:
                print(f"  -> QA warnings: {len(qa_report.warnings)} warnings, {len(qa_report.failures)} failures")
                for failure in qa_report.failures:
                    print(f"     ! {failure.check_name}: {failure.message}")
                    errors.append(f"QA: {failure.message}")
                # Continue with warnings - don't block export for minor issues
                if qa_report.failures:
                    print("  -> Proceeding with warnings...")

            # Stage 5: Export
            print("\n[STAGE 5] Exporting...")
            self.current_stage = PipelineStage.EXPORT
            output_file = await self._export(
                slides, topic, teacher_id, export_format, self.template_path
            )

            # Complete
            self.current_stage = PipelineStage.COMPLETE
            duration = (datetime.utcnow() - start_time).total_seconds()

            print("\n" + "=" * 60)
            print(f"Pipeline Complete!")
            print(f"Output: {output_file}")
            print(f"Duration: {duration:.1f}s")
            print("=" * 60)

            return PipelineResult(
                success=True,
                stage_reached=PipelineStage.COMPLETE,
                output_file=output_file,
                slides_count=len(slides),
                qa_passed=qa_passed,
                errors=errors,
                duration_seconds=duration
            )

        except Exception as e:
            self.current_stage = PipelineStage.FAILED
            duration = (datetime.utcnow() - start_time).total_seconds()
            errors.append(str(e))

            print(f"\n[ERROR] Pipeline failed at {self.current_stage.value}: {e}")

            return PipelineResult(
                success=False,
                stage_reached=self.current_stage,
                errors=errors,
                duration_seconds=duration
            )

    async def _get_template_dna(
        self,
        teacher_id: str,
        template_path: Optional[str]
    ) -> List[Dict[str, Any]]:
        """Get or generate Template DNA."""
        # If template provided, analyse it
        if template_path and Path(template_path).exists():
            from agent_1_template_analyst import TemplateAnalyst
            analyst = TemplateAnalyst(template_path, str(self.output_dir / "template_assets"))
            layouts = analyst.analyze()

            # Store template metadata for later use
            self.template_metadata = analyst.get_template_metadata()
            print(f"  -> Template: {self.template_metadata['original_path']}")
            print(f"  -> Extracted {len(self.template_metadata['extracted_images'])} images")

            return layouts

        # Try to load from database
        # (In production, query database here)

        # Return default template
        return self._get_default_template_dna()

    def _get_default_template_dna(self) -> List[Dict[str, Any]]:
        """Return default template DNA."""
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
            },
            {
                "slide_id": "layout_two_column",
                "slide_type": "two_column",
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
                        "id": "left_col",
                        "type": "text_box",
                        "content": "{{BODY}}",
                        "position": {"x": 80, "y": 180, "width": 850, "height": 800},
                        "style": {
                            "font_family": "Calibri",
                            "font_size": 28,
                            "font_colour": "#333333",
                            "text_align": "left"
                        }
                    },
                    {
                        "id": "right_col",
                        "type": "text_box",
                        "content": "{{CONTENT}}",
                        "position": {"x": 990, "y": 180, "width": 850, "height": 800},
                        "style": {
                            "font_family": "Calibri",
                            "font_size": 28,
                            "font_colour": "#333333",
                            "text_align": "left"
                        }
                    }
                ]
            }
        ]

    async def _generate_content(
        self,
        topic: str,
        year_group: str,
        subject: str,
        scheme_of_work: str,
        framework: str
    ) -> Dict[str, Any]:
        """Generate curriculum content using Agent 2."""
        from generate_lesson_content import generate_lesson_content

        return await generate_lesson_content(
            topic=topic,
            year_group=year_group,
            subject=subject,
            scheme_of_work=scheme_of_work,
            framework=framework
        )

    async def _build_slides(
        self,
        template_dna: List[Dict[str, Any]],
        lesson_content: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Build slides using Agent 3."""
        from build_slides import SlideBuilder

        builder = SlideBuilder(
            template_dna,
            lesson_content,
            str(self.output_dir / "slides")
        )
        slides = builder.build_slides()

        # Save intermediate output
        builder.save_slides("assembled_slides.json")
        builder.save_manifest()

        # Store builder for clone-based export
        self.slide_builder = builder

        return slides

    async def _run_qa(
        self,
        slides: List[Dict[str, Any]],
        template_dna: List[Dict[str, Any]],
        lesson_content: Dict[str, Any]
    ) -> tuple:
        """Run QA checks using Agent 4."""
        from qa_validator import QualityChecker

        checker = QualityChecker(slides, template_dna, lesson_content)
        report = checker.run_all_checks()

        return report.passed, report

    async def _export(
        self,
        slides: List[Dict[str, Any]],
        topic: str,
        teacher_id: str,
        export_format: str,
        template_path: Optional[str] = None
    ) -> Path:
        """Export slides to final format.

        Args:
            slides: List of slide specifications
            topic: Lesson topic (used for filename)
            teacher_id: Teacher ID
            export_format: Output format (pptx, pdf)
            template_path: Original template file for high-fidelity replication
        """
        # Generate filename
        safe_topic = "".join(c if c.isalnum() or c == " " else "_" for c in topic)
        safe_topic = safe_topic[:40].strip().replace(" ", "_")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{safe_topic}_{timestamp}"

        export_path = self.output_dir / "exports"
        export_path.mkdir(parents=True, exist_ok=True)

        if export_format == "pptx":
            try:
                from exporters.export_pptx import PowerPointExporter
            except ImportError:
                # Fallback to direct import if module path differs
                from export_pptx import PowerPointExporter
            exporter = PowerPointExporter(str(export_path))

            # Use clone-based export for highest fidelity when template exists
            if template_path and self.slide_builder:
                exporter.set_template(template_path)
                # Get number of slides in template
                from pptx import Presentation
                template_prs = Presentation(template_path)
                num_template_slides = len(template_prs.slides)
                print(f"  -> Using clone-based export ({num_template_slides} template slides)")

                # Build content map from lesson content
                content_map = self.slide_builder.build_content_map(num_template_slides)
                return exporter.export_by_cloning(content_map, f"{filename}.pptx")
            elif template_path:
                # Fallback to layout-based export
                exporter.set_template(template_path)
                return exporter.export(slides, f"{filename}.pptx")
            else:
                return exporter.export(slides, f"{filename}.pptx")

        elif export_format == "pdf":
            try:
                from exporters.export_pdf import PDFExporter
            except ImportError:
                from export_pdf import PDFExporter
            exporter = PDFExporter(str(export_path))
            return await exporter.export(slides, f"{filename}.pdf")

        else:
            # Default to PPTX
            try:
                from exporters.export_pptx import PowerPointExporter
            except ImportError:
                from export_pptx import PowerPointExporter
            exporter = PowerPointExporter(str(export_path))
            if template_path:
                exporter.set_template(template_path)
            return exporter.export(slides, f"{filename}.pptx")


async def main():
    """Run a demo pipeline."""
    orchestrator = SlideForgeOrchestrator()

    result = await orchestrator.run_pipeline(
        teacher_id="demo_teacher",
        topic="Adding and Subtracting Fractions with the Same Denominator",
        year_group="Year 4",
        subject="Mathematics",
        scheme_of_work="White Rose Maths",
        framework="i_do_we_do_you_do",
        export_format="pptx"
    )

    print(f"\nResult: {'SUCCESS' if result.success else 'FAILED'}")
    print(f"Slides: {result.slides_count}")
    print(f"QA: {'PASSED' if result.qa_passed else 'FAILED'}")
    print(f"Output: {result.output_file}")
    print(f"Duration: {result.duration_seconds:.1f}s")

    if result.errors:
        print(f"Errors: {result.errors}")


if __name__ == "__main__":
    asyncio.run(main())
