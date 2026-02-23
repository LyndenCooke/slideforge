"""
PowerPoint Exporter for SlideForge
==================================
Converts Slide Specification JSON to native .pptx files.

This is the primary export format for teachers.
"""

import json
from typing import List, Dict, Any, Optional
from pathlib import Path

try:
    from pptx import Presentation
    from pptx.util import Pt, Inches, Emu
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    from pptx.enum.shapes import MSO_SHAPE
    PPTX_AVAILABLE = True
except ImportError:
    PPTX_AVAILABLE = False
    print("[PowerPoint Exporter] Warning: python-pptx not installed")


class PowerPointExporter:
    """
    Export slides to native PowerPoint (.pptx) format.

    IMPORTANT: For template replication fidelity, use set_template() before export()
    to preserve the original template's themes, master slides, and embedded assets.
    """

    def __init__(self, output_dir: str = ".tmp/exports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.template_path = None  # Path to original template for high-fidelity export

        if not PPTX_AVAILABLE:
            raise ImportError("python-pptx is required. Install with: pip install python-pptx")

    def set_template(self, template_path: str):
        """
        Set the original template file for high-fidelity export.

        When a template is set, the exporter will:
        1. Use the template's slide masters (preserving themes, colors, fonts)
        2. Use matching layouts from the template instead of blank slides
        3. Preserve embedded logos, images, and other assets from the template

        Args:
            template_path: Path to the original .pptx template file
        """
        if template_path and Path(template_path).exists():
            self.template_path = Path(template_path)
            print(f"[PowerPoint Exporter] Template set: {self.template_path}")
        else:
            print(f"[PowerPoint Exporter] Warning: Template not found: {template_path}")
            self.template_path = None

    def export_by_cloning(
        self,
        content_map: List[Dict[str, Any]],
        output_filename: str = "presentation.pptx"
    ) -> Path:
        """
        HIGH-FIDELITY EXPORT: Clone template slides and replace text content.

        This method preserves EVERYTHING from the original template:
        - Exact positioning of all elements
        - Theme colors and fonts (inherited styling)
        - Backgrounds, images, shapes
        - Slide structure and layout

        Args:
            content_map: List of dicts mapping slide_index to content replacements
                Example: [
                    {"slide_index": 0, "replacements": {"title": "New Title", "subtitle": "New Sub"}},
                    {"slide_index": 1, "replacements": {"title": "Objectives", "body": "• Point 1\\n• Point 2"}}
                ]
            output_filename: Output filename

        Returns:
            Path to the generated .pptx file
        """
        if not self.template_path or not self.template_path.exists():
            raise ValueError("Template must be set for clone-based export. Call set_template() first.")

        print(f"[PowerPoint Exporter] Clone-based export from: {self.template_path}")
        prs = Presentation(str(self.template_path))

        print(f"  -> Template has {len(prs.slides)} slides")

        # Process each content mapping
        for mapping in content_map:
            slide_idx = mapping.get("slide_index", 0)
            replacements = mapping.get("replacements", {})

            if slide_idx >= len(prs.slides):
                print(f"  -> Warning: Slide index {slide_idx} out of range, skipping")
                continue

            slide = prs.slides[slide_idx]
            print(f"  -> Updating slide {slide_idx + 1} with {len(replacements)} replacements")

            # Find text boxes and replace content
            self._replace_slide_content(slide, replacements)

        # Save
        output_path = self.output_dir / output_filename
        prs.save(str(output_path))

        print(f"[PowerPoint Exporter] PPTX saved to: {output_path}")
        return output_path

    def _replace_slide_content(self, slide, replacements: Dict[str, str]):
        """
        Replace text content in slide text boxes.

        Matches text boxes by:
        1. Shape name (e.g., "TextBox 1" -> key "textbox_1" or "title")
        2. Position (first text box = title, second = body, etc.)
        3. Current content pattern matching

        Special handling:
        - "body" and "content" keys will update ALL content boxes (not just one)
        - This handles templates with duplicate content areas
        """
        text_shapes = [s for s in slide.shapes if s.has_text_frame]

        # Sort by position (top-left first) for predictable ordering
        text_shapes.sort(key=lambda s: (s.top, s.left))

        # Identify content boxes (non-empty, not the title, not footers)
        # Footers are typically small boxes at the bottom
        content_boxes = []
        title_box = None
        footer_boxes = []

        for i, shape in enumerate(text_shapes):
            height = shape.height / 914400 * 96  # Convert to pixels
            top = shape.top / 914400 * 96

            # Small boxes at bottom are likely footers
            if height < 60 and top > 600:
                footer_boxes.append(shape)
            elif i == 0:
                title_box = shape
            else:
                content_boxes.append(shape)

        for key, new_content in replacements.items():
            matched = False
            key_lower = key.lower()

            # Handle "body" or "content" - update ALL content boxes
            if key_lower in ("body", "content"):
                for shape in content_boxes:
                    self._update_text_frame(shape.text_frame, new_content)
                matched = len(content_boxes) > 0
                if matched:
                    print(f"    -> Updated {len(content_boxes)} content box(es)")

            # Handle "title" - first text box
            elif key_lower == "title" and title_box:
                self._update_text_frame(title_box.text_frame, new_content)
                matched = True

            # Handle "subtitle" - typically second box if it's a title slide
            elif key_lower == "subtitle" and content_boxes:
                self._update_text_frame(content_boxes[0].text_frame, new_content)
                matched = True

            # Try to match by shape name
            if not matched:
                key_normalized = key_lower.replace(" ", "_").replace("-", "_")
                for shape in text_shapes:
                    shape_name = shape.name.lower().replace(" ", "_").replace("-", "_")
                    if key_normalized in shape_name or shape_name in key_normalized:
                        self._update_text_frame(shape.text_frame, new_content)
                        matched = True
                        break

            # Try numeric index
            if not matched and key.isdigit():
                idx = int(key)
                if 0 <= idx < len(text_shapes):
                    self._update_text_frame(text_shapes[idx].text_frame, new_content)
                    matched = True

            if not matched:
                print(f"    -> Warning: Could not match key '{key}'")

    def _update_text_frame(self, text_frame, new_content: str):
        """
        Update text frame content while preserving formatting.

        This preserves:
        - Paragraph formatting (alignment, spacing)
        - Character formatting of first run (font, size, color)
        """
        if not text_frame.paragraphs:
            return

        # Handle newlines
        new_content = new_content.replace("\\n", "\n")

        # Get first paragraph's formatting as template
        first_para = text_frame.paragraphs[0]
        template_alignment = first_para.alignment

        # Get font formatting from first run if available
        template_font = None
        if first_para.runs:
            template_font = {
                "name": first_para.runs[0].font.name,
                "size": first_para.runs[0].font.size,
                "bold": first_para.runs[0].font.bold,
            }

        # Clear existing paragraphs and set new content
        # We need to preserve the first paragraph and clear its runs
        first_para.clear()

        # Split by newlines for multiple paragraphs
        lines = new_content.split("\n")

        for i, line in enumerate(lines):
            if i == 0:
                # Use existing first paragraph
                run = first_para.add_run()
                run.text = line
                first_para.alignment = template_alignment
                # Apply template font if available (but don't override theme)
                if template_font and template_font.get("name"):
                    run.font.name = template_font["name"]
                if template_font and template_font.get("size"):
                    run.font.size = template_font["size"]
                if template_font and template_font.get("bold") is not None:
                    run.font.bold = template_font["bold"]
            else:
                # Add new paragraphs for additional lines
                para = text_frame.add_paragraph()
                para.text = line
                para.alignment = template_alignment

    def export(
        self,
        slides: List[Dict[str, Any]],
        output_filename: str = "presentation.pptx"
    ) -> Path:
        """
        Export slides to PowerPoint.

        Args:
            slides: List of slide specifications
            output_filename: Output filename

        Returns:
            Path to the generated .pptx file
        """
        print(f"[PowerPoint Exporter] Generating PPTX with {len(slides)} slides...")

        # Use template if available for high-fidelity replication
        if self.template_path and self.template_path.exists():
            print(f"[PowerPoint Exporter] Using template for fidelity: {self.template_path}")
            prs = Presentation(str(self.template_path))

            # Remove existing slides from template (we'll rebuild with new content)
            # Keep only the slide masters/layouts
            while len(prs.slides) > 0:
                rId = prs.slides._sldIdLst[0].rId
                prs.part.drop_rel(rId)
                del prs.slides._sldIdLst[0]

            print(f"  -> Template loaded with {len(prs.slide_masters)} master(s)")
        else:
            # Fallback: Create blank presentation
            print("[PowerPoint Exporter] No template - creating blank presentation")
            prs = Presentation()

        # Set slide dimensions (16:9 widescreen)
        if slides:
            layout = slides[0].get("layout", {})
            width = layout.get("width", 1920)
            height = layout.get("height", 1080)

            # Standard 16:9 dimensions
            prs.slide_width = Inches(13.333)
            prs.slide_height = Inches(7.5)

        # Build layout lookup from template
        layout_map = self._build_layout_map(prs)

        for i, slide_spec in enumerate(slides):
            print(f"  -> Building slide {i + 1}/{len(slides)}...")
            # Try to find matching layout from template
            slide_type = slide_spec.get("slide_type", "content")
            layout_name = slide_spec.get("layout_name", "")

            best_layout = self._find_best_layout(prs, layout_map, slide_type, layout_name)
            self._build_slide(prs, best_layout, slide_spec)

        # Save
        output_path = self.output_dir / output_filename
        prs.save(str(output_path))

        print(f"[PowerPoint Exporter] PPTX saved to: {output_path}")
        return output_path

    def _build_layout_map(self, prs: Presentation) -> Dict[str, Any]:
        """Build a map of available layouts from the presentation's slide masters."""
        layout_map = {
            "by_name": {},
            "by_type": {"title": [], "content": [], "two_column": [], "blank": []}
        }

        for master in prs.slide_masters:
            for layout in master.slide_layouts:
                name = layout.name.lower() if layout.name else "unknown"
                layout_map["by_name"][name] = layout

                # Categorize by type
                if "title" in name and "content" not in name:
                    layout_map["by_type"]["title"].append(layout)
                elif "two" in name or "column" in name or "comparison" in name:
                    layout_map["by_type"]["two_column"].append(layout)
                elif "blank" in name:
                    layout_map["by_type"]["blank"].append(layout)
                else:
                    layout_map["by_type"]["content"].append(layout)

        return layout_map

    def _find_best_layout(
        self,
        prs: Presentation,
        layout_map: Dict[str, Any],
        slide_type: str,
        layout_name: str
    ):
        """Find the best matching layout from the template."""
        # First try exact name match
        if layout_name:
            name_lower = layout_name.lower()
            if name_lower in layout_map["by_name"]:
                return layout_map["by_name"][name_lower]

        # Try by slide type
        type_layouts = layout_map["by_type"].get(slide_type, [])
        if type_layouts:
            return type_layouts[0]

        # Try content as fallback
        if layout_map["by_type"]["content"]:
            return layout_map["by_type"]["content"][0]

        # Last resort: blank layout (index 6 is typically blank in default themes)
        try:
            return prs.slide_layouts[6]
        except IndexError:
            return prs.slide_layouts[0]

    def _build_slide(
        self,
        prs: Presentation,
        layout,
        slide_spec: Dict[str, Any]
    ):
        """Build a single slide from specification."""
        slide = prs.slides.add_slide(layout)

        # Get slide dimensions for scaling
        spec_layout = slide_spec.get("layout", {})
        spec_width = spec_layout.get("width", 1920)
        spec_height = spec_layout.get("height", 1080)

        # Scale factor: spec pixels to PPTX EMUs
        scale_x = prs.slide_width / spec_width
        scale_y = prs.slide_height / spec_height

        # Set background
        background = spec_layout.get("background", {})
        self._set_background(slide, background)

        # Add elements
        for element in slide_spec.get("elements", []):
            self._add_element(slide, element, scale_x, scale_y)

    def _set_background(self, slide, background: Dict[str, Any]):
        """Set slide background."""
        bg_type = background.get("type", "solid")

        if bg_type == "solid":
            colour = background.get("colour", "#FFFFFF")
            fill = slide.background.fill
            fill.solid()
            fill.fore_color.rgb = self._hex_to_rgb(colour)

        elif bg_type == "gradient":
            # Simplified: use first colour as solid
            colour = background.get("colour", "#FFFFFF")
            fill = slide.background.fill
            fill.solid()
            fill.fore_color.rgb = self._hex_to_rgb(colour)

        # Image backgrounds require more complex handling

    def _add_element(
        self,
        slide,
        element: Dict[str, Any],
        scale_x: float,
        scale_y: float
    ):
        """Add an element to the slide."""
        el_type = element.get("type", "text_box")
        position = element.get("position", {})
        style = element.get("style", {})

        # Scale position
        left = int(position.get("x", 0) * scale_x)
        top = int(position.get("y", 0) * scale_y)
        width = int(position.get("width", 100) * scale_x)
        height = int(position.get("height", 100) * scale_y)

        if el_type == "text_box":
            self._add_text_box(slide, element, left, top, width, height, style)

        elif el_type == "shape":
            self._add_shape(slide, element, left, top, width, height, style)

        elif el_type == "image":
            self._add_image(slide, element, left, top, width, height)

    def _add_text_box(
        self,
        slide,
        element: Dict[str, Any],
        left: int, top: int, width: int, height: int,
        style: Dict[str, Any]
    ):
        """Add a text box to the slide."""
        content = element.get("content", "")

        # Handle escaped newlines
        if isinstance(content, str):
            content = content.replace("\\n", "\n")

        # Create text box
        textbox = slide.shapes.add_textbox(
            Emu(left), Emu(top), Emu(width), Emu(height)
        )
        tf = textbox.text_frame
        tf.word_wrap = True

        # Set text
        tf.text = content

        # Apply styles to all paragraphs
        for paragraph in tf.paragraphs:
            self._apply_text_style(paragraph, style)

        # Vertical alignment
        v_align = style.get("vertical_align", "top")
        if v_align == "middle":
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        elif v_align == "bottom":
            tf.vertical_anchor = MSO_ANCHOR.BOTTOM
        else:
            tf.vertical_anchor = MSO_ANCHOR.TOP

    def _apply_text_style(self, paragraph, style: Dict[str, Any]):
        """Apply text styling to a paragraph."""
        # Alignment
        text_align = style.get("text_align", "left")
        align_map = {
            "left": PP_ALIGN.LEFT,
            "centre": PP_ALIGN.CENTER,
            "center": PP_ALIGN.CENTER,
            "right": PP_ALIGN.RIGHT,
            "justify": PP_ALIGN.JUSTIFY
        }
        paragraph.alignment = align_map.get(text_align, PP_ALIGN.LEFT)

        # Font properties (apply to all runs)
        for run in paragraph.runs:
            font = run.font

            if "font_family" in style:
                font.name = style["font_family"]

            if "font_size" in style:
                font.size = Pt(style["font_size"])

            if "font_weight" in style:
                weight = style["font_weight"]
                font.bold = weight in ("bold", 700, "700")

            if "font_style" in style:
                font.italic = style["font_style"] == "italic"

            if "font_colour" in style:
                font.color.rgb = self._hex_to_rgb(style["font_colour"])

        # If no runs but we have paragraph text, style that too
        if not paragraph.runs and paragraph.text:
            font = paragraph.font
            if "font_family" in style:
                font.name = style["font_family"]
            if "font_size" in style:
                font.size = Pt(style["font_size"])
            if "font_weight" in style:
                font.bold = style["font_weight"] in ("bold", 700, "700")
            if "font_colour" in style:
                font.color.rgb = self._hex_to_rgb(style["font_colour"])

    def _add_shape(
        self,
        slide,
        element: Dict[str, Any],
        left: int, top: int, width: int, height: int,
        style: Dict[str, Any]
    ):
        """Add a shape to the slide."""
        shape_type_name = element.get("shape_type", "rectangle")

        # Map shape types
        shape_map = {
            "rectangle": MSO_SHAPE.RECTANGLE,
            "oval": MSO_SHAPE.OVAL,
            "circle": MSO_SHAPE.OVAL,
            "rounded_rectangle": MSO_SHAPE.ROUNDED_RECTANGLE,
            "triangle": MSO_SHAPE.ISOSCELES_TRIANGLE,
        }
        shape_type = shape_map.get(shape_type_name, MSO_SHAPE.RECTANGLE)

        shape = slide.shapes.add_shape(
            shape_type,
            Emu(left), Emu(top), Emu(width), Emu(height)
        )

        # Apply fill
        if "fill_colour" in style:
            shape.fill.solid()
            shape.fill.fore_color.rgb = self._hex_to_rgb(style["fill_colour"])

        # Apply border
        if "border_colour" in style:
            shape.line.color.rgb = self._hex_to_rgb(style["border_colour"])
            if "border_width" in style:
                shape.line.width = Pt(style["border_width"])
        elif style.get("border") == "none":
            shape.line.fill.background()

    def _add_image(
        self,
        slide,
        element: Dict[str, Any],
        left: int, top: int, width: int, height: int
    ):
        """Add an image to the slide."""
        source = element.get("source", "")

        if not source or source.startswith("{{"):
            # Placeholder - add a rectangle instead
            shape = slide.shapes.add_shape(
                MSO_SHAPE.RECTANGLE,
                Emu(left), Emu(top), Emu(width), Emu(height)
            )
            shape.fill.solid()
            shape.fill.fore_color.rgb = RGBColor(220, 220, 220)
            return

        # Check if source is a local file
        source_path = Path(source)
        if source_path.exists():
            try:
                slide.shapes.add_picture(
                    str(source_path),
                    Emu(left), Emu(top), Emu(width), Emu(height)
                )
            except Exception as e:
                print(f"[PowerPoint Exporter] Warning: Could not add image: {e}")

    def _hex_to_rgb(self, hex_colour: str) -> RGBColor:
        """Convert hex colour to RGBColor."""
        hex_colour = hex_colour.lstrip("#")
        if len(hex_colour) == 6:
            try:
                r = int(hex_colour[0:2], 16)
                g = int(hex_colour[2:4], 16)
                b = int(hex_colour[4:6], 16)
                return RGBColor(r, g, b)
            except ValueError:
                pass
        return RGBColor(0, 0, 0)


def export_to_pptx(
    slides_path: str,
    output_path: str = "presentation.pptx"
) -> Path:
    """
    Convenience function to export slides from JSON to PPTX.

    Args:
        slides_path: Path to slides JSON file
        output_path: Output PPTX path

    Returns:
        Path to generated PPTX
    """
    with open(slides_path, "r", encoding="utf-8") as f:
        slides = json.load(f)

    if isinstance(slides, dict):
        slides = [slides]

    exporter = PowerPointExporter()
    return exporter.export(slides, output_path)


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        export_to_pptx(sys.argv[1])
    else:
        # Demo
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
                        "content": "PowerPoint Export Demo",
                        "position": {"x": 100, "y": 400, "width": 1720, "height": 150},
                        "style": {
                            "font_family": "Calibri",
                            "font_size": 72,
                            "font_weight": "bold",
                            "font_colour": "#FFFFFF",
                            "text_align": "centre"
                        }
                    },
                    {
                        "id": "subtitle",
                        "type": "text_box",
                        "content": "Built with SlideForge",
                        "position": {"x": 100, "y": 580, "width": 1720, "height": 80},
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
                "slide_id": "slide_002",
                "slide_type": "content",
                "layout": {
                    "width": 1920,
                    "height": 1080,
                    "background": {"type": "solid", "colour": "#FFFFFF"}
                },
                "elements": [
                    {
                        "id": "title",
                        "type": "text_box",
                        "content": "Content Slide",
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
                        "id": "body",
                        "type": "text_box",
                        "content": "- First bullet point\\n- Second bullet point\\n- Third bullet point",
                        "position": {"x": 80, "y": 200, "width": 1000, "height": 600},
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

        exporter = PowerPointExporter()
        exporter.export(sample_slides, "demo.pptx")
