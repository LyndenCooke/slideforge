"""
Agent 1: Template Analyst
=========================
Extracts Template DNA from teacher .pptx files into SlideForge Internal Format.

This is the foundation of the "Build First, Export Later" architecture.
The output JSON becomes the blueprint that Agent 3 (Slide Builder) clones and populates.

KEY FEATURE: Template Replication
- Extracts layouts, styles, colors, fonts from original template
- Extracts and saves embedded images (logos, backgrounds) for reuse
- Stores original template path for high-fidelity export
"""

import json
import os
import re
from pathlib import Path
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE, PP_PLACEHOLDER
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN


class TemplateAnalyst:
    """
    Parses a .pptx template and extracts layout specifications into SlideForge JSON format.
    """

    # Map PowerPoint placeholder types to semantic roles
    PLACEHOLDER_ROLES = {
        PP_PLACEHOLDER.TITLE: "{{TITLE}}",
        PP_PLACEHOLDER.CENTER_TITLE: "{{TITLE}}",
        PP_PLACEHOLDER.SUBTITLE: "{{SUBTITLE}}",
        PP_PLACEHOLDER.BODY: "{{BODY}}",
        PP_PLACEHOLDER.OBJECT: "{{CONTENT}}",
        PP_PLACEHOLDER.PICTURE: "{{IMAGE}}",
        PP_PLACEHOLDER.TABLE: "{{TABLE}}",
        PP_PLACEHOLDER.CHART: "{{CHART}}",
        PP_PLACEHOLDER.FOOTER: "{{FOOTER}}",
        PP_PLACEHOLDER.DATE: "{{DATE}}",
        PP_PLACEHOLDER.SLIDE_NUMBER: "{{SLIDE_NUMBER}}",
    }

    # Map layout names to slide types
    LAYOUT_TYPE_MAP = {
        "title": "title",
        "title slide": "title",
        "title and content": "content",
        "two content": "two_column",
        "comparison": "two_column",
        "content with caption": "content",
        "picture with caption": "image_primary",
        "title only": "content",
        "blank": "blank",
        "section header": "title",
        "quote": "quote",
    }

    def __init__(self, template_path: str, assets_dir: str = ".tmp/template_assets"):
        self.template_path = template_path
        self.prs = None
        self.slide_specs = []
        self.slide_width = 1920  # Default, will be overwritten
        self.slide_height = 1080
        self.assets_dir = Path(assets_dir)
        self.assets_dir.mkdir(parents=True, exist_ok=True)
        self.extracted_images = []  # Track extracted image paths

    def analyze(self) -> list:
        """
        Main analysis pipeline.
        Returns list of SlideForge JSON layout specifications.
        """
        if not os.path.exists(self.template_path):
            raise FileNotFoundError(f"Template not found: {self.template_path}")

        print(f"[Agent 1] Analyzing template: {self.template_path}")
        self.prs = Presentation(self.template_path)

        # Extract presentation dimensions
        self._extract_dimensions()
        print(f"  -> Slide dimensions: {self.slide_width}x{self.slide_height}")

        # Extract embedded images (logos, backgrounds, etc.)
        self._extract_embedded_images()
        print(f"  -> Extracted {len(self.extracted_images)} embedded images")

        # Extract slide layouts from the template
        self._extract_layouts()
        print(f"  -> Extracted {len(self.slide_specs)} layout blueprints")

        # Also extract any actual slides as examples
        self._extract_slides()

        print("[Agent 1] Template DNA extraction complete.")
        print(f"  -> Original template stored for high-fidelity export: {self.template_path}")
        return self.slide_specs

    def _extract_embedded_images(self):
        """Extract all embedded images from the presentation for reuse."""
        try:
            # Access the package's image parts
            for rel in self.prs.part.rels.values():
                if "image" in rel.reltype:
                    try:
                        image_part = rel.target_part
                        # Generate filename from content type
                        ext = image_part.content_type.split("/")[-1]
                        if ext == "jpeg":
                            ext = "jpg"
                        filename = f"image_{len(self.extracted_images) + 1}.{ext}"
                        save_path = self.assets_dir / filename

                        # Save the image
                        with open(save_path, "wb") as f:
                            f.write(image_part.blob)

                        self.extracted_images.append({
                            "filename": filename,
                            "path": str(save_path),
                            "content_type": image_part.content_type
                        })
                    except Exception as e:
                        print(f"  -> Warning: Could not extract image: {e}")

            # Also check each slide for picture shapes
            for slide in self.prs.slides:
                for shape in slide.shapes:
                    if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                        try:
                            image = shape.image
                            ext = image.ext
                            filename = f"slide_image_{len(self.extracted_images) + 1}.{ext}"
                            save_path = self.assets_dir / filename

                            with open(save_path, "wb") as f:
                                f.write(image.blob)

                            self.extracted_images.append({
                                "filename": filename,
                                "path": str(save_path),
                                "content_type": image.content_type,
                                "source_slide": slide.slide_id
                            })
                        except Exception as e:
                            print(f"  -> Warning: Could not extract slide image: {e}")
        except Exception as e:
            print(f"  -> Warning: Image extraction failed: {e}")

    def _extract_dimensions(self):
        """Extract slide dimensions and convert EMUs to pixels (96 DPI)."""
        # PowerPoint uses EMUs (English Metric Units): 914400 EMUs = 1 inch
        # At 96 DPI: 1 inch = 96 pixels, so 914400 EMUs = 96 pixels
        emu_to_px = lambda emu: int(emu / 914400 * 96)

        self.slide_width = emu_to_px(self.prs.slide_width)
        self.slide_height = emu_to_px(self.prs.slide_height)

        # Normalize to standard 16:9 dimensions for consistency
        if abs(self.slide_width / self.slide_height - 16/9) < 0.1:
            self.slide_width = 1920
            self.slide_height = 1080

    def _extract_layouts(self):
        """Extract all slide layouts from the template's slide masters."""
        layout_count = 0

        for master_idx, master in enumerate(self.prs.slide_masters):
            print(f"  -> Processing slide master {master_idx + 1}")

            for layout in master.slide_layouts:
                layout_count += 1
                layout_name = layout.name.lower() if layout.name else f"layout_{layout_count}"
                slide_type = self._infer_slide_type(layout_name)

                spec = {
                    "slide_id": f"layout_{layout_count:03d}_{self._slugify(layout_name)}",
                    "slide_type": slide_type,
                    "layout_name": layout.name,
                    "layout": {
                        "width": self.slide_width,
                        "height": self.slide_height,
                        "background": self._extract_background(layout)
                    },
                    "elements": self._extract_placeholders(layout)
                }

                self.slide_specs.append(spec)

    def _extract_slides(self):
        """Extract actual slides from the presentation as additional examples."""
        for slide_idx, slide in enumerate(self.prs.slides):
            # Determine slide type from its layout
            layout_name = slide.slide_layout.name.lower() if slide.slide_layout.name else "content"
            slide_type = self._infer_slide_type(layout_name)

            spec = {
                "slide_id": f"slide_{slide_idx + 1:03d}",
                "slide_type": slide_type,
                "layout_name": slide.slide_layout.name,
                "is_example": True,  # Mark as example slide, not a layout blueprint
                "layout": {
                    "width": self.slide_width,
                    "height": self.slide_height,
                    "background": self._extract_background(slide)
                },
                "elements": self._extract_shapes(slide)
            }

            self.slide_specs.append(spec)

    def _extract_background(self, slide_or_layout) -> dict:
        """Extract background color/gradient/image from slide or layout."""
        try:
            fill = slide_or_layout.background.fill

            if fill.type is not None:
                if fill.type.name == 'SOLID':
                    color = self._rgb_to_hex(fill.fore_color.rgb) if fill.fore_color.rgb else "#FFFFFF"
                    return {"type": "solid", "colour": color}
                elif fill.type.name == 'GRADIENT':
                    # Extract gradient stops if available
                    return {"type": "gradient", "colour": "#FFFFFF"}
                elif fill.type.name == 'PICTURE':
                    return {"type": "image", "image_url": "{{BACKGROUND_IMAGE}}"}
        except Exception:
            pass

        return {"type": "solid", "colour": "#FFFFFF"}

    def _extract_placeholders(self, layout) -> list:
        """Extract placeholder shapes from a slide layout."""
        elements = []

        for shape in layout.placeholders:
            element = self._shape_to_element(shape, is_placeholder=True)
            if element:
                elements.append(element)

        return elements

    def _extract_shapes(self, slide) -> list:
        """Extract all shapes from an actual slide."""
        elements = []

        for shape in slide.shapes:
            element = self._shape_to_element(shape, is_placeholder=False)
            if element:
                elements.append(element)

        return elements

    def _shape_to_element(self, shape, is_placeholder: bool = False) -> dict:
        """Convert a PowerPoint shape to a SlideForge element specification."""
        emu_to_px = lambda emu: int(emu / 914400 * 96) if emu else 0

        # Base element structure
        element = {
            "id": f"el_{shape.shape_id:03d}",
            "type": self._get_element_type(shape),
            "position": {
                "x": emu_to_px(shape.left),
                "y": emu_to_px(shape.top),
                "width": emu_to_px(shape.width),
                "height": emu_to_px(shape.height)
            }
        }

        # Determine content placeholder or actual content
        if is_placeholder and hasattr(shape, 'placeholder_format'):
            ph_type = shape.placeholder_format.type
            element["content"] = self.PLACEHOLDER_ROLES.get(ph_type, "{{CONTENT}}")
            element["placeholder_type"] = ph_type.name if ph_type else "UNKNOWN"
        elif shape.has_text_frame:
            # Extract actual text content
            text = self._extract_text(shape.text_frame)
            element["content"] = text if text else "{{CONTENT}}"

        # Extract text styling
        if shape.has_text_frame and shape.text_frame.paragraphs:
            element["style"] = self._extract_text_style(shape.text_frame)

        # Extract shape fill for non-text shapes
        if element["type"] == "shape":
            element["style"] = self._extract_shape_style(shape)
            if hasattr(shape, 'shape_type') and shape.shape_type:
                element["shape_type"] = shape.shape_type.name.lower()

        return element

    def _get_element_type(self, shape) -> str:
        """Determine the SlideForge element type from a PowerPoint shape."""
        if shape.has_text_frame:
            return "text_box"
        elif shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
            return "image"
        elif shape.shape_type == MSO_SHAPE_TYPE.TABLE:
            return "table"
        elif shape.shape_type == MSO_SHAPE_TYPE.CHART:
            return "chart"
        elif shape.shape_type in (MSO_SHAPE_TYPE.AUTO_SHAPE, MSO_SHAPE_TYPE.FREEFORM):
            return "shape"
        else:
            return "shape"

    def _extract_text(self, text_frame) -> str:
        """Extract text content from a text frame."""
        paragraphs = []
        for para in text_frame.paragraphs:
            text = "".join(run.text for run in para.runs)
            if text.strip():
                paragraphs.append(text)
        return "\n".join(paragraphs)

    def _extract_text_style(self, text_frame) -> dict:
        """Extract text styling from the first paragraph/run."""
        style = {}

        if not text_frame.paragraphs:
            return style

        para = text_frame.paragraphs[0]

        # Paragraph-level alignment
        if para.alignment:
            alignment_map = {
                PP_ALIGN.LEFT: "left",
                PP_ALIGN.CENTER: "centre",
                PP_ALIGN.RIGHT: "right",
                PP_ALIGN.JUSTIFY: "justify"
            }
            style["text_align"] = alignment_map.get(para.alignment, "left")

        # Run-level font properties
        if para.runs:
            run = para.runs[0]
            font = run.font

            if font.name:
                style["font_family"] = font.name

            if font.size:
                style["font_size"] = int(font.size.pt)

            if font.bold:
                style["font_weight"] = "bold"
            else:
                style["font_weight"] = "normal"

            try:
                if font.color and font.color.type is not None:
                    style["font_colour"] = self._rgb_to_hex(font.color.rgb)
            except AttributeError:
                pass  # Color not set or not accessible

        return style

    def _extract_shape_style(self, shape) -> dict:
        """Extract fill and border styling from a shape."""
        style = {}

        try:
            if shape.fill and shape.fill.type:
                if shape.fill.type.name == 'SOLID' and shape.fill.fore_color.rgb:
                    style["fill_colour"] = self._rgb_to_hex(shape.fill.fore_color.rgb)

            if shape.line and shape.line.color.rgb:
                style["border_colour"] = self._rgb_to_hex(shape.line.color.rgb)
                if shape.line.width:
                    style["border_width"] = int(shape.line.width.pt)
            else:
                style["border"] = "none"
        except Exception:
            style["fill_colour"] = "#CCCCCC"
            style["border"] = "none"

        return style

    def _rgb_to_hex(self, rgb) -> str:
        """Convert RGBColor to hex string."""
        if rgb is None:
            return "#000000"
        if isinstance(rgb, RGBColor):
            return f"#{rgb.red:02x}{rgb.green:02x}{rgb.blue:02x}".upper()
        return "#000000"

    def _infer_slide_type(self, layout_name: str) -> str:
        """Infer slide type from layout name."""
        layout_lower = layout_name.lower()

        for key, slide_type in self.LAYOUT_TYPE_MAP.items():
            if key in layout_lower:
                return slide_type

        return "content"  # Default

    def _slugify(self, text: str) -> str:
        """Convert text to a URL-friendly slug."""
        text = text.lower().strip()
        text = re.sub(r'[^\w\s-]', '', text)
        text = re.sub(r'[\s_-]+', '_', text)
        return text[:30]

    def get_template_metadata(self) -> dict:
        """
        Get metadata about the analyzed template.

        Returns dict with:
        - original_path: Path to original .pptx for high-fidelity export
        - dimensions: Slide width/height
        - extracted_images: List of extracted image assets
        - layout_count: Number of layouts extracted
        """
        return {
            "original_path": self.template_path,
            "dimensions": {
                "width": self.slide_width,
                "height": self.slide_height
            },
            "extracted_images": self.extracted_images,
            "layout_count": len(self.slide_specs),
            "assets_dir": str(self.assets_dir)
        }

    def save_spec(self, output_path: str):
        """Save the extracted Template DNA to a JSON file."""
        # Include metadata in output
        output_data = {
            "metadata": self.get_template_metadata(),
            "layouts": self.slide_specs
        }
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        print(f"[Agent 1] Template DNA saved to: {output_path}")

    def validate_against_schema(self, schema_path: str = "slide_schema.json") -> bool:
        """Validate extracted specs against the SlideForge JSON schema."""
        try:
            import jsonschema

            with open(schema_path, 'r') as f:
                schema = json.load(f)

            for spec in self.slide_specs:
                jsonschema.validate(instance=spec, schema=schema)

            print("[Agent 1] All specs validated against schema [OK]")
            return True
        except ImportError:
            print("[Agent 1] Warning: jsonschema not installed, skipping validation")
            return True
        except jsonschema.ValidationError as e:
            print(f"[Agent 1] Schema validation failed: {e.message}")
            return False


if __name__ == "__main__":
    import sys

    # Allow passing template path as argument
    template_path = sys.argv[1] if len(sys.argv) > 1 else "template.pptx"

    if not os.path.exists(template_path):
        print(f"Usage: python agent_1_template_analyst.py <template.pptx>")
        print(f"Error: File not found: {template_path}")
        sys.exit(1)

    analyst = TemplateAnalyst(template_path)
    specs = analyst.analyze()

    # Save output
    output_name = os.path.splitext(os.path.basename(template_path))[0]
    analyst.save_spec(f"{output_name}_dna.json")

    # Validate
    analyst.validate_against_schema()

    # Print summary
    print(f"\n--- Template DNA Summary ---")
    print(f"Total layouts/slides: {len(specs)}")
    for spec in specs:
        print(f"  • {spec['slide_id']} ({spec['slide_type']}): {len(spec['elements'])} elements")
