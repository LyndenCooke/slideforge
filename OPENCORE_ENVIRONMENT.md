# OpenCore Environment Specification
## SlideForge Parameters & Tool Definitions

This document defines the **parameters environment** for OpenCore (Jeff) to operate within SlideForge. OpenCore is the intelligent orchestrator that calls these tools - we provide the environment, it provides the intelligence.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         OPENCORE (BRAIN)                        │
│   - Understands user intent                                     │
│   - Decides which tools to call                                 │
│   - Handles conversation & context                              │
│   - Manages retries & error recovery                            │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    TOOL ENVIRONMENT (THIS FILE)                 │
│                                                                 │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐            │
│  │  Template    │ │  Curriculum  │ │    Slide     │            │
│  │  Analyst     │ │  Researcher  │ │   Builder    │            │
│  └──────────────┘ └──────────────┘ └──────────────┘            │
│                                                                 │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐            │
│  │   Quality    │ │    PPTX      │ │   Teacher    │            │
│  │   Checker    │ │   Exporter   │ │   Database   │            │
│  └──────────────┘ └──────────────┘ └──────────────┘            │
└─────────────────────────────────────────────────────────────────┘
```

---

## Tool Definitions

### 1. `analyze_template`

Extracts Template DNA from a PowerPoint file - the "vibe" (theme, fonts, colours, layout structure).

**Endpoint:** `POST /api/tools/analyze-template`

**Input Schema:**
```json
{
  "template_path": "string (file path or URL)",
  "teacher_id": "string",
  "extract_images": "boolean (default: true)"
}
```

**Output Schema:**
```json
{
  "success": true,
  "template_id": "tpl_abc123",
  "layouts": [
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
            "font_family": "Twinkl Cursive Looped",
            "font_size": 72,
            "font_weight": "bold",
            "font_colour": "#FFFFFF",
            "text_align": "centre"
          }
        }
      ]
    }
  ],
  "metadata": {
    "original_path": "/path/to/template.pptx",
    "dimensions": {"width": 1920, "height": 1080},
    "extracted_images": ["image1.png", "image2.jpg"],
    "theme_colours": ["#1A2B5C", "#FFFFFF", "#E63946"],
    "theme_fonts": ["Twinkl Cursive Looped", "Calibri"]
  }
}
```

**When to Call:**
- Teacher uploads a new template
- Teacher says "use my template" and we need to analyse it
- Teacher wants to update their template

---

### 2. `generate_lesson_content`

Generates curriculum-aligned lesson content using AI research.

**Endpoint:** `POST /api/tools/generate-content`

**Input Schema:**
```json
{
  "topic": "string (required)",
  "year_group": "string (e.g. 'Year 4')",
  "subject": "string (default: 'Mathematics')",
  "scheme_of_work": "string (e.g. 'White Rose Maths', 'National Curriculum')",
  "framework": "string (e.g. 'i_do_we_do_you_do', 'rosenshine', 'mastery')",
  "additional_instructions": "string (optional teacher notes)"
}
```

**Output Schema:**
```json
{
  "success": true,
  "lesson_id": "lesson_abc123",
  "metadata": {
    "topic": "Adding Fractions with Same Denominator",
    "subject": "Mathematics",
    "year_group": "Year 4",
    "scheme_of_work": "White Rose Maths",
    "framework": "i_do_we_do_you_do",
    "generated_at": "2026-02-24T10:30:00Z"
  },
  "learning_objectives": [
    {
      "objective": "Students will be able to add fractions with the same denominator",
      "success_criteria": [
        "I can identify the denominator in a fraction",
        "I can add the numerators when denominators match",
        "I can simplify my answer if needed"
      ]
    }
  ],
  "key_vocabulary": [
    {
      "term": "numerator",
      "definition": "The top number in a fraction - how many parts we have",
      "example": "In 3/4, the numerator is 3"
    }
  ],
  "lesson_structure": [
    {
      "section_id": "s001",
      "section_type": "title",
      "title": "Adding Fractions",
      "content": "Today we will learn about adding fractions...",
      "key_points": [],
      "timing_minutes": 2
    },
    {
      "section_id": "s002",
      "section_type": "i_do",
      "title": "I Do - Watch me add fractions",
      "content": "Teacher demonstrates adding 1/4 + 2/4...",
      "key_points": ["Keep the denominator the same", "Add only the numerators"],
      "teacher_notes": "Use fraction wall visual",
      "timing_minutes": 10
    }
  ],
  "differentiation": {
    "working_towards": ["Use concrete manipulatives", "Stick to unit fractions"],
    "expected": ["Add fractions up to tenths", "Begin simplifying"],
    "greater_depth": ["Add three or more fractions", "Mixed number challenges"]
  }
}
```

**When to Call:**
- Teacher requests a lesson on any topic
- Teacher asks to "create slides for..."
- After parsing a voice note that contains a lesson request

---

### 3. `build_slides`

Assembles slides by combining Template DNA with lesson content.

**Endpoint:** `POST /api/tools/build-slides`

**Input Schema:**
```json
{
  "template_dna": "object (from analyze_template) OR template_id string",
  "lesson_content": "object (from generate_lesson_content)",
  "output_dir": "string (optional)"
}
```

**Output Schema:**
```json
{
  "success": true,
  "slides": [
    {
      "slide_id": "slide_001",
      "slide_type": "title",
      "source_section": "s001",
      "layout": {
        "width": 1920,
        "height": 1080,
        "background": {"type": "solid", "colour": "#1A2B5C"}
      },
      "elements": [
        {
          "id": "title_el",
          "type": "text_box",
          "content": "Adding Fractions",
          "position": {"x": 100, "y": 380, "width": 1720, "height": 150},
          "style": {
            "font_family": "Twinkl Cursive Looped",
            "font_size": 72,
            "font_weight": "bold",
            "font_colour": "#FFFFFF"
          }
        }
      ]
    }
  ],
  "manifest": {
    "total_slides": 8,
    "sections_covered": ["title", "i_do", "we_do", "you_do", "plenary"],
    "generated_at": "2026-02-24T10:35:00Z"
  }
}
```

**When to Call:**
- After both template and content are ready
- Always call this before export

---

### 4. `validate_slides`

Runs QA checks on assembled slides.

**Endpoint:** `POST /api/tools/validate`

**Input Schema:**
```json
{
  "slides": "array (from build_slides)",
  "template_dna": "object (optional, for fidelity checks)",
  "lesson_content": "object (optional, for completeness checks)",
  "strict_mode": "boolean (default: false)"
}
```

**Output Schema:**
```json
{
  "success": true,
  "passed": true,
  "summary": {
    "total_checks": 8,
    "passed": 7,
    "warnings": 1,
    "failures": 0
  },
  "results": [
    {
      "check": "slide_count",
      "status": "pass",
      "message": "Slide count OK (8 slides)"
    },
    {
      "check": "text_overflow",
      "status": "warn",
      "message": "1 potential overflow issue",
      "details": {"warnings": ["Slide 3, body_el: 520 chars may overflow"]}
    }
  ],
  "recommendation": "proceed"
}
```

**When to Call:**
- After build_slides, before export
- Can be skipped if teacher says "just send it" or similar

---

### 5. `export_presentation`

Exports slides to final format (PPTX, PDF).

**Endpoint:** `POST /api/tools/export`

**Input Schema:**
```json
{
  "slides": "array (from build_slides)",
  "format": "string ('pptx' | 'pdf')",
  "template_path": "string (optional, for high-fidelity clone export)",
  "content_map": "array (optional, for clone-based export)",
  "filename": "string (optional)",
  "output_dir": "string (optional)"
}
```

**Output Schema:**
```json
{
  "success": true,
  "output_file": "/path/to/output/Adding_Fractions_20260224_103500.pptx",
  "format": "pptx",
  "file_size_bytes": 245678,
  "slides_count": 8,
  "method": "clone_based"
}
```

**When to Call:**
- After validation passes (or is skipped)
- Before sending file to teacher

---

### 6. `send_file`

Sends a file to the teacher via Telegram.

**Endpoint:** `POST /api/tools/send-file`

**Input Schema:**
```json
{
  "teacher_id": "string (Telegram chat ID)",
  "file_path": "string",
  "caption": "string (optional)",
  "parse_mode": "string ('Markdown' | 'HTML', optional)"
}
```

**Output Schema:**
```json
{
  "success": true,
  "message_id": 12345,
  "file_id": "BQACAgIAAxkB..."
}
```

**When to Call:**
- After export completes successfully
- To deliver the final slides to teacher

---

### 7. `send_message`

Sends a text message to the teacher.

**Endpoint:** `POST /api/tools/send-message`

**Input Schema:**
```json
{
  "teacher_id": "string (Telegram chat ID)",
  "text": "string",
  "parse_mode": "string ('Markdown' | 'HTML', optional)"
}
```

**Output Schema:**
```json
{
  "success": true,
  "message_id": 12346
}
```

**When to Call:**
- To provide status updates ("Generating your slides...")
- To ask clarifying questions
- To report errors

---

### 8. `get_teacher_profile`

Retrieves teacher's stored preferences and template.

**Endpoint:** `GET /api/tools/teacher/{teacher_id}`

**Output Schema:**
```json
{
  "teacher_id": "tg_123456789",
  "has_template": true,
  "template_id": "tpl_abc123",
  "template_path": "/storage/templates/tpl_abc123.pptx",
  "preferences": {
    "default_year_group": "Year 4",
    "default_subject": "Mathematics",
    "default_scheme": "White Rose Maths",
    "default_framework": "i_do_we_do_you_do",
    "export_format": "pptx"
  },
  "usage": {
    "lessons_generated": 42,
    "lessons_remaining": 8,
    "plan": "professional"
  }
}
```

**When to Call:**
- At start of any lesson request
- To check if teacher has a template
- To get defaults for content generation

---

### 9. `save_template`

Saves/updates a teacher's template after analysis.

**Endpoint:** `POST /api/tools/save-template`

**Input Schema:**
```json
{
  "teacher_id": "string",
  "template_path": "string (original file location)",
  "template_dna": "object (from analyze_template)"
}
```

**Output Schema:**
```json
{
  "success": true,
  "template_id": "tpl_abc123",
  "stored_path": "/storage/templates/tpl_abc123.pptx"
}
```

**When to Call:**
- After analyze_template completes
- When teacher uploads a new template

---

### 10. `parse_lesson_brief`

Parses a lesson request from natural language or voice.

**Endpoint:** `POST /api/tools/parse-brief`

**Input Schema:**
```json
{
  "text": "string (natural language request)",
  "voice_file_path": "string (optional, path to audio file)",
  "teacher_id": "string (for context lookup)"
}
```

**Output Schema:**
```json
{
  "success": true,
  "parsed": {
    "topic": "Adding Fractions with Same Denominator",
    "year_group": "Year 4",
    "subject": "Mathematics",
    "scheme_of_work": "White Rose Maths",
    "framework": "i_do_we_do_you_do",
    "additional_instructions": "Include visual fraction wall"
  },
  "confidence": 0.95,
  "original_text": "Can you make me slides for adding fractions for year 4, same denominator, use the fraction wall"
}
```

**When to Call:**
- When teacher sends a text message or voice note
- Before generate_lesson_content

---

## Environment Parameters

These are global settings OpenCore should be aware of:

```json
{
  "supported_subjects": [
    "Mathematics", "English", "Science", "History", "Geography",
    "Computing", "Art", "Music", "PE", "PSHE", "RE"
  ],

  "supported_year_groups": [
    "Reception", "Year 1", "Year 2", "Year 3", "Year 4",
    "Year 5", "Year 6", "Year 7", "Year 8", "Year 9",
    "Year 10", "Year 11", "Year 12", "Year 13"
  ],

  "supported_schemes": [
    "National Curriculum", "White Rose Maths", "Twinkl",
    "Oak National Academy", "Hamilton Trust"
  ],

  "supported_frameworks": [
    {"id": "i_do_we_do_you_do", "name": "I Do, We Do, You Do"},
    {"id": "rosenshine", "name": "Rosenshine's Principles"},
    {"id": "mastery", "name": "Mastery Learning"}
  ],

  "export_formats": ["pptx", "pdf"],

  "rate_limits": {
    "max_lessons_per_hour": 10,
    "max_lessons_per_day": 50
  },

  "defaults": {
    "subject": "Mathematics",
    "scheme_of_work": "National Curriculum",
    "framework": "i_do_we_do_you_do",
    "export_format": "pptx"
  }
}
```

---

## Typical Flows

### Flow 1: New Teacher Onboarding

```
1. Teacher sends: "/start" or "Hello"
2. OpenCore: send_message → Welcome, ask for template
3. Teacher uploads .pptx file
4. OpenCore: analyze_template → Extract DNA
5. OpenCore: save_template → Store for teacher
6. OpenCore: send_message → "Template saved! Ready to create lessons"
```

### Flow 2: Lesson Generation

```
1. Teacher sends: "Make slides for multiplying decimals year 5"
2. OpenCore: parse_lesson_brief → {topic, year_group, ...}
3. OpenCore: get_teacher_profile → Check template exists
4. OpenCore: send_message → "Generating your slides..."
5. OpenCore: generate_lesson_content → Lesson structure
6. OpenCore: build_slides → Assembled slides
7. OpenCore: validate_slides → QA check
8. OpenCore: export_presentation → PPTX file
9. OpenCore: send_file → Deliver to teacher
```

### Flow 3: Voice Note Request

```
1. Teacher sends voice note
2. OpenCore: parse_lesson_brief (with voice_file_path) → Transcribe + parse
3. OpenCore: send_message → Confirm understanding
4. [Continue with Flow 2 from step 3]
```

---

## Error Handling

Each tool returns errors in a consistent format:

```json
{
  "success": false,
  "error": {
    "code": "TEMPLATE_NOT_FOUND",
    "message": "No template found for this teacher",
    "recoverable": true,
    "suggestion": "Ask teacher to upload a template"
  }
}
```

**Common Error Codes:**
- `TEMPLATE_NOT_FOUND` - Teacher hasn't uploaded a template
- `INVALID_TEMPLATE` - Template file is corrupt or unsupported
- `CONTENT_GENERATION_FAILED` - AI content generation failed
- `EXPORT_FAILED` - Could not create output file
- `RATE_LIMITED` - Teacher has exceeded usage limits
- `NETWORK_ERROR` - External API unavailable

**Recovery Strategies:**
- `recoverable: true` → OpenCore should retry or ask user
- `recoverable: false` → OpenCore should apologise and escalate

---

## Implementation Status

| Tool | Python Function | API Endpoint | Status |
|------|----------------|--------------|--------|
| analyze_template | `TemplateAnalyst.analyze()` | Pending | ✅ Ready |
| generate_lesson_content | `generate_lesson_content()` | Pending | ✅ Ready |
| build_slides | `SlideBuilder.build_slides()` | Pending | ✅ Ready |
| validate_slides | `QualityChecker.run_all_checks()` | Pending | ✅ Ready |
| export_presentation | `PowerPointExporter.export()` | Pending | ✅ Ready |
| send_file | `send_file_to_telegram()` | Pending | ✅ Ready |
| send_message | `send_message_to_telegram()` | Pending | ✅ Ready |
| get_teacher_profile | - | Pending | 🔧 Needs DB |
| save_template | - | Pending | 🔧 Needs DB |
| parse_lesson_brief | - | Pending | 🔧 Needs AI |

---

## Next Steps

1. **Wrap existing functions as API endpoints** - Create `/api/tools/*` routes
2. **Add database layer** - Teacher profiles, template storage
3. **OpenCore integration** - Register tools with OpenCore's tool registry
4. **Test flows** - End-to-end testing with OpenCore calling tools

---

*This environment is designed for OpenCore to operate within. We build the tools, OpenCore provides the intelligence.*
