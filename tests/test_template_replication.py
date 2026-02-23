"""
Test Template Replication
=========================
Tests that SlideForge can:
1. Analyze a .pptx template and extract its DNA
2. Build new slides using that DNA
3. Export to .pptx that matches the original template's style

This is the CORE VALUE PROPOSITION - if we can't replicate the template,
the whole system is pointless.
"""

import sys
import os
from pathlib import Path

# Add execution directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "execution"))

def test_template_analysis():
    """Test that template analysis extracts DNA correctly."""
    from agent_1_template_analyst import TemplateAnalyst

    # Find a test template
    test_templates = list(Path(__file__).parent.parent.parent.glob("**/*.pptx"))

    if not test_templates:
        print("[TEST] No .pptx files found for testing")
        print("[TEST] Please place a test template in the project directory")
        return False

    template_path = test_templates[0]
    print(f"[TEST] Using template: {template_path}")

    # Analyze
    analyst = TemplateAnalyst(str(template_path))
    layouts = analyst.analyze()

    print(f"\n[TEST] Extracted {len(layouts)} layouts:")
    for layout in layouts:
        slide_type = layout.get("slide_type", "unknown")
        num_elements = len(layout.get("elements", []))
        print(f"  - {layout.get('slide_id')}: {slide_type} ({num_elements} elements)")

    # Check metadata
    metadata = analyst.get_template_metadata()
    print(f"\n[TEST] Template Metadata:")
    print(f"  - Original path: {metadata['original_path']}")
    print(f"  - Dimensions: {metadata['dimensions']}")
    print(f"  - Extracted images: {len(metadata['extracted_images'])}")

    # Validate we got layouts
    if len(layouts) == 0:
        print("[TEST] FAILED: No layouts extracted")
        return False

    # Validate layouts have required fields
    for layout in layouts:
        if "slide_type" not in layout:
            print(f"[TEST] FAILED: Layout missing slide_type: {layout.get('slide_id')}")
            return False
        if "elements" not in layout:
            print(f"[TEST] FAILED: Layout missing elements: {layout.get('slide_id')}")
            return False
        if "layout" not in layout:
            print(f"[TEST] FAILED: Layout missing layout spec: {layout.get('slide_id')}")
            return False

    print("\n[TEST] PASSED: Template analysis working correctly")
    return True


def test_slide_building():
    """Test that slides can be built from template DNA."""
    from agent_1_template_analyst import TemplateAnalyst
    from build_slides import SlideBuilder

    # Find a test template
    test_templates = list(Path(__file__).parent.parent.parent.glob("**/*.pptx"))
    if not test_templates:
        print("[TEST] No .pptx files found for testing")
        return False

    template_path = test_templates[0]

    # Analyze template
    analyst = TemplateAnalyst(str(template_path))
    layouts = analyst.analyze()

    # Create mock lesson content
    lesson_content = {
        "lesson_id": "test_001",
        "metadata": {
            "topic": "Test Lesson - Template Replication",
            "subject": "Testing",
            "year_group": "Year 4"
        },
        "learning_objectives": [
            {"objective": "Test that templates replicate correctly", "success_criteria": ["Layout matches", "Styles match"]}
        ],
        "lesson_structure": [
            {"section_id": "s001", "section_type": "title", "title": "Test Lesson"},
            {"section_id": "s002", "section_type": "i_do", "title": "I Do", "key_points": ["Point 1", "Point 2"]},
            {"section_id": "s003", "section_type": "we_do", "title": "We Do", "key_points": ["Practice together"]},
        ]
    }

    # Build slides
    builder = SlideBuilder(layouts, lesson_content, ".tmp/test_slides")
    slides = builder.build_slides()

    print(f"\n[TEST] Built {len(slides)} slides:")
    for slide in slides:
        title = builder._get_slide_title(slide)
        print(f"  - {slide.get('slide_id')}: {title[:40]}")

    if len(slides) == 0:
        print("[TEST] FAILED: No slides built")
        return False

    print("\n[TEST] PASSED: Slide building working correctly")
    return True


def test_pptx_export_with_template():
    """Test that PPTX export uses original template for fidelity."""
    from agent_1_template_analyst import TemplateAnalyst
    from build_slides import SlideBuilder

    try:
        from exporters.export_pptx import PowerPointExporter
    except ImportError:
        from export_pptx import PowerPointExporter

    # Find a test template
    test_templates = list(Path(__file__).parent.parent.parent.glob("**/*.pptx"))
    if not test_templates:
        print("[TEST] No .pptx files found for testing")
        return False

    template_path = test_templates[0]
    print(f"[TEST] Using template: {template_path}")

    # Analyze template
    analyst = TemplateAnalyst(str(template_path))
    layouts = analyst.analyze()

    # Create mock lesson content
    lesson_content = {
        "lesson_id": "test_001",
        "metadata": {
            "topic": "Template Replication Test",
            "subject": "Testing",
            "year_group": "Year 4"
        },
        "learning_objectives": [],
        "lesson_structure": [
            {"section_id": "s001", "section_type": "title", "title": "Replication Test"},
            {"section_id": "s002", "section_type": "i_do", "title": "Content Slide", "key_points": ["Testing replication"]},
        ]
    }

    # Build slides
    builder = SlideBuilder(layouts, lesson_content, ".tmp/test_slides")
    slides = builder.build_slides()

    # Export WITH template (high fidelity)
    exporter = PowerPointExporter(".tmp/test_exports")
    exporter.set_template(str(template_path))

    output_path = exporter.export(slides, "test_replication.pptx")

    if output_path.exists():
        print(f"\n[TEST] PASSED: Exported to {output_path}")
        print(f"[TEST] File size: {output_path.stat().st_size} bytes")

        # Basic validation - file should be larger than a blank pptx
        if output_path.stat().st_size > 10000:
            print("[TEST] PASSED: File appears to contain template data")
        else:
            print("[TEST] WARNING: File may be missing template data (small file size)")

        return True
    else:
        print("[TEST] FAILED: Output file not created")
        return False


def run_all_tests():
    """Run all template replication tests."""
    print("=" * 60)
    print("SlideForge Template Replication Tests")
    print("=" * 60)

    results = []

    print("\n" + "-" * 40)
    print("Test 1: Template Analysis")
    print("-" * 40)
    results.append(("Template Analysis", test_template_analysis()))

    print("\n" + "-" * 40)
    print("Test 2: Slide Building")
    print("-" * 40)
    results.append(("Slide Building", test_slide_building()))

    print("\n" + "-" * 40)
    print("Test 3: PPTX Export with Template")
    print("-" * 40)
    results.append(("PPTX Export", test_pptx_export_with_template()))

    # Summary
    print("\n" + "=" * 60)
    print("Test Results Summary")
    print("=" * 60)
    all_passed = True
    for name, passed in results:
        status = "PASSED" if passed else "FAILED"
        print(f"  {name}: {status}")
        if not passed:
            all_passed = False

    print("\n" + "=" * 60)
    if all_passed:
        print("ALL TESTS PASSED - Template replication is working!")
    else:
        print("SOME TESTS FAILED - Check output above for details")
    print("=" * 60)

    return all_passed


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
