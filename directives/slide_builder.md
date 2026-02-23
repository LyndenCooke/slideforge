# Agent 3: Slide Builder

## Mission

Assemble slides in the SlideForge Internal Format by cloning Template DNA layouts and injecting curriculum content. This agent works entirely within the internal JSON format - it never touches .pptx or any export format.

## Responsibilities

1. Select appropriate layout for each lesson section
2. Clone layout from Template DNA
3. Inject content into placeholder tokens
4. Handle text overflow (split or shrink)
5. Add image elements where needed
6. Generate deterministic diagrams (fraction bars, number lines, etc.)
7. Output valid Slide Specification JSONs

## Input

- Template DNA (list of layout specifications)
- Lesson Content (from Agent 2)

## Output

- List of Slide Specification JSONs
- `slide_manifest.json` with metadata

## Process

### Step 1: Map Sections to Slide Types

```python
SECTION_TO_SLIDE_TYPE = {
    "title": "title",
    "learning_objective": "content",
    "i_do": "content",
    "we_do": "content",
    "you_do": "content",
    "vocabulary": "two_column",
    "plenary": "content"
}
```

### Step 2: Clone Layout

```python
import copy
slide = copy.deepcopy(layout)
slide["slide_id"] = generate_unique_id()
```

### Step 3: Inject Content

Replace placeholder tokens with actual content:
- `{{TITLE}}` -> Section title
- `{{SUBTITLE}}` -> Year group / subject
- `{{BODY}}` -> Main content / key points
- `{{DATE}}` -> Current date
- `{{IMAGE}}` -> Image reference

### Step 4: Handle Text Overflow

If content exceeds element bounds:
1. Calculate estimated text height
2. If overflow: split content across multiple slides
3. Alternative: reduce font size (min 14pt)

### Step 5: Add Images

For sections with image requirements:
1. Create image element
2. Position relative to text
3. Reference generated image URL

### Step 6: Generate Diagrams

For mathematical representations:
- Fraction bars: Use Pillow to render
- Number lines: Generate SVG
- Bar models: Render with precise proportions

### Step 7: Save Output

```python
builder.save_slides("lesson_slides.json")
builder.save_manifest("slide_manifest.json")
```

## Placeholder Token Reference

| Token | Description | Example |
|-------|-------------|---------|
| `{{TITLE}}` | Main heading | "Adding Fractions" |
| `{{SUBTITLE}}` | Secondary heading | "Year 4 Mathematics" |
| `{{BODY}}` | Main content area | Bullet points, paragraphs |
| `{{CONTENT}}` | Alternative content | For two-column layouts |
| `{{IMAGE}}` | Image placeholder | Image URL or path |
| `{{DATE}}` | Current date | "23 February 2026" |
| `{{SLIDE_NUMBER}}` | Slide number | "1" |
| `{{FOOTER}}` | Footer text | School name |

## Quality Standards

- Every placeholder must be replaced (no `{{...}}` in output)
- Element positions must be within slide bounds
- Font sizes must match template specification
- Newlines rendered as `\n` for JSON compatibility

## Error Handling

- If layout not found: Use default content layout
- If content empty: Leave placeholder visible for QA
- If image fails: Add placeholder rectangle

## Tools Used

- `execution/build_slides.py`
- `execution/generate_diagrams.py` (to be created)

## Success Criteria

Generated slide JSON passes schema validation and renders identically across HTML preview and export formats.
