"""
SlideForge Pipeline Tests
=========================
Basic tests for the SlideForge pipeline components.
"""

import sys
import json
from pathlib import Path

# Add parent paths
sys.path.insert(0, str(Path(__file__).parent.parent / "execution"))


def test_slide_builder():
    """Test the Slide Builder with mock data."""
    from build_slides import SlideBuilder

    # Load example data
    templates_dir = Path(__file__).parent.parent / "templates"

    with open(templates_dir / "example_template_dna.json") as f:
        template_data = json.load(f)

    with open(templates_dir / "example_lesson_content.json") as f:
        lesson_content = json.load(f)

    # Extract layouts from template DNA
    template_dna = template_data.get("layouts", [])

    # Build slides
    builder = SlideBuilder(
        template_dna,
        lesson_content,
        str(Path(__file__).parent.parent / ".tmp" / "test_slides")
    )
    slides = builder.build_slides()

    # Assertions
    assert len(slides) > 0, "Should generate at least one slide"

    for slide in slides:
        assert "slide_id" in slide, "Each slide should have an ID"
        assert "slide_type" in slide, "Each slide should have a type"
        assert "layout" in slide, "Each slide should have layout"
        assert "elements" in slide, "Each slide should have elements"

    print(f"[TEST PASSED] Slide Builder: Generated {len(slides)} slides")
    return True


def test_qa_validator():
    """Test the QA validator."""
    from qa_validator import QualityChecker

    # Create test slides
    test_slides = [
        {
            "slide_id": "test_001",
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
                    "content": "Test Title",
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

    checker = QualityChecker(test_slides)
    report = checker.run_all_checks()

    assert report.passed, "Valid slides should pass QA"
    assert report.total_checks > 0, "Should run at least one check"

    print(f"[TEST PASSED] QA Validator: {report.passed_checks}/{report.total_checks} checks passed")
    return True


def test_html_renderer():
    """Test the HTML renderer."""
    from render_html import HTMLRenderer

    test_slides = [
        {
            "slide_id": "render_test",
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
                    "content": "HTML Render Test",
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

    renderer = HTMLRenderer(str(Path(__file__).parent.parent / ".tmp" / "test_preview"))
    html = renderer.render_slides(test_slides)

    assert "<html" in html, "Should generate valid HTML"
    assert "HTML Render Test" in html, "Should include slide content"
    assert "#1A2B5C" in html, "Should include background colour"

    print("[TEST PASSED] HTML Renderer: Generated valid HTML")
    return True


def test_schema_validation():
    """Test JSON schema validation."""
    import jsonschema

    schema_dir = Path(__file__).parent.parent / "schema"

    # Load schemas
    with open(schema_dir / "slide_spec.json") as f:
        slide_schema = json.load(f)

    # Test valid slide
    valid_slide = {
        "slide_id": "test_slide",
        "slide_type": "title",
        "layout": {
            "width": 1920,
            "height": 1080,
            "background": {"type": "solid", "colour": "#FFFFFF"}
        },
        "elements": []
    }

    try:
        jsonschema.validate(valid_slide, slide_schema)
        print("[TEST PASSED] Schema Validation: Valid slide passes")
    except jsonschema.ValidationError as e:
        print(f"[TEST FAILED] Schema Validation: {e.message}")
        return False

    return True


def run_all_tests():
    """Run all tests."""
    print("=" * 60)
    print("SlideForge Test Suite")
    print("=" * 60)

    tests = [
        ("Slide Builder", test_slide_builder),
        ("QA Validator", test_qa_validator),
        ("HTML Renderer", test_html_renderer),
        ("Schema Validation", test_schema_validation),
    ]

    passed = 0
    failed = 0

    for name, test_fn in tests:
        print(f"\nRunning: {name}...")
        try:
            if test_fn():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"[TEST FAILED] {name}: {e}")
            failed += 1

    print("\n" + "=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)

    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
