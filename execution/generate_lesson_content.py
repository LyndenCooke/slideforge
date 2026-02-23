"""
Agent 2: Curriculum Researcher - Lesson Content Generator
=========================================================
Generates high-quality, pedagogically sound educational content.
This content is purely semantic and format-agnostic (no layout info).

Suppliers used:
- Claude API: Content generation, differentiation, worked examples
- Perplexity API: Curriculum research with citations
- Whisper API: Voice note transcription (via parse_lesson_brief)
"""

import json
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime
from pathlib import Path
import uuid

# Import API clients
import sys
sys.path.insert(0, str(Path(__file__).parent))
from utils.api_clients import call_claude, call_perplexity


class CurriculumResearcher:
    """
    Agent 2: Generates format-agnostic curriculum content.
    """

    # Pedagogical frameworks
    FRAMEWORKS = {
        "i_do_we_do_you_do": [
            ("i_do", "I Do (Teacher Models)"),
            ("we_do", "We Do (Guided Practice)"),
            ("you_do", "You Do (Independent Practice)")
        ],
        "rosenshine": [
            ("review", "Review Prior Learning"),
            ("present", "Present New Material"),
            ("guide", "Guided Practice"),
            ("feedback", "Check Understanding"),
            ("independent", "Independent Practice"),
            ("review_end", "Weekly/Monthly Review")
        ],
        "mastery": [
            ("fluency", "Fluency"),
            ("reasoning", "Reasoning"),
            ("problem_solving", "Problem Solving")
        ]
    }

    def __init__(
        self,
        topic: str,
        year_group: str,
        subject: str = "Mathematics",
        scheme_of_work: str = "White Rose Maths",
        framework: str = "i_do_we_do_you_do",
        additional_instructions: str = ""
    ):
        self.topic = topic
        self.year_group = year_group
        self.subject = subject
        self.scheme_of_work = scheme_of_work
        self.framework = framework
        self.instructions = additional_instructions
        self.lesson_content: Dict[str, Any] = {}

    async def research_and_generate(self) -> Dict[str, Any]:
        """
        Main pipeline to generate curriculum content.

        Returns:
            Lesson content dictionary conforming to lesson_content.json schema
        """
        print(f"[Agent 2] Researching: '{self.topic}' for {self.year_group}")

        # Step 1: Research curriculum context
        curriculum_context = await self._research_curriculum()

        # Step 2: Generate learning objectives
        objectives = await self._generate_objectives(curriculum_context)

        # Step 3: Generate vocabulary
        vocabulary = await self._generate_vocabulary(curriculum_context)

        # Step 4: Generate lesson structure based on framework
        structure = await self._generate_lesson_structure(curriculum_context, objectives)

        # Step 5: Generate differentiated content
        differentiation = await self._generate_differentiation(curriculum_context)

        # Compile final lesson content
        self.lesson_content = {
            "lesson_id": f"lesson_{uuid.uuid4().hex[:8]}",
            "metadata": {
                "topic": self.topic,
                "subject": self.subject,
                "year_group": self.year_group,
                "scheme_of_work": self.scheme_of_work,
                "framework": self.framework,
                "generated_at": datetime.utcnow().isoformat() + "Z"
            },
            "learning_objectives": objectives,
            "key_vocabulary": vocabulary,
            "lesson_structure": structure,
            "differentiation": differentiation,
            "resources": []
        }

        print(f"[Agent 2] Generated {len(structure)} lesson sections")
        return self.lesson_content

    async def _research_curriculum(self) -> str:
        """Research curriculum context using Perplexity."""
        query = f"""
        UK National Curriculum and {self.scheme_of_work} guidance for:
        - Subject: {self.subject}
        - Year Group: {self.year_group}
        - Topic: {self.topic}

        Please provide:
        1. The specific curriculum objectives for this topic
        2. Prior knowledge students should have
        3. Common misconceptions to address
        4. Key vocabulary with definitions
        5. Suggested lesson sequence/progression
        """

        print("  -> Researching curriculum standards...")
        result = await call_perplexity(query)

        if result:
            return result

        # Fallback to Claude if Perplexity unavailable
        return await self._fallback_research()

    async def _fallback_research(self) -> str:
        """Fallback curriculum research using Claude."""
        prompt = f"""
        You are a UK primary education curriculum expert specialising in {self.scheme_of_work}.

        Provide curriculum guidance for:
        - Subject: {self.subject}
        - Year Group: {self.year_group}
        - Topic: {self.topic}

        Include:
        1. National Curriculum objectives
        2. Key vocabulary
        3. Common misconceptions
        4. Suggested progression
        """

        result = await call_claude(
            prompt,
            system="You are a UK primary education curriculum expert."
        )

        return result or f"Teaching {self.topic} to {self.year_group}"

    async def _generate_objectives(self, context: str) -> List[Dict[str, Any]]:
        """Generate learning objectives from curriculum context."""
        prompt = f"""
        Based on this curriculum context:
        {context[:2000]}

        Generate 1-3 specific, measurable learning objectives for a lesson on "{self.topic}" for {self.year_group}.

        Format as JSON array:
        [
            {{
                "objective": "Students will be able to...",
                "success_criteria": ["I can...", "I can...", "I can..."]
            }}
        ]

        Return ONLY the JSON array, no other text.
        """

        result = await call_claude(prompt)

        if result:
            try:
                # Extract JSON from response
                start = result.find("[")
                end = result.rfind("]") + 1
                if start >= 0 and end > start:
                    return json.loads(result[start:end])
            except json.JSONDecodeError:
                pass

        # Fallback
        return [{
            "objective": f"Students will be able to understand and apply {self.topic}",
            "success_criteria": [
                f"I can explain what {self.topic} means",
                f"I can give examples of {self.topic}",
                f"I can solve problems using {self.topic}"
            ]
        }]

    async def _generate_vocabulary(self, context: str) -> List[Dict[str, Any]]:
        """Generate key vocabulary with definitions."""
        prompt = f"""
        For a {self.year_group} lesson on "{self.topic}" in {self.subject}:

        List 4-6 key vocabulary words with child-friendly definitions and examples.

        Format as JSON array:
        [
            {{
                "term": "word",
                "definition": "child-friendly definition",
                "example": "example usage or visual description"
            }}
        ]

        Return ONLY the JSON array.
        """

        result = await call_claude(prompt)

        if result:
            try:
                start = result.find("[")
                end = result.rfind("]") + 1
                if start >= 0 and end > start:
                    return json.loads(result[start:end])
            except json.JSONDecodeError:
                pass

        return []

    async def _generate_lesson_structure(
        self,
        context: str,
        objectives: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Generate lesson structure based on pedagogical framework."""
        framework_sections = self.FRAMEWORKS.get(self.framework, self.FRAMEWORKS["i_do_we_do_you_do"])

        objectives_text = "\n".join(
            f"- {obj['objective']}"
            for obj in objectives
        )

        prompt = f"""
        Create a detailed lesson structure for teaching "{self.topic}" to {self.year_group}.

        Learning Objectives:
        {objectives_text}

        Framework: {self.framework}
        Required Sections: {[s[1] for s in framework_sections]}

        For EACH section, provide:
        - title: Section heading
        - content: Detailed teacher script/explanation (2-3 paragraphs)
        - key_points: 3-5 bullet points for the slide
        - teacher_notes: Brief guidance for delivery
        - timing_minutes: Suggested duration
        - images: List of image descriptions needed (if any)

        Format as JSON array with section_id and section_type from: {[s[0] for s in framework_sections]}

        Also include a "title" section at the start and "plenary" at the end.

        Return ONLY the JSON array.
        """

        result = await call_claude(prompt, max_tokens=4096)

        if result:
            try:
                start = result.find("[")
                end = result.rfind("]") + 1
                if start >= 0 and end > start:
                    sections = json.loads(result[start:end])
                    # Ensure each section has required fields
                    for i, section in enumerate(sections):
                        section.setdefault("section_id", f"section_{i:03d}")
                        section.setdefault("section_type", "content")
                        section.setdefault("title", f"Section {i + 1}")
                        section.setdefault("key_points", [])
                        section.setdefault("timing_minutes", 5)
                    return sections
            except json.JSONDecodeError:
                pass

        # Fallback structure
        return self._generate_fallback_structure(framework_sections)

    def _generate_fallback_structure(self, framework_sections) -> List[Dict[str, Any]]:
        """Generate basic fallback structure."""
        sections = [
            {
                "section_id": "section_000",
                "section_type": "title",
                "title": self.topic,
                "content": f"Today we will learn about {self.topic}",
                "key_points": [],
                "timing_minutes": 2
            }
        ]

        for i, (section_type, section_name) in enumerate(framework_sections, 1):
            sections.append({
                "section_id": f"section_{i:03d}",
                "section_type": section_type,
                "title": section_name,
                "content": f"Content for {section_name}",
                "key_points": [f"Key point for {section_name}"],
                "timing_minutes": 10
            })

        sections.append({
            "section_id": f"section_{len(sections):03d}",
            "section_type": "plenary",
            "title": "What have we learned?",
            "content": "Review of today's learning",
            "key_points": ["Recap main points", "Address any questions"],
            "timing_minutes": 5
        })

        return sections

    async def _generate_differentiation(self, context: str) -> Dict[str, List[str]]:
        """Generate differentiated activities for different ability levels."""
        prompt = f"""
        For a {self.year_group} lesson on "{self.topic}":

        Provide differentiated activities for three ability levels:

        1. Working Towards (lower ability/SEN support)
        2. Expected (majority of class)
        3. Greater Depth (higher ability/challenge)

        Format as JSON:
        {{
            "working_towards": ["activity 1", "activity 2"],
            "expected": ["activity 1", "activity 2"],
            "greater_depth": ["activity 1", "activity 2"]
        }}

        Return ONLY the JSON object.
        """

        result = await call_claude(prompt)

        if result:
            try:
                start = result.find("{")
                end = result.rfind("}") + 1
                if start >= 0 and end > start:
                    return json.loads(result[start:end])
            except json.JSONDecodeError:
                pass

        return {
            "working_towards": [f"Simplified {self.topic} with support"],
            "expected": [f"Core {self.topic} activities"],
            "greater_depth": [f"Extended {self.topic} challenges"]
        }

    def save_content(self, output_path: str):
        """Save lesson content to JSON file."""
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(self.lesson_content, f, indent=2, ensure_ascii=False)
        print(f"[Agent 2] Lesson content saved to: {output_path}")


async def generate_lesson_content(
    topic: str,
    year_group: str,
    subject: str = "Mathematics",
    scheme_of_work: str = "White Rose Maths",
    framework: str = "i_do_we_do_you_do"
) -> Dict[str, Any]:
    """
    Convenience function to generate lesson content.

    Args:
        topic: Lesson topic
        year_group: Target year group
        subject: Subject area
        scheme_of_work: Curriculum scheme
        framework: Pedagogical framework

    Returns:
        Lesson content dictionary
    """
    researcher = CurriculumResearcher(
        topic=topic,
        year_group=year_group,
        subject=subject,
        scheme_of_work=scheme_of_work,
        framework=framework
    )
    return await researcher.research_and_generate()


if __name__ == "__main__":
    # Demo
    async def main():
        content = await generate_lesson_content(
            topic="Adding and Subtracting Fractions with the Same Denominator",
            year_group="Year 4",
            subject="Mathematics",
            scheme_of_work="White Rose Maths"
        )
        print(json.dumps(content, indent=2))

    asyncio.run(main())
