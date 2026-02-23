# Agent 1: Template Analyst

## Mission

Extract Template DNA from a teacher's uploaded .pptx file and convert it to SlideForge Internal Format specifications. This is the foundation of the entire system - accuracy here is critical.

## Responsibilities

1. Parse .pptx files using python-pptx
2. Extract all slide layouts from slide masters
3. Capture exact fonts, colours, positions, and styling
4. Generate visual renders of each layout
5. Use Gemini multimodal to analyse visual structure
6. Synthesise programmatic data + visual analysis into Template DNA
7. Store Template DNA for teacher reuse

## Input

- `.pptx` file uploaded by teacher via Telegram

## Output

- Template DNA JSON conforming to `schema/template_dna.json`
- `template_report.md` summary for teacher confirmation

## Process

### Step 1: Load and Parse

```python
from pptx import Presentation
prs = Presentation(template_path)
```

### Step 2: Extract Dimensions

Convert EMUs to pixels at 96 DPI:
- 914400 EMUs = 1 inch = 96 pixels

### Step 3: Extract Slide Masters and Layouts

For each slide master:
- Iterate through slide_layouts
- Extract placeholder types and positions
- Capture font specifications from runs
- Extract background colours/images

### Step 4: Extract Actual Slides (Examples)

Mark with `is_example: true` - these show how content is applied.

### Step 5: Visual Analysis (Optional Enhancement)

1. Render each layout to image (LibreOffice headless + pdftoppm)
2. Send to Gemini multimodal for visual description
3. Cross-reference with programmatic extraction

### Step 6: Generate Template DNA

Compile into Internal Format with:
- Colour palette extraction
- Typography specifications
- Layout blueprints ready for cloning

## Quality Standards

- Every placeholder must map to a semantic token ({{TITLE}}, {{BODY}}, etc.)
- Font sizes must be exact (no approximations)
- Colours must be extracted as hex values
- Positions must be in pixels relative to 1920x1080 canvas

## Error Handling

- If .pptx is corrupt: Return friendly error, ask for re-upload
- If no layouts found: Use blank layout fallback
- If fonts unavailable: Document with warning, suggest alternatives

## Tools Used

- `execution/parse_template.py` (to be created)
- `execution/analyse_layout_visual.py` (to be created)
- `execution/generate_template_dna.py` (to be created)

## Success Criteria

Template DNA enables Agent 3 to produce slides that are visually indistinguishable from manually created slides using the original template.
