"""
Agent 3: Slide Builder
======================
Assembles slides in the internal SlideForge format.
Clones Template DNA layouts, injects curriculum content, outputs Slide Specification JSONs.

This agent works entirely within the internal format - it never touches .pptx or any export format.
"""

import json
import copy
import re
from typing import Dict, Any, List, Optional
from pathlib import Path
from datetime import datetime
import uuid


class SlideBuilder:
    """
    Agent 3: Assembles slides by combining Template DNA with lesson content.
    """

    # Map lesson section types to slide types
    SECTION_TO_SLIDE_TYPE = {
        "title": "title",
        "hook": "content",
        "learning_objective": "content",
        "vocabulary": "two_column",
        "i_do": "content",
        "we_do": "content",
        "you_do": "content",
        "worked_example": "content",
        "guided_practice": "content",
        "independent_practice": "content",
        "check_understanding": "content",
        "plenary": "content",
        "extension": "content",
        "review": "content",
        "present": "content",
        "guide": "content",
        "feedback": "content",
        "independent": "content",
        "fluency": "content",
        "reasoning": "content",
        "problem_solving": "content"
    }

    def __init__(
        self,
        template_dna: List[Dict[str, Any]],
        lesson_content: Dict[str, Any],
        output_dir: str = ".tmp/slides"
    ):
        """
        Initialise the Slide Builder.

        Args:
            template_dna: List of layout specifications from Template Analyst
            lesson_content: Lesson content from Curriculum Researcher
            output_dir: Directory to save generated slide JSONs
        """
        self.template_dna = template_dna
        self.lesson_content = lesson_content
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.final_slides: List[Dict[str, Any]] = []

    def build_slides(self) -> List[Dict[str, Any]]:
        """
        Main assembly pipeline.

        Returns:
            List of fully populated slide specifications
        """
        print("[Agent 3] Starting slide assembly...")

        lesson_structure = self.lesson_content.get("lesson_structure", [])
        metadata = self.lesson_content.get("metadata", {})

        # Build title slide
        title_section = next(
            (s for s in lesson_structure if s.get("section_type") == "title"),
            {"title": metadata.get("topic", "Lesson")}
        )
        title_slide = self._build_title_slide(title_section, metadata)
        self.final_slides.append(title_slide)

        # Build learning objective slide if objectives exist
        objectives = self.lesson_content.get("learning_objectives", [])
        if objectives:
            obj_slide = self._build_objectives_slide(objectives)
            self.final_slides.append(obj_slide)

        # Build vocabulary slide if vocabulary exists
        vocabulary = self.lesson_content.get("key_vocabulary", [])
        if vocabulary:
            vocab_slide = self._build_vocabulary_slide(vocabulary)
            self.final_slides.append(vocab_slide)

        # Build content slides for each section
        for section in lesson_structure:
            if section.get("section_type") == "title":
                continue  # Already handled

            slide = self._build_content_slide(section)
            self.final_slides.append(slide)

        print(f"[Agent 3] Built {len(self.final_slides)} slides")
        return self.final_slides

    def _find_layout(self, slide_type: str) -> Optional[Dict[str, Any]]:
        """Find a matching layout from Template DNA."""
        # First, try exact match
        for layout in self.template_dna:
            if layout.get("slide_type") == slide_type and not layout.get("is_example"):
                return layout

        # Fallback to any content layout
        for layout in self.template_dna:
            if layout.get("slide_type") == "content" and not layout.get("is_example"):
                return layout

        # Last resort: use first non-example layout
        for layout in self.template_dna:
            if not layout.get("is_example"):
                return layout

        return None

    def _build_title_slide(
        self,
        section: Dict[str, Any],
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Build the title slide."""
        layout = self._find_layout("title") or self._get_default_layout("title")
        slide = self._clone_layout(layout)

        title_text = section.get("title", metadata.get("topic", "Lesson"))
        subtitle_text = metadata.get("year_group", "")
        if metadata.get("subject"):
            subtitle_text = f"{metadata['subject']} - {subtitle_text}"

        # Inject content into placeholders
        self._inject_content(slide, {
            "{{TITLE}}": title_text,
            "{{SUBTITLE}}": subtitle_text,
            "{{DATE}}": datetime.now().strftime("%d %B %Y"),
        })

        return slide

    def _build_objectives_slide(self, objectives: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Build the learning objectives slide."""
        layout = self._find_layout("content") or self._get_default_layout("content")
        slide = self._clone_layout(layout)

        # Format objectives
        objectives_text = "\n".join(
            f"- {obj['objective']}"
            for obj in objectives
        )

        # Format success criteria
        criteria_items = []
        for obj in objectives:
            criteria_items.extend(obj.get("success_criteria", []))
        criteria_text = "\n".join(f"- {c}" for c in criteria_items[:6])

        self._inject_content(slide, {
            "{{TITLE}}": "Learning Objectives",
            "{{BODY}}": objectives_text,
            "{{CONTENT}}": criteria_text or objectives_text,
        })

        return slide

    def _build_vocabulary_slide(self, vocabulary: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Build the key vocabulary slide."""
        layout = self._find_layout("two_column") or self._find_layout("content")
        layout = layout or self._get_default_layout("content")
        slide = self._clone_layout(layout)

        # Format vocabulary
        vocab_text = "\n\n".join(
            f"{v['term']}: {v['definition']}"
            for v in vocabulary[:6]
        )

        self._inject_content(slide, {
            "{{TITLE}}": "Key Vocabulary",
            "{{BODY}}": vocab_text,
            "{{CONTENT}}": vocab_text,
        })

        return slide

    def _build_content_slide(self, section: Dict[str, Any]) -> Dict[str, Any]:
        """Build a content slide from a lesson section."""
        section_type = section.get("section_type", "content")
        slide_type = self.SECTION_TO_SLIDE_TYPE.get(section_type, "content")

        layout = self._find_layout(slide_type) or self._get_default_layout("content")
        slide = self._clone_layout(layout)

        title = section.get("title", "")
        content = section.get("content", "")
        key_points = section.get("key_points", [])

        # Format key points as bullet list
        if key_points:
            points_text = "\n".join(f"- {point}" for point in key_points)
        else:
            points_text = content

        self._inject_content(slide, {
            "{{TITLE}}": title,
            "{{BODY}}": points_text,
            "{{CONTENT}}": points_text,
            "{{SUBTITLE}}": section_type.replace("_", " ").title(),
        })

        # Handle images if specified
        images = section.get("images", [])
        if images:
            self._add_image_elements(slide, images)

        return slide

    def _clone_layout(self, layout: Dict[str, Any]) -> Dict[str, Any]:
        """Create a deep copy of a layout with a new unique ID."""
        slide = copy.deepcopy(layout)
        slide["slide_id"] = f"slide_{uuid.uuid4().hex[:8]}"
        slide.pop("is_example", None)  # Remove example flag
        return slide

    def _inject_content(self, slide: Dict[str, Any], mappings: Dict[str, str]):
        """
        Replace placeholder tokens with actual content.

        Args:
            slide: Slide specification to modify
            mappings: Dictionary of placeholder -> content
        """
        for element in slide.get("elements", []):
            content = element.get("content", "")

            if isinstance(content, str):
                # Replace placeholders
                for placeholder, value in mappings.items():
                    if placeholder in content:
                        content = content.replace(placeholder, value)

                # Clean up any remaining placeholders
                content = re.sub(r'\{\{[A-Z_]+\}\}', '', content)
                element["content"] = content.strip()

    def _add_image_elements(self, slide: Dict[str, Any], images: List[Dict[str, Any]]):
        """Add image elements to a slide."""
        layout = slide.get("layout", {})
        width = layout.get("width", 1920)
        height = layout.get("height", 1080)

        for i, img in enumerate(images[:2]):  # Max 2 images per slide
            element = {
                "id": f"img_{uuid.uuid4().hex[:6]}",
                "type": "image",
                "source": img.get("url", ""),
                "alt_text": img.get("description", "Image"),
                "position": {
                    "x": width - 500 - (i * 50),
                    "y": 200 + (i * 50),
                    "width": 400,
                    "height": 300
                },
                "style": {
                    "border_radius": 8
                }
            }
            slide["elements"].append(element)

    def _get_default_layout(self, slide_type: str) -> Dict[str, Any]:
        """Get a default layout if no template is available."""
        base_layout = {
            "slide_id": "default",
            "slide_type": slide_type,
            "layout": {
                "width": 1920,
                "height": 1080,
                "background": {"type": "solid", "colour": "#FFFFFF"}
            },
            "elements": []
        }

        if slide_type == "title":
            base_layout["elements"] = [
                {
                    "id": "title_el",
                    "type": "text_box",
                    "content": "{{TITLE}}",
                    "position": {"x": 100, "y": 350, "width": 1720, "height": 200},
                    "style": {
                        "font_family": "Calibri",
                        "font_size": 72,
                        "font_weight": "bold",
                        "font_colour": "#1A2B5C",
                        "text_align": "centre"
                    }
                },
                {
                    "id": "subtitle_el",
                    "type": "text_box",
                    "content": "{{SUBTITLE}}",
                    "position": {"x": 100, "y": 580, "width": 1720, "height": 100},
                    "style": {
                        "font_family": "Calibri",
                        "font_size": 36,
                        "font_colour": "#666666",
                        "text_align": "centre"
                    }
                }
            ]
        else:  # content
            base_layout["elements"] = [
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
                    "position": {"x": 80, "y": 180, "width": 1760, "height": 800},
                    "style": {
                        "font_family": "Calibri",
                        "font_size": 32,
                        "font_colour": "#333333",
                        "text_align": "left",
                        "line_height": 1.5
                    }
                }
            ]

        return base_layout

    def save_slides(self, filename: str = "lesson_slides.json") -> Path:
        """
        Save all slides to a JSON file.

        Args:
            filename: Output filename

        Returns:
            Path to the saved file
        """
        output_path = self.output_dir / filename

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(self.final_slides, f, indent=2, ensure_ascii=False)

        print(f"[Agent 3] Slides saved to: {output_path}")
        return output_path

    def save_manifest(self, filename: str = "slide_manifest.json") -> Path:
        """
        Save a manifest with metadata about the generated slides.

        Returns:
            Path to the manifest file
        """
        manifest = {
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "lesson_id": self.lesson_content.get("lesson_id", "unknown"),
            "topic": self.lesson_content.get("metadata", {}).get("topic", ""),
            "total_slides": len(self.final_slides),
            "slides": [
                {
                    "slide_id": s.get("slide_id"),
                    "slide_type": s.get("slide_type"),
                    "title": self._get_slide_title(s)
                }
                for s in self.final_slides
            ]
        }

        output_path = self.output_dir / filename
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)

        return output_path

    def _get_slide_title(self, slide: Dict[str, Any]) -> str:
        """Extract title from a slide."""
        for el in slide.get("elements", []):
            if el.get("type") == "text_box" and "title" in el.get("id", "").lower():
                return el.get("content", "")[:50]
        return slide.get("slide_type", "Untitled")

    def build_content_map(self, num_template_slides: int = 10) -> List[Dict[str, Any]]:
        """
        Build a content map for clone-based export.

        This method generates the mapping between template slide indices
        and the lesson content to replace, preserving the original template
        structure exactly.

        Args:
            num_template_slides: Number of slides in the template

        Returns:
            List of content mappings for export_by_cloning()
        """
        print("[Agent 3] Building content map for clone-based export...")

        content_map = []
        lesson_structure = self.lesson_content.get("lesson_structure", [])
        metadata = self.lesson_content.get("metadata", {})
        objectives = self.lesson_content.get("learning_objectives", [])
        vocabulary = self.lesson_content.get("key_vocabulary", [])

        # Slide 0: Title slide
        title_text = metadata.get("topic", "Lesson")
        subtitle_text = f"{metadata.get('subject', '')} - {metadata.get('year_group', '')}"
        content_map.append({
            "slide_index": 0,
            "replacements": {
                "title": title_text,
                "subtitle": subtitle_text.strip(" -"),
            }
        })

        # Slide 1: Learning Objectives
        if objectives:
            obj_text = "\n".join(f"• {obj['objective']}" for obj in objectives)
            content_map.append({
                "slide_index": 1,
                "replacements": {
                    "title": "Learning Objectives",
                    "body": obj_text
                }
            })

        # Map remaining sections to slides 2+
        slide_idx = 2
        for section in lesson_structure:
            if section.get("section_type") == "title":
                continue  # Skip - already handled

            if slide_idx >= num_template_slides - 1:  # Leave room for plenary
                break

            title = section.get("title", section.get("section_type", "").replace("_", " ").title())
            key_points = section.get("key_points", [])
            content = section.get("content", "")

            if key_points:
                body_text = "\n".join(f"• {point}" for point in key_points)
            else:
                body_text = content

            content_map.append({
                "slide_index": slide_idx,
                "replacements": {
                    "title": title,
                    "body": body_text
                }
            })
            slide_idx += 1

        # Last slide: Plenary
        plenary_section = next(
            (s for s in lesson_structure if s.get("section_type") == "plenary"),
            None
        )
        if plenary_section:
            key_points = plenary_section.get("key_points", [])
            body_text = "\n".join(f"• {point}" for point in key_points) if key_points else plenary_section.get("content", "")
            content_map.append({
                "slide_index": num_template_slides - 1,
                "replacements": {
                    "title": "Plenary",
                    "body": body_text or "• What did we learn today?\n• Exit ticket"
                }
            })

        print(f"[Agent 3] Built content map for {len(content_map)} slides")
        return content_map


def build_slides_from_files(
    template_dna_path: str,
    lesson_content_path: str,
    output_dir: str = ".tmp/slides"
) -> List[Dict[str, Any]]:
    """
    Convenience function to build slides from JSON files.

    Args:
        template_dna_path: Path to Template DNA JSON
        lesson_content_path: Path to lesson content JSON
        output_dir: Output directory

    Returns:
        List of slide specifications
    """
    with open(template_dna_path, "r", encoding="utf-8") as f:
        template_dna = json.load(f)

    with open(lesson_content_path, "r", encoding="utf-8") as f:
        lesson_content = json.load(f)

    builder = SlideBuilder(template_dna, lesson_content, output_dir)
    slides = builder.build_slides()
    builder.save_slides()
    builder.save_manifest()

    return slides


if __name__ == "__main__":
    # Demo with mock data
    mock_dna = [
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

    mock_content = {
        "lesson_id": "demo_001",
        "metadata": {
            "topic": "Adding Fractions",
            "subject": "Mathematics",
            "year_group": "Year 4"
        },
        "learning_objectives": [
            {
                "objective": "Add fractions with the same denominator",
                "success_criteria": ["I can identify the denominator", "I can add numerators"]
            }
        ],
        "key_vocabulary": [
            {"term": "Numerator", "definition": "The top number in a fraction"},
            {"term": "Denominator", "definition": "The bottom number in a fraction"}
        ],
        "lesson_structure": [
            {"section_id": "s001", "section_type": "title", "title": "Adding Fractions"},
            {
                "section_id": "s002",
                "section_type": "i_do",
                "title": "I Do: Watch and Learn",
                "content": "Today we will learn how to add fractions.",
                "key_points": ["Keep the denominator the same", "Add the numerators", "Simplify if possible"]
            },
            {
                "section_id": "s003",
                "section_type": "we_do",
                "title": "We Do: Let's Try Together",
                "key_points": ["1/4 + 2/4 = ?", "Work through step by step"]
            }
        ]
    }

    builder = SlideBuilder(mock_dna, mock_content)
    slides = builder.build_slides()
    builder.save_slides("demo_slides.json")

    print(f"\nGenerated {len(slides)} slides:")
    for slide in slides:
        title = builder._get_slide_title(slide)
        print(f"  - {slide['slide_id']}: {title}")
