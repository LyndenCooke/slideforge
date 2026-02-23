"""
HTML/CSS Renderer for SlideForge
================================
Converts Slide Specification JSON into pixel-perfect HTML/CSS preview.
This is the foundation of the "Build First, Export Later" architecture.

The rendered HTML serves multiple purposes:
1. Web preview for teachers
2. Source for PDF export (via Playwright)
3. Visual QA inspection
"""

import json
import os
from typing import List, Dict, Any, Optional
from pathlib import Path


class HTMLRenderer:
    """
    Renders SlideForge JSON specifications to HTML/CSS.
    """

    def __init__(self, output_dir: str = ".tmp/preview"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def render_slides(self, slides: List[Dict[str, Any]], title: str = "SlideForge Preview") -> str:
        """
        Render a list of slide specifications to a complete HTML document.

        Args:
            slides: List of slide specification dictionaries
            title: Document title

        Returns:
            Complete HTML document as string
        """
        slides_html = "\n".join(
            self._render_slide(slide, idx)
            for idx, slide in enumerate(slides)
        )

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
{self._get_base_styles()}
    </style>
</head>
<body>
    <div class="presentation-container">
{slides_html}
    </div>
    <script>
{self._get_navigation_script()}
    </script>
</body>
</html>"""

    def render_single_slide(self, slide: Dict[str, Any]) -> str:
        """
        Render a single slide specification to standalone HTML.
        Useful for screenshots and individual previews.
        """
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Slide Preview</title>
    <style>
{self._get_base_styles()}
        body {{
            margin: 0;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
            background: #1a1a2e;
        }}
    </style>
</head>
<body>
{self._render_slide(slide, 0)}
</body>
</html>"""

    def _render_slide(self, slide: Dict[str, Any], index: int) -> str:
        """Render a single slide to HTML."""
        layout = slide.get("layout", {})
        width = layout.get("width", 1920)
        height = layout.get("height", 1080)
        background = self._get_background_css(layout.get("background", {}))

        elements_html = "\n".join(
            self._render_element(el)
            for el in slide.get("elements", [])
        )

        slide_id = slide.get("slide_id", f"slide_{index}")

        return f"""        <div class="slide" id="{slide_id}" data-index="{index}" style="width: {width}px; height: {height}px; {background}">
{elements_html}
        </div>"""

    def _render_element(self, element: Dict[str, Any]) -> str:
        """Render a single element to HTML."""
        el_type = element.get("type", "text_box")
        position = element.get("position", {})
        style = element.get("style", {})
        content = element.get("content", "")
        el_id = element.get("id", "el")

        # Build position CSS
        pos_css = self._get_position_css(position)

        # Build style CSS
        style_css = self._get_style_css(style, el_type)

        if el_type == "text_box":
            # Handle placeholder tokens vs actual content
            display_content = self._process_content(content)
            return f"""            <div class="element text-box" id="{el_id}" style="{pos_css} {style_css}">{display_content}</div>"""

        elif el_type == "image":
            source = element.get("source", "")
            alt = element.get("alt_text", "Image")
            if source and not source.startswith("{{"):
                return f"""            <img class="element image" id="{el_id}" src="{source}" alt="{alt}" style="{pos_css} {style_css}">"""
            else:
                # Placeholder image
                return f"""            <div class="element image-placeholder" id="{el_id}" style="{pos_css} {style_css} display: flex; align-items: center; justify-content: center; background: #e0e0e0; color: #666;">
                <span>{alt}</span>
            </div>"""

        elif el_type == "shape":
            shape_type = element.get("shape_type", "rectangle")
            border_radius = "50%" if shape_type in ("oval", "circle") else "0"
            return f"""            <div class="element shape {shape_type}" id="{el_id}" style="{pos_css} {style_css} border-radius: {border_radius};"></div>"""

        elif el_type == "diagram":
            # Placeholder for diagram rendering
            return f"""            <div class="element diagram" id="{el_id}" style="{pos_css} {style_css} background: #f5f5f5; display: flex; align-items: center; justify-content: center;">
                <span style="color: #999;">[Diagram]</span>
            </div>"""

        else:
            return f"""            <div class="element" id="{el_id}" style="{pos_css} {style_css}">{content}</div>"""

    def _process_content(self, content: Any) -> str:
        """Process content, handling placeholders and newlines."""
        if not isinstance(content, str):
            return str(content)

        # Replace literal \n with <br>
        content = content.replace("\\n", "<br>")

        # Style placeholder tokens differently
        if content.startswith("{{") and content.endswith("}}"):
            return f'<span class="placeholder">{content}</span>'

        return content

    def _get_position_css(self, position: Dict[str, Any]) -> str:
        """Generate CSS for element positioning."""
        x = position.get("x", 0)
        y = position.get("y", 0)
        width = position.get("width", 100)
        height = position.get("height", 100)
        rotation = position.get("rotation", 0)
        z_index = position.get("z_index", 0)

        css = f"position: absolute; left: {x}px; top: {y}px; width: {width}px; height: {height}px;"

        if rotation:
            css += f" transform: rotate({rotation}deg);"
        if z_index:
            css += f" z-index: {z_index};"

        return css

    def _get_style_css(self, style: Dict[str, Any], el_type: str) -> str:
        """Generate CSS for element styling."""
        css_parts = []

        # Typography
        if "font_family" in style:
            css_parts.append(f"font-family: '{style['font_family']}', sans-serif")
        if "font_size" in style:
            css_parts.append(f"font-size: {style['font_size']}px")
        if "font_weight" in style:
            weight = style["font_weight"]
            if weight == "bold":
                css_parts.append("font-weight: 700")
            elif weight == "light":
                css_parts.append("font-weight: 300")
            elif isinstance(weight, int):
                css_parts.append(f"font-weight: {weight}")
            else:
                css_parts.append("font-weight: 400")
        if "font_style" in style:
            css_parts.append(f"font-style: {style['font_style']}")
        if "font_colour" in style:
            css_parts.append(f"color: {style['font_colour']}")

        # Text alignment
        if "text_align" in style:
            align = style["text_align"]
            if align == "centre":
                align = "center"
            css_parts.append(f"text-align: {align}")
        if "vertical_align" in style:
            v_align = style["vertical_align"]
            css_parts.append("display: flex")
            if v_align == "middle":
                css_parts.append("align-items: center")
            elif v_align == "bottom":
                css_parts.append("align-items: flex-end")
            else:
                css_parts.append("align-items: flex-start")

        if "line_height" in style:
            css_parts.append(f"line-height: {style['line_height']}")
        if "letter_spacing" in style:
            css_parts.append(f"letter-spacing: {style['letter_spacing']}px")

        # Fill and borders
        if "fill_colour" in style:
            css_parts.append(f"background-color: {style['fill_colour']}")
        if "border_colour" in style:
            width = style.get("border_width", 1)
            css_parts.append(f"border: {width}px solid {style['border_colour']}")
        elif "border" in style and style["border"] == "none":
            css_parts.append("border: none")
        if "border_radius" in style:
            css_parts.append(f"border-radius: {style['border_radius']}px")

        # Effects
        if "opacity" in style:
            css_parts.append(f"opacity: {style['opacity']}")
        if "shadow" in style:
            s = style["shadow"]
            css_parts.append(
                f"box-shadow: {s.get('offset_x', 0)}px {s.get('offset_y', 2)}px "
                f"{s.get('blur', 4)}px {s.get('colour', 'rgba(0,0,0,0.2)')}"
            )

        return "; ".join(css_parts) + ";" if css_parts else ""

    def _get_background_css(self, background: Dict[str, Any]) -> str:
        """Generate CSS for slide background."""
        bg_type = background.get("type", "solid")

        if bg_type == "solid":
            colour = background.get("colour", "#FFFFFF")
            return f"background-color: {colour};"

        elif bg_type == "gradient":
            stops = background.get("gradient_stops", [])
            if stops:
                gradient = ", ".join(f"{s['colour']} {s['position'] * 100}%" for s in stops)
                return f"background: linear-gradient(180deg, {gradient});"
            else:
                colour = background.get("colour", "#FFFFFF")
                return f"background-color: {colour};"

        elif bg_type == "image":
            url = background.get("image_url", "")
            if url and not url.startswith("{{"):
                return f"background-image: url('{url}'); background-size: cover; background-position: center;"
            else:
                return "background-color: #f0f0f0;"

        return "background-color: #FFFFFF;"

    def _get_base_styles(self) -> str:
        """Return base CSS styles for the presentation."""
        return """
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', 'Calibri', Arial, sans-serif;
            background: #1a1a2e;
            padding: 40px;
        }

        .presentation-container {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 40px;
        }

        .slide {
            position: relative;
            background: white;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
            overflow: hidden;
            /* Scale down for preview if needed */
            transform-origin: top center;
        }

        @media (max-width: 1920px) {
            .slide {
                transform: scale(0.5);
                margin-bottom: -540px; /* Compensate for scaling */
            }
        }

        .element {
            overflow: hidden;
            word-wrap: break-word;
        }

        .text-box {
            white-space: pre-wrap;
        }

        .placeholder {
            color: #999;
            font-style: italic;
            background: #f5f5f5;
            padding: 2px 8px;
            border-radius: 4px;
        }

        .image-placeholder {
            border: 2px dashed #ccc;
        }

        /* Navigation */
        .nav-controls {
            position: fixed;
            bottom: 20px;
            left: 50%;
            transform: translateX(-50%);
            background: rgba(0, 0, 0, 0.8);
            padding: 10px 20px;
            border-radius: 8px;
            display: flex;
            gap: 20px;
            z-index: 1000;
        }

        .nav-controls button {
            background: #4a4a6a;
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 4px;
            cursor: pointer;
        }

        .nav-controls button:hover {
            background: #6a6a8a;
        }

        .slide-counter {
            color: white;
            display: flex;
            align-items: center;
        }
"""

    def _get_navigation_script(self) -> str:
        """Return JavaScript for slide navigation."""
        return """
        document.addEventListener('DOMContentLoaded', function() {
            const slides = document.querySelectorAll('.slide');
            if (slides.length <= 1) return;

            // Add navigation controls
            const nav = document.createElement('div');
            nav.className = 'nav-controls';
            nav.innerHTML = `
                <button id="prev-btn">Previous</button>
                <span class="slide-counter">
                    <span id="current-slide">1</span> / <span id="total-slides">${slides.length}</span>
                </span>
                <button id="next-btn">Next</button>
            `;
            document.body.appendChild(nav);

            let currentIndex = 0;

            function showSlide(index) {
                slides.forEach((slide, i) => {
                    slide.style.display = i === index ? 'block' : 'none';
                });
                document.getElementById('current-slide').textContent = index + 1;
            }

            document.getElementById('prev-btn').addEventListener('click', () => {
                currentIndex = (currentIndex - 1 + slides.length) % slides.length;
                showSlide(currentIndex);
            });

            document.getElementById('next-btn').addEventListener('click', () => {
                currentIndex = (currentIndex + 1) % slides.length;
                showSlide(currentIndex);
            });

            // Keyboard navigation
            document.addEventListener('keydown', (e) => {
                if (e.key === 'ArrowLeft') {
                    currentIndex = (currentIndex - 1 + slides.length) % slides.length;
                    showSlide(currentIndex);
                } else if (e.key === 'ArrowRight') {
                    currentIndex = (currentIndex + 1) % slides.length;
                    showSlide(currentIndex);
                }
            });

            showSlide(0);
        });
"""

    def save_preview(self, slides: List[Dict[str, Any]], filename: str = "preview.html") -> Path:
        """
        Render slides to HTML and save to file.

        Returns:
            Path to the saved HTML file
        """
        html = self.render_slides(slides)
        output_path = self.output_dir / filename

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)

        print(f"[HTMLRenderer] Preview saved to: {output_path}")
        return output_path

    def save_single_slide(self, slide: Dict[str, Any], filename: str) -> Path:
        """
        Render a single slide to HTML and save to file.

        Returns:
            Path to the saved HTML file
        """
        html = self.render_single_slide(slide)
        output_path = self.output_dir / filename

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)

        return output_path


def render_from_json_file(json_path: str, output_dir: str = ".tmp/preview") -> Path:
    """
    Convenience function to render slides from a JSON file.

    Args:
        json_path: Path to the slide specification JSON file
        output_dir: Directory to save the HTML preview

    Returns:
        Path to the saved HTML file
    """
    with open(json_path, "r", encoding="utf-8") as f:
        slides = json.load(f)

    # Handle both single slide and list of slides
    if isinstance(slides, dict):
        slides = [slides]

    renderer = HTMLRenderer(output_dir)
    return renderer.save_preview(slides)


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        json_path = sys.argv[1]
        output_path = render_from_json_file(json_path)
        print(f"Preview generated: {output_path}")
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
                        "id": "el_001",
                        "type": "text_box",
                        "content": "Year 4 - Fractions: Adding and Subtracting",
                        "position": {"x": 120, "y": 380, "width": 1680, "height": 120},
                        "style": {
                            "font_family": "Calibri",
                            "font_size": 64,
                            "font_weight": "bold",
                            "font_colour": "#FFFFFF",
                            "text_align": "centre"
                        }
                    },
                    {
                        "id": "el_002",
                        "type": "text_box",
                        "content": "Learning Objective: Add and subtract fractions with the same denominator",
                        "position": {"x": 120, "y": 550, "width": 1680, "height": 80},
                        "style": {
                            "font_family": "Calibri",
                            "font_size": 32,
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
                        "id": "el_003",
                        "type": "text_box",
                        "content": "What are Fractions?",
                        "position": {"x": 100, "y": 80, "width": 1720, "height": 100},
                        "style": {
                            "font_family": "Calibri",
                            "font_size": 48,
                            "font_weight": "bold",
                            "font_colour": "#1A2B5C",
                            "text_align": "left"
                        }
                    },
                    {
                        "id": "el_004",
                        "type": "text_box",
                        "content": "A fraction represents a part of a whole.\\n\\nThe top number (numerator) tells us how many parts we have.\\nThe bottom number (denominator) tells us how many equal parts the whole is divided into.",
                        "position": {"x": 100, "y": 200, "width": 1000, "height": 400},
                        "style": {
                            "font_family": "Calibri",
                            "font_size": 32,
                            "font_colour": "#333333",
                            "text_align": "left",
                            "line_height": 1.6
                        }
                    }
                ]
            }
        ]

        renderer = HTMLRenderer()
        output = renderer.save_preview(sample_slides, "demo_preview.html")
        print(f"Demo preview generated: {output}")
