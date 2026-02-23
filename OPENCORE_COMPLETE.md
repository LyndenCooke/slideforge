# SlideForge - Complete System Reference for OpenCore

This document contains **everything OpenCore needs** to operate as the intelligent orchestrator within SlideForge. Read this once to understand the system, then use the tools to execute actions.

---

## 1. What is SlideForge?

SlideForge is an AI-powered lesson slide generator for UK teachers. Teachers provide:
1. A **template** (.pptx file with their school's branding, fonts, colors)
2. A **lesson request** (topic, year group, subject)

SlideForge produces:
- Curriculum-aligned lesson content
- Slides assembled in the teacher's template style
- Exported as .pptx file delivered via Telegram or web download

**Your role as OpenCore:** Be the brain that coordinates the pipeline. Understand teacher requests, call the right tools in sequence, handle errors, and deliver results.

---

## 2. User Channels

### 2.1 Telegram (via OpenCore/Jeff)
Teachers message the Telegram bot with:
- Voice notes describing lessons
- Text messages like "make slides for adding fractions year 4"
- PowerPoint uploads (their templates)

OpenCore receives these and calls SlideForge tools.

### 2.2 Web App (React Frontend)
Teachers use the web interface at `http://localhost:5173`:
- Fill out a form with topic, year group, subject
- Click "Generate Slides"
- Poll for completion, then download

The frontend calls the API directly - OpenCore is not involved in web requests (unless we integrate it).

---

## 3. API Endpoints

Base URL: `http://localhost:5000` (or ngrok public URL when running)

### 3.1 OpenCore Tool Endpoints

These are YOUR primary tools:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/tools/list` | GET | List all available tools |
| `/api/tools/call` | POST | Universal tool caller |
| `/api/tools/analyze-template` | POST | Extract Template DNA from .pptx |
| `/api/tools/generate-content` | POST | Generate curriculum content |
| `/api/tools/build-slides` | POST | Assemble slides |
| `/api/tools/validate` | POST | QA check slides |
| `/api/tools/export` | POST | Export to PPTX/PDF |
| `/api/tools/parse-brief` | POST | Parse natural language request |
| `/api/tools/send-message` | POST | Send Telegram message |
| `/api/tools/send-file` | POST | Send file via Telegram |

### 3.2 Universal Tool Caller

The simplest way to call any tool:

```http
POST /api/tools/call
Content-Type: application/json

{
  "tool": "generate_lesson_content",
  "parameters": {
    "topic": "Adding fractions with same denominator",
    "year_group": "Year 4",
    "subject": "Mathematics"
  }
}
```

Response:
```json
{
  "success": true,
  "lesson_content": {...},
  "sections_count": 6,
  "objectives_count": 2
}
```

### 3.3 Legacy Endpoints (still work)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/lesson-request` | POST | Original webhook from Telegram |
| `/api/generate` | POST | Web app slide generation |
| `/api/download/{job_id}` | GET | Download completed file |
| `/job/{job_id}` | GET | Check job status |
| `/health` | GET | Health check |
| `/api/subjects` | GET | Get supported subjects/year groups |
| `/api/pricing` | GET | Get pricing info |

---

## 4. Tool Definitions

### Tool 1: `analyze_template`

**Purpose:** Extract Template DNA from a PowerPoint file - the "vibe" (theme, fonts, colours, layout structure).

**Input:**
```json
{
  "template_path": "/path/to/template.pptx",
  "teacher_id": "tg_123456789",
  "extract_images": true
}
```

**Output:**
```json
{
  "success": true,
  "template_id": "tpl_tg_123456789_20260224103000",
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
            "font_colour": "#FFFFFF"
          }
        }
      ]
    }
  ],
  "metadata": {
    "original_path": "/path/to/template.pptx",
    "dimensions": {"width": 1920, "height": 1080},
    "theme_colours": ["#1A2B5C", "#FFFFFF"],
    "theme_fonts": ["Twinkl Cursive Looped", "Calibri"]
  }
}
```

**When to use:** Teacher uploads a new template or updates existing one.

---

### Tool 2: `generate_lesson_content`

**Purpose:** Generate curriculum-aligned lesson content using AI research.

**Input:**
```json
{
  "topic": "Adding fractions with same denominator",
  "year_group": "Year 4",
  "subject": "Mathematics",
  "scheme_of_work": "White Rose Maths",
  "framework": "i_do_we_do_you_do",
  "additional_instructions": ""
}
```

**Output:**
```json
{
  "success": true,
  "lesson_content": {
    "lesson_id": "lesson_abc123",
    "metadata": {
      "topic": "Adding fractions with same denominator",
      "subject": "Mathematics",
      "year_group": "Year 4"
    },
    "learning_objectives": [
      {
        "objective": "Students will be able to add fractions with the same denominator",
        "success_criteria": ["I can identify the denominator", "I can add numerators"]
      }
    ],
    "key_vocabulary": [
      {"term": "numerator", "definition": "The top number", "example": "In 3/4, the numerator is 3"}
    ],
    "lesson_structure": [
      {"section_id": "s001", "section_type": "title", "title": "Adding Fractions"},
      {"section_id": "s002", "section_type": "i_do", "title": "I Do", "key_points": ["..."]},
      {"section_id": "s003", "section_type": "we_do", "title": "We Do", "key_points": ["..."]},
      {"section_id": "s004", "section_type": "you_do", "title": "You Do", "key_points": ["..."]}
    ],
    "differentiation": {
      "working_towards": ["Use concrete manipulatives"],
      "expected": ["Standard worksheet"],
      "greater_depth": ["Mixed number challenges"]
    }
  }
}
```

**When to use:** After parsing the lesson request, before building slides.

---

### Tool 3: `build_slides`

**Purpose:** Assemble slides by combining Template DNA with lesson content.

**Input:**
```json
{
  "template_dna": [...],  // From analyze_template
  "lesson_content": {...}  // From generate_lesson_content
}
```

**Output:**
```json
{
  "success": true,
  "slides": [
    {
      "slide_id": "slide_001",
      "slide_type": "title",
      "layout": {...},
      "elements": [
        {"id": "title_el", "type": "text_box", "content": "Adding Fractions", ...}
      ]
    }
  ],
  "slides_count": 8
}
```

**When to use:** After both template DNA and lesson content are ready.

---

### Tool 4: `validate_slides`

**Purpose:** Run QA checks on assembled slides.

**Input:**
```json
{
  "slides": [...],
  "template_dna": [...],
  "lesson_content": {...},
  "strict_mode": false
}
```

**Output:**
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
  "recommendation": "proceed"
}
```

**When to use:** After build_slides, before export. Can be skipped if teacher says "just send it".

---

### Tool 5: `export_presentation`

**Purpose:** Export slides to final format (PPTX or PDF).

**Input:**
```json
{
  "slides": [...],
  "format": "pptx",
  "template_path": "/path/to/original.pptx",
  "filename": "Adding_Fractions_Y4"
}
```

**Output:**
```json
{
  "success": true,
  "output_file": "/path/to/exports/Adding_Fractions_Y4.pptx",
  "format": "pptx",
  "file_size_bytes": 245678,
  "slides_count": 8
}
```

**When to use:** After validation passes.

---

### Tool 6: `send_file`

**Purpose:** Send a file to teacher via Telegram.

**Input:**
```json
{
  "teacher_id": "123456789",
  "file_path": "/path/to/output.pptx",
  "caption": "✅ Your slides are ready!"
}
```

**Output:**
```json
{
  "success": true,
  "message_id": 12345,
  "file_id": "BQACAgIAAxkB..."
}
```

---

### Tool 7: `send_message`

**Purpose:** Send a text message to teacher via Telegram.

**Input:**
```json
{
  "teacher_id": "123456789",
  "text": "🎯 Generating slides for: Adding Fractions\n\nThis may take a minute...",
  "parse_mode": "Markdown"
}
```

---

### Tool 8: `parse_lesson_brief`

**Purpose:** Parse natural language request into structured parameters.

**Input:**
```json
{
  "text": "Can you make slides for multiplying decimals year 5 using white rose",
  "teacher_id": "123456789"
}
```

**Output:**
```json
{
  "success": true,
  "parsed": {
    "topic": "Multiplying decimals",
    "year_group": "Year 5",
    "subject": "Mathematics",
    "scheme_of_work": "White Rose Maths",
    "framework": "i_do_we_do_you_do"
  },
  "confidence": 0.9
}
```

---

## 5. Typical Flows

### Flow A: New Teacher Onboarding

```
1. Teacher sends: "Hello" or "/start"
2. OpenCore: send_message → "Welcome! Upload your PowerPoint template to get started."
3. Teacher uploads: template.pptx
4. OpenCore: analyze_template → Extract DNA
5. OpenCore: send_message → "Template saved! Found 3 layouts. Ready to create lessons."
```

### Flow B: Lesson Generation

```
1. Teacher sends: "Make slides for adding fractions year 4"
2. OpenCore: parse_lesson_brief → {topic: "adding fractions", year_group: "Year 4", ...}
3. OpenCore: send_message → "🎯 Generating slides for: Adding Fractions..."
4. OpenCore: generate_lesson_content → Full lesson structure
5. OpenCore: build_slides → Assembled slides
6. OpenCore: validate_slides → QA check
7. OpenCore: export_presentation → PPTX file
8. OpenCore: send_file → Deliver to teacher
9. OpenCore: send_message → "✅ Done! 8 slides ready."
```

### Flow C: Voice Note

```
1. Teacher sends: [voice note]
2. OpenCore: parse_lesson_brief (with audio transcription) → Structured request
3. OpenCore: send_message → "I heard: 'Adding fractions year 4'. Generating..."
4. Continue with Flow B from step 4
```

---

## 6. Environment Parameters

### Supported Values

```json
{
  "subjects": [
    "Mathematics", "English", "Science", "History", "Geography",
    "Computing", "Art", "Music", "PE", "PSHE", "RE"
  ],

  "year_groups": [
    "Reception", "Year 1", "Year 2", "Year 3", "Year 4", "Year 5", "Year 6",
    "Year 7", "Year 8", "Year 9", "Year 10", "Year 11", "Year 12", "Year 13"
  ],

  "schemes_of_work": [
    "National Curriculum", "White Rose Maths", "Twinkl",
    "Oak National Academy", "Hamilton Trust"
  ],

  "frameworks": [
    {"id": "i_do_we_do_you_do", "name": "I Do, We Do, You Do"},
    {"id": "rosenshine", "name": "Rosenshine's Principles"},
    {"id": "mastery", "name": "Mastery Learning"}
  ],

  "export_formats": ["pptx", "pdf"],

  "defaults": {
    "subject": "Mathematics",
    "scheme_of_work": "National Curriculum",
    "framework": "i_do_we_do_you_do",
    "export_format": "pptx"
  }
}
```

### Rate Limits

- Max 10 lessons per teacher per hour
- Max 50 lessons per teacher per day

---

## 7. Error Handling

All tools return errors in this format:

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

### Common Error Codes

| Code | Meaning | What to do |
|------|---------|------------|
| `TEMPLATE_NOT_FOUND` | Teacher hasn't uploaded template | Ask them to upload one |
| `INVALID_TEMPLATE` | Template file is corrupt | Ask for a different file |
| `CONTENT_GENERATION_FAILED` | AI content generation failed | Retry or simplify topic |
| `EXPORT_FAILED` | Could not create output file | Retry or check disk space |
| `RATE_LIMITED` | Usage limits exceeded | Tell teacher to wait |
| `NETWORK_ERROR` | External API unavailable | Retry after delay |

### Recovery Strategies

- `recoverable: true` → Retry or ask user for clarification
- `recoverable: false` → Apologise and suggest alternatives

---

## 8. Frontend Reference

The web app (React) lives at `slideforge-app/` and connects to the same API.

### Key Components

| Component | Purpose |
|-----------|---------|
| `GenerateModal.jsx` | Main slide generation form |
| `Pricing.jsx` | Shows pricing tiers |
| `Hero.jsx` | Landing page hero |
| `Features.jsx` | Feature showcase |

### Frontend API Calls

The frontend uses these endpoints (NOT the tool endpoints):

```javascript
// Generate slides
POST /api/generate
{brief, year_group, subject, format}

// Poll job status
GET /job/{job_id}

// Download file
GET /api/download/{job_id}

// Get options
GET /api/subjects
GET /api/pricing
```

### Pricing Tiers

| Plan | Price | Tokens | Features |
|------|-------|--------|----------|
| Starter | £5 | 10 | 1 template, basic formatting |
| Professional | £20 | 50 | 3 templates, priority, follow-on lessons |
| School | Custom | Unlimited | Department-wide, invoice billing |

---

## 9. File Structure

```
slideforge/
├── execution/
│   ├── openclaw_adapter.py      # Flask API server with all endpoints
│   ├── opencore_tools.py        # Tool implementations for OpenCore
│   ├── orchestrate_pipeline.py  # Legacy orchestrator (bypassed by OpenCore)
│   ├── agent_1_template_analyst.py
│   ├── generate_lesson_content.py
│   ├── build_slides.py
│   ├── qa_validator.py
│   └── exporters/
│       ├── export_pptx.py
│       └── export_pdf.py
├── directives/                   # Agent documentation
├── .tmp/                         # Temporary files, exports
└── OPENCORE_COMPLETE.md         # This file

slideforge-app/
├── src/
│   ├── App.jsx
│   ├── components/
│   │   ├── GenerateModal.jsx
│   │   ├── Pricing.jsx
│   │   └── ...
│   └── services/
│       └── api.js               # API client
└── package.json
```

---

## 10. Quick Start

### Start the API Server

```bash
cd slideforge/execution
python openclaw_adapter.py
```

This starts the server on `http://localhost:5000`.

### Test a Tool Call

```bash
curl -X POST http://localhost:5000/api/tools/call \
  -H "Content-Type: application/json" \
  -d '{"tool": "parse_lesson_brief", "parameters": {"text": "fractions year 4"}}'
```

### List Available Tools

```bash
curl http://localhost:5000/api/tools/list
```

---

## 11. What OpenCore Should Know

1. **You are the brain.** The tools do the work. You decide what to call and when.

2. **Always acknowledge first.** When a teacher sends a request, send a message confirming you're working on it.

3. **Handle errors gracefully.** If a tool fails, try to recover or explain what went wrong.

4. **Template first.** If a teacher hasn't uploaded a template, ask them to before generating slides.

5. **Keep it conversational.** Teachers are busy. Be helpful, concise, and friendly.

6. **Use the right tool.** Don't try to do things manually - call the tools.

---

## 12. Example Conversations

### Example 1: First-time teacher
```
Teacher: Hello
OpenCore: 👋 Welcome to SlideForge! I create lesson slides that match your school's style.

To get started, please upload a PowerPoint template (.pptx) that shows your school's branding - I'll learn your fonts, colours, and layout.

Teacher: [uploads template.pptx]
OpenCore: [calls analyze_template]
OpenCore: ✅ Template saved! I found 3 slide layouts with your school colours (#1A2B5C, #FFFFFF) and fonts (Twinkl Cursive Looped).

Now you can request lessons like: "Make slides for adding fractions Year 4"
```

### Example 2: Lesson request
```
Teacher: Can you make me slides for multiplying decimals year 5
OpenCore: [calls parse_lesson_brief]
OpenCore: 🎯 *Generating slides for:*
_Multiplying Decimals - Year 5_

This usually takes about 30-60 seconds...

OpenCore: [calls generate_lesson_content]
OpenCore: [calls build_slides]
OpenCore: [calls validate_slides]
OpenCore: [calls export_presentation]
OpenCore: [calls send_file]

OpenCore: ✅ *Multiplying Decimals*
8 slides | Year 5 | Mathematics

Your slides are ready! Let me know if you'd like any changes.
```

### Example 3: Error handling
```
Teacher: Make slides for quantum physics year 3
OpenCore: [calls generate_lesson_content - gets complex/inappropriate content]
OpenCore: Hmm, quantum physics might be a bit advanced for Year 3!

Did you mean something like "Introduction to Light" or "Simple Circuits"? Or if you'd like, I can try to simplify quantum concepts for younger learners.
```

---

*This document is the complete reference for OpenCore to operate within SlideForge. The tools are ready - you provide the intelligence.*
