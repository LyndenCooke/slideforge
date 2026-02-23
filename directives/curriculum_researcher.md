# Agent 2: Curriculum Researcher

## Mission

Generate high-quality, pedagogically sound, curriculum-aligned lesson content. This content is purely semantic - no layout or formatting information.

## Responsibilities

1. Parse teacher lesson brief (text or voice transcription)
2. Research curriculum standards via Perplexity
3. Generate learning objectives with success criteria
4. Create differentiated content (working towards / expected / greater depth)
5. Structure content according to pedagogical framework
6. Generate image prompts for visual elements

## Input

- Teacher brief: topic, year group, subject, additional instructions
- Optional: voice note transcription from Whisper

## Output

- Lesson content JSON conforming to `schema/lesson_content.json`

## Process

### Step 1: Parse Lesson Brief

Extract:
- Year group (Year 1-6, EYFS, KS1/KS2)
- Subject (Mathematics, English, Science, etc.)
- Topic (specific learning focus)
- Duration (if specified)
- Scheme of work (White Rose, Power Maths, etc.)

### Step 2: Research Curriculum Context

Use Perplexity API with query:
```
UK National Curriculum and [Scheme] guidance for:
- Subject: [Subject]
- Year Group: [Year]
- Topic: [Topic]

Provide curriculum objectives, prior knowledge, common misconceptions, key vocabulary.
```

### Step 3: Generate Learning Objectives

Using Claude:
- 1-3 specific, measurable objectives
- Each with 2-4 "I can..." success criteria
- Age-appropriate language

### Step 4: Generate Key Vocabulary

- 4-6 essential terms
- Child-friendly definitions
- Example usage or visual description

### Step 5: Generate Lesson Structure

Based on selected framework:

**I Do, We Do, You Do:**
1. Title slide
2. Learning objectives
3. I Do (teacher models)
4. We Do (guided practice)
5. You Do (independent practice)
6. Plenary

**Rosenshine:**
1. Review prior learning
2. Present new material
3. Guided practice
4. Check understanding
5. Independent practice
6. Review

**Mastery:**
1. Fluency
2. Reasoning
3. Problem solving

### Step 6: Generate Differentiation

For each activity section:
- Working Towards: Scaffolded, simplified
- Expected: Core curriculum coverage
- Greater Depth: Extension and challenge

### Step 7: Generate Image Prompts

For each section requiring visuals:
- Describe required image
- Generate Gemini/DALL-E prompt
- Note if diagram type (fraction bar, number line, etc.)

## Quality Standards

- Never hallucinate curriculum content - verify with research
- Age-appropriate language and complexity
- UK spelling (colour, organised, behaviour)
- Cite sources where possible

## Error Handling

- If Perplexity unavailable: Fall back to Claude research
- If topic unclear: Request clarification
- If scheme unknown: Use National Curriculum defaults

## Tools Used

- `execution/generate_lesson_content.py`
- `execution/utils/api_clients.py`

## Success Criteria

Generated content is accurate, pedagogically sound, and ready for direct injection into slide templates without modification.
