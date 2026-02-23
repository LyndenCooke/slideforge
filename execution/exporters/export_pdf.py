"""
PDF Exporter for SlideForge
===========================
Converts Slide Specification JSON to PDF via HTML rendering.

Process:
1. Render slides to HTML using HTMLRenderer
2. Use Playwright to capture each slide as PDF
3. Merge into single PDF document
"""

import json
import asyncio
from typing import List, Dict, Any, Optional
from pathlib import Path
import sys

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))
from render_html import HTMLRenderer


class PDFExporter:
    """
    Export slides to PDF using Playwright headless browser.
    """

    def __init__(self, output_dir: str = ".tmp/exports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.renderer = HTMLRenderer()

    async def export(
        self,
        slides: List[Dict[str, Any]],
        output_filename: str = "presentation.pdf"
    ) -> Optional[Path]:
        """
        Export slides to PDF.

        Args:
            slides: List of slide specifications
            output_filename: Output PDF filename

        Returns:
            Path to the generated PDF or None if failed
        """
        print(f"[PDF Exporter] Generating PDF with {len(slides)} slides...")

        try:
            from playwright.async_api import async_playwright
        except ImportError:
            print("[PDF Exporter] Error: playwright not installed")
            print("  Run: pip install playwright && playwright install chromium")
            return self._fallback_export(slides, output_filename)

        output_path = self.output_dir / output_filename

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch()
                context = await browser.new_context()

                # Generate individual slide PDFs
                pdf_pages = []

                for i, slide in enumerate(slides):
                    print(f"  -> Rendering slide {i + 1}/{len(slides)}...")

                    # Render single slide to HTML
                    html = self.renderer.render_single_slide(slide)

                    # Create page and set content
                    page = await context.new_page()

                    # Set viewport to slide dimensions
                    layout = slide.get("layout", {})
                    width = layout.get("width", 1920)
                    height = layout.get("height", 1080)

                    await page.set_viewport_size({
                        "width": width,
                        "height": height
                    })

                    await page.set_content(html, wait_until="networkidle")

                    # Wait for fonts to load
                    await page.wait_for_timeout(500)

                    # Generate PDF for this slide
                    slide_pdf = await page.pdf(
                        width=f"{width}px",
                        height=f"{height}px",
                        print_background=True,
                        margin={"top": "0", "right": "0", "bottom": "0", "left": "0"}
                    )

                    pdf_pages.append(slide_pdf)
                    await page.close()

                await browser.close()

                # Merge PDFs
                merged_pdf = await self._merge_pdfs(pdf_pages)

                with open(output_path, "wb") as f:
                    f.write(merged_pdf)

                print(f"[PDF Exporter] PDF saved to: {output_path}")
                return output_path

        except Exception as e:
            print(f"[PDF Exporter] Error: {e}")
            return self._fallback_export(slides, output_filename)

    async def _merge_pdfs(self, pdf_pages: List[bytes]) -> bytes:
        """
        Merge multiple PDF pages into a single PDF.

        For simplicity, if only one page, return it directly.
        For multiple pages, we use pypdf or fall back to concatenation.
        """
        if len(pdf_pages) == 1:
            return pdf_pages[0]

        try:
            from pypdf import PdfWriter, PdfReader
            from io import BytesIO

            writer = PdfWriter()

            for pdf_bytes in pdf_pages:
                reader = PdfReader(BytesIO(pdf_bytes))
                for page in reader.pages:
                    writer.add_page(page)

            output = BytesIO()
            writer.write(output)
            return output.getvalue()

        except ImportError:
            # Fallback: just return first page with warning
            print("[PDF Exporter] Warning: pypdf not installed, only exporting first slide")
            return pdf_pages[0]

    def _fallback_export(
        self,
        slides: List[Dict[str, Any]],
        output_filename: str
    ) -> Optional[Path]:
        """
        Fallback: Generate HTML that can be printed to PDF.
        """
        print("[PDF Exporter] Using HTML fallback (print to PDF manually)")

        # Generate print-friendly HTML
        html = self._generate_print_html(slides)

        html_path = self.output_dir / output_filename.replace(".pdf", "_print.html")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html)

        print(f"[PDF Exporter] Print-ready HTML saved to: {html_path}")
        print("  Open in browser and use Print -> Save as PDF")
        return html_path

    def _generate_print_html(self, slides: List[Dict[str, Any]]) -> str:
        """Generate print-optimized HTML."""
        slides_html = "\n".join(
            self._render_slide_for_print(slide, i)
            for i, slide in enumerate(slides)
        )

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>SlideForge Presentation</title>
    <style>
        @page {{
            size: 1920px 1080px;
            margin: 0;
        }}

        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: 'Segoe UI', 'Calibri', Arial, sans-serif;
        }}

        .slide {{
            position: relative;
            width: 1920px;
            height: 1080px;
            page-break-after: always;
            overflow: hidden;
        }}

        .slide:last-child {{
            page-break-after: auto;
        }}

        .element {{
            position: absolute;
            overflow: hidden;
            word-wrap: break-word;
        }}

        @media print {{
            body {{
                -webkit-print-color-adjust: exact;
                print-color-adjust: exact;
            }}
        }}
    </style>
</head>
<body>
{slides_html}
</body>
</html>"""

    def _render_slide_for_print(self, slide: Dict[str, Any], index: int) -> str:
        """Render a slide optimized for print."""
        layout = slide.get("layout", {})
        width = layout.get("width", 1920)
        height = layout.get("height", 1080)

        bg = layout.get("background", {})
        bg_style = ""
        if bg.get("type") == "solid":
            bg_style = f"background-color: {bg.get('colour', '#FFFFFF')};"
        elif bg.get("type") == "image" and bg.get("image_url"):
            bg_style = f"background-image: url('{bg['image_url']}'); background-size: cover;"

        elements_html = "\n".join(
            self._render_element_for_print(el)
            for el in slide.get("elements", [])
        )

        return f"""    <div class="slide" style="width: {width}px; height: {height}px; {bg_style}">
{elements_html}
    </div>"""

    def _render_element_for_print(self, element: Dict[str, Any]) -> str:
        """Render an element for print."""
        pos = element.get("position", {})
        style = element.get("style", {})
        el_type = element.get("type", "text_box")
        content = element.get("content", "")

        # Position CSS
        css = f"left: {pos.get('x', 0)}px; top: {pos.get('y', 0)}px; "
        css += f"width: {pos.get('width', 100)}px; height: {pos.get('height', 100)}px; "

        # Style CSS
        if style.get("font_family"):
            css += f"font-family: '{style['font_family']}', sans-serif; "
        if style.get("font_size"):
            css += f"font-size: {style['font_size']}px; "
        if style.get("font_weight") == "bold":
            css += "font-weight: 700; "
        if style.get("font_colour"):
            css += f"color: {style['font_colour']}; "
        if style.get("text_align"):
            align = style["text_align"]
            if align == "centre":
                align = "center"
            css += f"text-align: {align}; "
        if style.get("fill_colour"):
            css += f"background-color: {style['fill_colour']}; "

        # Handle content
        if isinstance(content, str):
            content = content.replace("\\n", "<br>")

        if el_type == "text_box":
            return f'        <div class="element" style="{css}">{content}</div>'
        elif el_type == "image":
            src = element.get("source", "")
            alt = element.get("alt_text", "")
            if src:
                return f'        <img class="element" src="{src}" alt="{alt}" style="{css}">'
            else:
                return f'        <div class="element" style="{css} background: #eee; display: flex; align-items: center; justify-content: center;">[Image]</div>'
        elif el_type == "shape":
            return f'        <div class="element" style="{css}"></div>'
        else:
            return f'        <div class="element" style="{css}">{content}</div>'


async def export_to_pdf(
    slides_path: str,
    output_path: str = "presentation.pdf"
) -> Optional[Path]:
    """
    Convenience function to export slides from JSON to PDF.

    Args:
        slides_path: Path to slides JSON file
        output_path: Output PDF path

    Returns:
        Path to generated PDF or None
    """
    with open(slides_path, "r", encoding="utf-8") as f:
        slides = json.load(f)

    if isinstance(slides, dict):
        slides = [slides]

    exporter = PDFExporter()
    return await exporter.export(slides, output_path)


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        asyncio.run(export_to_pdf(sys.argv[1]))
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
                        "content": "PDF Export Demo",
                        "position": {"x": 100, "y": 400, "width": 1720, "height": 150},
                        "style": {
                            "font_family": "Calibri",
                            "font_size": 72,
                            "font_weight": "bold",
                            "font_colour": "#FFFFFF",
                            "text_align": "centre"
                        }
                    }
                ]
            }
        ]

        async def demo():
            exporter = PDFExporter()
            await exporter.export(sample_slides, "demo.pdf")

        asyncio.run(demo())
