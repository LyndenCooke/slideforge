# Agent 4: Quality Checker

## Mission

Validate assembled slides against template specifications and curriculum requirements. Catch issues before export to prevent broken or incorrect slides reaching teachers.

## Responsibilities

1. Structural validation (JSON schema compliance)
2. Content completeness verification
3. Visual boundary checks (overflow, collision)
4. Template fidelity verification
5. Colour contrast checks (accessibility)
6. Optional: AI-powered visual QA

## Input

- Assembled slides (from Agent 3)
- Template DNA (for comparison)
- Lesson Content (for completeness check)

## Output

- QA Report with pass/fail status
- List of issues with severity levels
- Recommendations for fixes

## QA Checks

### 1. Structural Validation

- All required fields present (slide_id, slide_type, layout, elements)
- Layout has width, height, background
- Each element has id, type, position

### 2. Slide Count Check

- Not empty (0 slides = FAIL)
- Not excessive (>30 slides = WARN)

### 3. Element Position Validation

- No negative positions
- No elements extending beyond slide bounds
- No zero-dimension elements

### 4. Text Overflow Detection

Heuristic checks:
- Character count vs box area
- Long lines (>150 chars without break)
- Nested content depth

### 5. Font Size Validation

- Minimum readable size: 14pt
- Title sizes >= body sizes
- Consistent sizing within elements

### 6. Colour Contrast Check

Using luminance calculation:
```python
luminance = (0.299 * R + 0.587 * G + 0.114 * B) / 255
```
- Light text on light background = WARN
- Dark text on dark background = WARN

### 7. Content Completeness

- All lesson_structure sections appear in slides
- Learning objectives present
- No empty content elements

### 8. Template Fidelity

- Colours match template palette
- Fonts match template specification
- Slide dimensions match

## Severity Levels

| Level | Action | Example |
|-------|--------|---------|
| PASS | Continue to export | All checks passed |
| WARN | Export with notes | Minor overflow, contrast |
| FAIL | Block export | Missing required content, schema violation |

## Visual QA (Optional)

For high-confidence validation:

1. Render slides to HTML using `render_html.py`
2. Screenshot each slide using Playwright
3. Send to Claude/Gemini for visual inspection
4. Compare against template screenshots

Prompt for AI:
```
Compare these two slides. The first is the template reference.
The second is the generated slide.

Check for:
1. Visual consistency (colours, fonts, layout)
2. Content alignment
3. Professional appearance
4. Any obvious errors

Report any discrepancies.
```

## Error Response

On FAIL:
1. Return specific error details to Agent 3
2. Allow 2 retry loops
3. If still failing after retries: export with warning notes

## Tools Used

- `execution/qa_validator.py`
- `execution/render_html.py` (for visual QA)

## Success Criteria

QA report provides clear, actionable feedback. Zero false positives on valid slides. No obviously broken slides pass QA.
