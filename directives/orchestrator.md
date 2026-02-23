# Agent 5: Orchestrator

## Mission

Manage the complete SlideForge pipeline from teacher request to delivered slides. Coordinate all agents, handle errors, and ensure smooth end-to-end flow.

## Responsibilities

1. Receive and parse teacher requests (Telegram)
2. Manage onboarding (template upload)
3. Coordinate agent pipeline
4. Handle errors and retries
5. Deliver final output to teacher
6. Log and track all operations

## Communication Channels

- **Input**: Telegram bot
- **Future**: WhatsApp Business API

## Pipeline Stages

### Stage 1: Template Analysis (One-time per teacher)

**Trigger**: Teacher uploads .pptx file

**Flow**:
1. Download file from Telegram
2. Call Agent 1 (Template Analyst)
3. Store Template DNA in database
4. Confirm to teacher

**Messages**:
- "Downloading your template..."
- "Analysing your template..."
- "Template analysed successfully! Found X layouts."

### Stage 2: Lesson Request

**Trigger**: Teacher sends `/lesson <topic>` or voice note

**Flow**:
1. Parse lesson brief
2. Retrieve teacher's Template DNA
3. Call Agent 2 (Curriculum Researcher)
4. Call Agent 3 (Slide Builder)
5. Call Agent 4 (Quality Checker)
6. If QA fails: retry up to 2 times
7. Call Exporter
8. Send file to teacher

**Messages**:
- "Generating slides for: [topic]"
- "Researching curriculum content..."
- "Building slides..."
- "Checking quality..."
- "Exporting to [format]..."
- [Send file]
- "Done! Your slides are ready."

### Stage 3: Template Update

**Trigger**: Teacher uploads new .pptx after initial setup

**Flow**:
1. Download file
2. Call Agent 1 (re-analyse)
3. Update Template DNA in database
4. Confirm to teacher

## Error Handling

### Template Analysis Errors

- Corrupt file: "Sorry, I couldn't read your file. Please check it opens in PowerPoint and try again."
- No layouts: "Your template appears to be empty. Please upload a template with at least one slide layout."

### Content Generation Errors

- API failure: Retry with fallback provider
- Timeout: "Generation is taking longer than expected. Please wait..."

### Export Errors

- PPTX generation fails: Try PDF fallback
- All exports fail: Send HTML preview link

### Network Errors

- Retry 3 times with exponential backoff
- If persistent: "We're experiencing technical difficulties. Please try again in a few minutes."

## Rate Limiting

- Max 10 lessons per teacher per hour
- Max 50 lessons per teacher per day
- Message: "You've reached your lesson limit. Please wait X minutes."

## State Management

Track per user:
- `has_template`: boolean
- `template_dna`: JSON
- `export_format`: string
- `lesson_count_today`: int
- `last_activity`: timestamp

## Logging

Log every operation:
```json
{
  "timestamp": "2026-02-23T10:30:00Z",
  "user_id": "tg_12345",
  "action": "lesson_generate",
  "topic": "Fractions",
  "year_group": "Year 4",
  "duration_ms": 28500,
  "success": true,
  "slides_count": 8
}
```

## Tools Used

- `execution/telegram_bot.py`
- `execution/orchestrate_pipeline.py`
- All agent modules

## Success Criteria

Teachers can generate lessons end-to-end without technical assistance. Average generation time < 60 seconds. Error rate < 5%.
