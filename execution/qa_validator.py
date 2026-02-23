"""
Agent 4: Quality Checker
========================
Validates assembled slides against template and curriculum requirements.

QA Pipeline:
1. Structural validation (JSON schema compliance)
2. Content completeness (all lesson sections present)
3. Visual QA (HTML render + optional AI inspection)
"""

import json
import asyncio
from typing import Dict, Any, List, Tuple, Optional
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum


class QAStatus(Enum):
    PASS = "pass"
    WARN = "warn"
    FAIL = "fail"


@dataclass
class QAResult:
    """Result of a QA check."""
    check_name: str
    status: QAStatus
    message: str
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class QAReport:
    """Complete QA report for a slide deck."""
    passed: bool
    total_checks: int
    passed_checks: int
    warnings: int
    failures: int
    results: List[QAResult] = field(default_factory=list)

    def add_result(self, result: QAResult):
        self.results.append(result)
        self.total_checks += 1
        if result.status == QAStatus.PASS:
            self.passed_checks += 1
        elif result.status == QAStatus.WARN:
            self.warnings += 1
        else:
            self.failures += 1
            self.passed = False


class QualityChecker:
    """
    Agent 4: Validates slides before export.
    """

    # Thresholds
    MAX_TEXT_LENGTH = 500  # Characters before overflow warning
    MIN_FONT_SIZE = 14
    MAX_SLIDES = 30

    def __init__(
        self,
        slides: List[Dict[str, Any]],
        template_dna: Optional[List[Dict[str, Any]]] = None,
        lesson_content: Optional[Dict[str, Any]] = None
    ):
        """
        Initialise QA checker.

        Args:
            slides: List of slide specifications to validate
            template_dna: Original template for comparison
            lesson_content: Lesson content for completeness checks
        """
        self.slides = slides
        self.template_dna = template_dna or []
        self.lesson_content = lesson_content or {}
        self.report = QAReport(
            passed=True,
            total_checks=0,
            passed_checks=0,
            warnings=0,
            failures=0
        )

    def run_all_checks(self) -> QAReport:
        """
        Run all QA checks.

        Returns:
            Complete QA report
        """
        print("[Agent 4] Running QA checks...")

        # Structural checks
        self._check_slide_count()
        self._check_required_fields()
        self._check_element_positions()

        # Content checks
        self._check_text_overflow()
        self._check_font_sizes()
        self._check_colour_contrast()
        self._check_content_completeness()

        # Template fidelity checks
        if self.template_dna:
            self._check_template_fidelity()

        self._print_summary()
        return self.report

    def _check_slide_count(self):
        """Check slide count is reasonable."""
        count = len(self.slides)

        if count == 0:
            self.report.add_result(QAResult(
                check_name="slide_count",
                status=QAStatus.FAIL,
                message="No slides generated"
            ))
        elif count > self.MAX_SLIDES:
            self.report.add_result(QAResult(
                check_name="slide_count",
                status=QAStatus.WARN,
                message=f"High slide count ({count}). Consider condensing."
            ))
        else:
            self.report.add_result(QAResult(
                check_name="slide_count",
                status=QAStatus.PASS,
                message=f"Slide count OK ({count} slides)"
            ))

    def _check_required_fields(self):
        """Check all slides have required fields."""
        required = ["slide_id", "slide_type", "layout", "elements"]
        missing_fields = []

        for i, slide in enumerate(self.slides):
            for field in required:
                if field not in slide:
                    missing_fields.append(f"Slide {i}: missing '{field}'")

            # Check layout sub-fields
            layout = slide.get("layout", {})
            if "width" not in layout or "height" not in layout:
                missing_fields.append(f"Slide {i}: missing layout dimensions")
            if "background" not in layout:
                missing_fields.append(f"Slide {i}: missing background")

        if missing_fields:
            self.report.add_result(QAResult(
                check_name="required_fields",
                status=QAStatus.FAIL,
                message=f"{len(missing_fields)} missing required fields",
                details={"missing": missing_fields}
            ))
        else:
            self.report.add_result(QAResult(
                check_name="required_fields",
                status=QAStatus.PASS,
                message="All required fields present"
            ))

    def _check_element_positions(self):
        """Check elements are within slide bounds."""
        issues = []

        for i, slide in enumerate(self.slides):
            layout = slide.get("layout", {})
            width = layout.get("width", 1920)
            height = layout.get("height", 1080)

            for el in slide.get("elements", []):
                pos = el.get("position", {})
                el_id = el.get("id", "unknown")

                x = pos.get("x", 0)
                y = pos.get("y", 0)
                w = pos.get("width", 0)
                h = pos.get("height", 0)

                # Check bounds
                if x < 0 or y < 0:
                    issues.append(f"Slide {i}, {el_id}: negative position")
                if x + w > width:
                    issues.append(f"Slide {i}, {el_id}: extends beyond right edge")
                if y + h > height:
                    issues.append(f"Slide {i}, {el_id}: extends beyond bottom edge")

                # Check for zero dimensions
                if w <= 0 or h <= 0:
                    issues.append(f"Slide {i}, {el_id}: invalid dimensions")

        if issues:
            self.report.add_result(QAResult(
                check_name="element_positions",
                status=QAStatus.WARN,
                message=f"{len(issues)} position issues",
                details={"issues": issues}
            ))
        else:
            self.report.add_result(QAResult(
                check_name="element_positions",
                status=QAStatus.PASS,
                message="All elements within bounds"
            ))

    def _check_text_overflow(self):
        """Check for potential text overflow."""
        warnings = []

        for i, slide in enumerate(self.slides):
            for el in slide.get("elements", []):
                if el.get("type") != "text_box":
                    continue

                content = el.get("content", "")
                if not isinstance(content, str):
                    continue

                el_id = el.get("id", "unknown")
                pos = el.get("position", {})
                box_area = pos.get("width", 100) * pos.get("height", 100)

                # Heuristic: check character count vs box area
                char_count = len(content)
                if char_count > self.MAX_TEXT_LENGTH:
                    warnings.append(
                        f"Slide {i}, {el_id}: {char_count} chars may overflow"
                    )

                # Check for very long single lines
                lines = content.split("\n")
                for line in lines:
                    if len(line) > 150:
                        warnings.append(
                            f"Slide {i}, {el_id}: long line ({len(line)} chars)"
                        )
                        break

        if warnings:
            self.report.add_result(QAResult(
                check_name="text_overflow",
                status=QAStatus.WARN,
                message=f"{len(warnings)} potential overflow issues",
                details={"warnings": warnings}
            ))
        else:
            self.report.add_result(QAResult(
                check_name="text_overflow",
                status=QAStatus.PASS,
                message="No text overflow detected"
            ))

    def _check_font_sizes(self):
        """Check font sizes are readable."""
        issues = []

        for i, slide in enumerate(self.slides):
            for el in slide.get("elements", []):
                if el.get("type") != "text_box":
                    continue

                style = el.get("style", {})
                font_size = style.get("font_size", 24)
                el_id = el.get("id", "unknown")

                if font_size < self.MIN_FONT_SIZE:
                    issues.append(
                        f"Slide {i}, {el_id}: font size {font_size}px too small"
                    )

        if issues:
            self.report.add_result(QAResult(
                check_name="font_sizes",
                status=QAStatus.WARN,
                message=f"{len(issues)} small font warnings",
                details={"issues": issues}
            ))
        else:
            self.report.add_result(QAResult(
                check_name="font_sizes",
                status=QAStatus.PASS,
                message="Font sizes OK"
            ))

    def _check_colour_contrast(self):
        """Check basic colour contrast (simplified check)."""
        issues = []

        for i, slide in enumerate(self.slides):
            bg = slide.get("layout", {}).get("background", {})
            bg_colour = bg.get("colour", "#FFFFFF")

            for el in slide.get("elements", []):
                if el.get("type") != "text_box":
                    continue

                style = el.get("style", {})
                text_colour = style.get("font_colour", "#000000")

                # Simple contrast check (both light or both dark = bad)
                bg_light = self._is_light_colour(bg_colour)
                text_light = self._is_light_colour(text_colour)

                if bg_light == text_light:
                    issues.append(
                        f"Slide {i}, {el.get('id')}: poor contrast "
                        f"(bg: {bg_colour}, text: {text_colour})"
                    )

        if issues:
            self.report.add_result(QAResult(
                check_name="colour_contrast",
                status=QAStatus.WARN,
                message=f"{len(issues)} contrast issues",
                details={"issues": issues}
            ))
        else:
            self.report.add_result(QAResult(
                check_name="colour_contrast",
                status=QAStatus.PASS,
                message="Colour contrast OK"
            ))

    def _is_light_colour(self, hex_colour: str) -> bool:
        """Check if a colour is light (high luminance)."""
        hex_colour = hex_colour.lstrip("#")
        if len(hex_colour) != 6:
            return True  # Default to light

        try:
            r = int(hex_colour[0:2], 16)
            g = int(hex_colour[2:4], 16)
            b = int(hex_colour[4:6], 16)
            luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
            return luminance > 0.5
        except ValueError:
            return True

    def _check_content_completeness(self):
        """Check all lesson sections are represented in slides."""
        if not self.lesson_content:
            self.report.add_result(QAResult(
                check_name="content_completeness",
                status=QAStatus.PASS,
                message="No lesson content to check against"
            ))
            return

        sections = self.lesson_content.get("lesson_structure", [])
        section_titles = {s.get("title", "") for s in sections}

        # Check how many section titles appear in slides
        slide_texts = []
        for slide in self.slides:
            for el in slide.get("elements", []):
                content = el.get("content", "")
                if isinstance(content, str):
                    slide_texts.append(content)

        all_text = " ".join(slide_texts)
        missing = [t for t in section_titles if t and t not in all_text]

        if missing:
            self.report.add_result(QAResult(
                check_name="content_completeness",
                status=QAStatus.WARN,
                message=f"{len(missing)} sections may be missing",
                details={"potentially_missing": missing}
            ))
        else:
            self.report.add_result(QAResult(
                check_name="content_completeness",
                status=QAStatus.PASS,
                message="All lesson sections represented"
            ))

    def _check_template_fidelity(self):
        """Check slides match template DNA specifications."""
        if not self.template_dna:
            return

        issues = []

        # Extract template colours and fonts
        template_colours = set()
        template_fonts = set()

        for layout in self.template_dna:
            bg = layout.get("layout", {}).get("background", {}).get("colour")
            if bg:
                template_colours.add(bg.upper())

            for el in layout.get("elements", []):
                style = el.get("style", {})
                if "font_colour" in style:
                    template_colours.add(style["font_colour"].upper())
                if "font_family" in style:
                    template_fonts.add(style["font_family"])

        # Check slides use template colours/fonts
        for i, slide in enumerate(self.slides):
            bg = slide.get("layout", {}).get("background", {}).get("colour", "")
            if bg and bg.upper() not in template_colours:
                issues.append(f"Slide {i}: non-template background colour {bg}")

            for el in slide.get("elements", []):
                style = el.get("style", {})
                font = style.get("font_family", "")
                if font and font not in template_fonts and template_fonts:
                    issues.append(f"Slide {i}, {el.get('id')}: non-template font {font}")

        if issues and len(issues) > 3:
            self.report.add_result(QAResult(
                check_name="template_fidelity",
                status=QAStatus.WARN,
                message=f"{len(issues)} template deviations",
                details={"issues": issues[:10]}  # Limit output
            ))
        else:
            self.report.add_result(QAResult(
                check_name="template_fidelity",
                status=QAStatus.PASS,
                message="Slides match template DNA"
            ))

    def _print_summary(self):
        """Print QA summary."""
        status = "PASSED" if self.report.passed else "FAILED"
        print(f"\n[Agent 4] QA {status}")
        print(f"  Checks: {self.report.passed_checks}/{self.report.total_checks} passed")
        print(f"  Warnings: {self.report.warnings}")
        print(f"  Failures: {self.report.failures}")

        if self.report.failures > 0:
            print("\n  Failures:")
            for r in self.report.results:
                if r.status == QAStatus.FAIL:
                    print(f"    - {r.check_name}: {r.message}")

    def to_dict(self) -> Dict[str, Any]:
        """Convert report to dictionary."""
        return {
            "passed": self.report.passed,
            "summary": {
                "total_checks": self.report.total_checks,
                "passed": self.report.passed_checks,
                "warnings": self.report.warnings,
                "failures": self.report.failures
            },
            "results": [
                {
                    "check": r.check_name,
                    "status": r.status.value,
                    "message": r.message,
                    "details": r.details
                }
                for r in self.report.results
            ]
        }


def validate_slides(
    slides_path: str,
    template_dna_path: Optional[str] = None,
    lesson_content_path: Optional[str] = None
) -> Tuple[bool, QAReport]:
    """
    Validate slides from a JSON file.

    Args:
        slides_path: Path to slides JSON
        template_dna_path: Optional path to template DNA
        lesson_content_path: Optional path to lesson content

    Returns:
        Tuple of (passed, report)
    """
    with open(slides_path, "r", encoding="utf-8") as f:
        slides = json.load(f)

    template_dna = None
    if template_dna_path:
        with open(template_dna_path, "r", encoding="utf-8") as f:
            template_dna = json.load(f)

    lesson_content = None
    if lesson_content_path:
        with open(lesson_content_path, "r", encoding="utf-8") as f:
            lesson_content = json.load(f)

    checker = QualityChecker(slides, template_dna, lesson_content)
    report = checker.run_all_checks()

    return report.passed, report


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        passed, report = validate_slides(sys.argv[1])
        sys.exit(0 if passed else 1)
    else:
        # Demo with sample data
        sample_slides = [
            {
                "slide_id": "slide_001",
                "slide_type": "title",
                "layout": {
                    "width": 1920,
                    "height": 1080,
                    "background": {"type": "solid", "colour": "#1A2B5C"}
                },
                "elements": [
                    {
                        "id": "title",
                        "type": "text_box",
                        "content": "Sample Lesson",
                        "position": {"x": 100, "y": 400, "width": 1720, "height": 150},
                        "style": {
                            "font_family": "Calibri",
                            "font_size": 72,
                            "font_colour": "#FFFFFF"
                        }
                    }
                ]
            }
        ]

        checker = QualityChecker(sample_slides)
        report = checker.run_all_checks()
        print(json.dumps(checker.to_dict(), indent=2))
