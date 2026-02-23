#!/usr/bin/env python3
"""
SlideForge API Server
=====================
Combined API server for:
1. OpenClaw webhook (Jeff on VPS) - Telegram integration
2. Frontend web app (React) - Direct browser access

Architecture:
    Teachers via Telegram → Jeff (OpenClaw) → POST /lesson-request
    Teachers via Web App  → React Frontend  → POST /api/generate

Endpoints:
    # OpenClaw Integration
    POST /lesson-request  - Receive from OpenClaw (Telegram)

    # Frontend API
    POST /api/generate    - Generate slides (web app)
    POST /api/template    - Upload template
    GET  /api/templates   - List user templates
    GET  /api/pricing     - Get pricing info

    # Common
    GET  /health          - Health check
    GET  /job/<job_id>    - Check job status
    GET  /jobs            - List all jobs
"""

import os
import sys
import json
import uuid
import asyncio
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any
from dataclasses import dataclass, asdict
from enum import Enum
from functools import wraps

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from dotenv import load_dotenv
import httpx

# Load environment
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('slideforge_api')

app = Flask(__name__)

# Enable CORS for frontend (localhost:5173 for Vite dev server)
CORS(app, origins=[
    "http://localhost:5173",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:3000"
])

# Job tracking
jobs: Dict[str, 'JobStatus'] = {}


class JobState(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class JobStatus:
    job_id: str
    teacher_id: str
    brief: str
    state: JobState
    created_at: str
    completed_at: Optional[str] = None
    output_file: Optional[str] = None
    error: Optional[str] = None
    slides_count: Optional[int] = None


# ============================================
# Telegram File Sender
# ============================================

async def send_file_to_telegram(
    chat_id: str,
    file_path: Path,
    caption: str = ""
) -> bool:
    """Send a file to Telegram using the OpenClaw bot token."""
    bot_token = os.getenv("OPENCLAW_BOT_TOKEN")
    if not bot_token:
        logger.error("OPENCLAW_BOT_TOKEN not set")
        return False

    url = f"https://api.telegram.org/bot{bot_token}/sendDocument"

    try:
        async with httpx.AsyncClient() as client:
            with open(file_path, 'rb') as f:
                files = {'document': (file_path.name, f)}
                data = {'chat_id': chat_id, 'caption': caption}
                response = await client.post(url, files=files, data=data, timeout=60)

            if response.status_code == 200:
                logger.info(f"File sent to Telegram chat {chat_id}")
                return True
            else:
                logger.error(f"Telegram API error: {response.text}")
                return False

    except Exception as e:
        logger.error(f"Failed to send file to Telegram: {e}")
        return False


async def send_message_to_telegram(chat_id: str, text: str) -> bool:
    """Send a text message to Telegram."""
    bot_token = os.getenv("OPENCLAW_BOT_TOKEN")
    if not bot_token:
        return False

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json={
                'chat_id': chat_id,
                'text': text,
                'parse_mode': 'Markdown'
            })
            return response.status_code == 200
    except Exception as e:
        logger.error(f"Failed to send message: {e}")
        return False


# ============================================
# Pipeline Runner
# ============================================

async def run_pipeline_async(job: JobStatus, lesson_request: dict):
    """Run the SlideForge pipeline asynchronously."""
    from orchestrate_pipeline import SlideForgeOrchestrator

    jobs[job.job_id].state = JobState.RUNNING

    try:
        # Parse the brief for year group and subject
        brief = lesson_request.get('brief', '')
        teacher_id = lesson_request.get('teacher_id', 'unknown')
        template_id = lesson_request.get('template_id')
        export_format = lesson_request.get('format', 'pptx')

        # Extract year group from brief or use default
        year_group = lesson_request.get('year_group', 'Year 4')
        subject = lesson_request.get('subject', 'Mathematics')

        # Notify teacher that generation started
        await send_message_to_telegram(
            teacher_id,
            f"🎯 *Generating slides for:*\n_{brief}_\n\nThis may take a minute..."
        )

        # Run orchestrator
        orchestrator = SlideForgeOrchestrator(
            output_dir=str(Path(__file__).parent.parent / ".tmp" / teacher_id)
        )

        result = await orchestrator.run_pipeline(
            teacher_id=teacher_id,
            topic=brief,
            year_group=year_group,
            subject=subject,
            scheme_of_work=lesson_request.get('scheme_of_work', 'National Curriculum'),
            framework=lesson_request.get('framework', 'i_do_we_do_you_do'),
            export_format=export_format,
            template_path=template_id
        )

        if result.success and result.output_file:
            # Update job status
            jobs[job.job_id].state = JobState.COMPLETED
            jobs[job.job_id].completed_at = datetime.utcnow().isoformat()
            jobs[job.job_id].output_file = str(result.output_file)
            jobs[job.job_id].slides_count = result.slides_count

            # Send file to teacher via Telegram
            caption = f"✅ *{brief}*\n{result.slides_count} slides | {year_group} | {subject}"
            await send_file_to_telegram(
                teacher_id,
                Path(result.output_file),
                caption
            )

            logger.info(f"Job {job.job_id} completed successfully")

        else:
            # Pipeline failed
            jobs[job.job_id].state = JobState.FAILED
            jobs[job.job_id].error = "; ".join(result.errors) if result.errors else "Unknown error"
            jobs[job.job_id].completed_at = datetime.utcnow().isoformat()

            await send_message_to_telegram(
                teacher_id,
                f"❌ *Failed to generate slides*\n\nError: {jobs[job.job_id].error}\n\nPlease try again or simplify your request."
            )

            logger.error(f"Job {job.job_id} failed: {jobs[job.job_id].error}")

    except Exception as e:
        jobs[job.job_id].state = JobState.FAILED
        jobs[job.job_id].error = str(e)
        jobs[job.job_id].completed_at = datetime.utcnow().isoformat()

        await send_message_to_telegram(
            teacher_id,
            f"❌ *Unexpected error*\n\n{str(e)[:200]}"
        )

        logger.exception(f"Job {job.job_id} crashed: {e}")


def run_pipeline_background(job: JobStatus, lesson_request: dict):
    """Run pipeline in background thread with its own event loop."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(run_pipeline_async(job, lesson_request))
    finally:
        loop.close()


# ============================================
# HTTP Endpoints
# ============================================

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'service': 'slideforge',
        'openclaw_enabled': os.getenv('OPENCLAW_ENABLED', 'false'),
        'timestamp': datetime.utcnow().isoformat()
    })


@app.route('/lesson-request', methods=['POST'])
def lesson_request():
    """
    Receive lesson generation request from OpenClaw.

    Expected JSON body:
    {
        "teacher_id": "123456789",      # Telegram chat ID
        "brief": "Adding fractions Year 4",
        "template_id": "template_001",  # Optional
        "format": "pptx",               # pptx, pdf, html
        "year_group": "Year 4",         # Optional, parsed from brief
        "subject": "Mathematics",       # Optional
        "scheme_of_work": "White Rose", # Optional
        "framework": "i_do_we_do_you_do" # Optional
    }

    Returns:
    {
        "job_id": "uuid",
        "status": "pending",
        "message": "Job queued"
    }
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({'error': 'No JSON body provided'}), 400

        teacher_id = data.get('teacher_id')
        brief = data.get('brief')

        if not teacher_id:
            return jsonify({'error': 'teacher_id is required'}), 400

        if not brief:
            return jsonify({'error': 'brief is required'}), 400

        # Create job
        job_id = str(uuid.uuid4())
        job = JobStatus(
            job_id=job_id,
            teacher_id=teacher_id,
            brief=brief,
            state=JobState.PENDING,
            created_at=datetime.utcnow().isoformat()
        )
        jobs[job_id] = job

        logger.info(f"New job {job_id} from teacher {teacher_id}: {brief}")

        # Run pipeline in background thread
        import threading
        thread = threading.Thread(
            target=run_pipeline_background,
            args=(job, data)
        )
        thread.daemon = True
        thread.start()

        return jsonify({
            'job_id': job_id,
            'status': 'pending',
            'message': 'Job queued for processing'
        }), 202

    except Exception as e:
        logger.exception(f"Error processing lesson request: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/job/<job_id>', methods=['GET'])
def get_job_status(job_id: str):
    """Get status of a job."""
    job = jobs.get(job_id)

    if not job:
        return jsonify({'error': 'Job not found'}), 404

    return jsonify({
        'job_id': job.job_id,
        'teacher_id': job.teacher_id,
        'brief': job.brief,
        'status': job.state.value,
        'created_at': job.created_at,
        'completed_at': job.completed_at,
        'output_file': job.output_file,
        'slides_count': job.slides_count,
        'error': job.error
    })


@app.route('/jobs', methods=['GET'])
def list_jobs():
    """List all jobs (for debugging)."""
    return jsonify({
        'jobs': [
            {
                'job_id': j.job_id,
                'teacher_id': j.teacher_id,
                'brief': j.brief[:50] + '...' if len(j.brief) > 50 else j.brief,
                'status': j.state.value,
                'created_at': j.created_at
            }
            for j in jobs.values()
        ]
    })


# ============================================
# Frontend API Endpoints
# ============================================

@app.route('/api/generate', methods=['POST'])
def api_generate():
    """
    Generate slides from web app.

    Expected JSON body:
    {
        "brief": "Adding fractions Year 4",
        "year_group": "Year 4",
        "subject": "Mathematics",
        "format": "pptx",
        "email": "teacher@school.com"  # Optional, for delivery
    }
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({'error': 'No JSON body provided'}), 400

        brief = data.get('brief')
        if not brief:
            return jsonify({'error': 'brief is required'}), 400

        # Generate a web user ID
        user_id = f"web_{uuid.uuid4().hex[:8]}"

        # Create job
        job_id = str(uuid.uuid4())
        job = JobStatus(
            job_id=job_id,
            teacher_id=user_id,
            brief=brief,
            state=JobState.PENDING,
            created_at=datetime.utcnow().isoformat()
        )
        jobs[job_id] = job

        logger.info(f"New web job {job_id}: {brief}")

        # Prepare request data
        lesson_data = {
            'teacher_id': user_id,
            'brief': brief,
            'year_group': data.get('year_group', 'Year 4'),
            'subject': data.get('subject', 'Mathematics'),
            'format': data.get('format', 'pptx'),
            'scheme_of_work': data.get('scheme_of_work', 'National Curriculum'),
            'framework': data.get('framework', 'i_do_we_do_you_do')
        }

        # Run pipeline in background (without Telegram notification)
        import threading
        thread = threading.Thread(
            target=run_pipeline_web,
            args=(job, lesson_data)
        )
        thread.daemon = True
        thread.start()

        return jsonify({
            'job_id': job_id,
            'status': 'pending',
            'message': 'Generation started',
            'poll_url': f'/job/{job_id}'
        }), 202

    except Exception as e:
        logger.exception(f"Error in /api/generate: {e}")
        return jsonify({'error': str(e)}), 500


def run_pipeline_web(job: JobStatus, lesson_request: dict):
    """Run pipeline for web requests (no Telegram notifications)."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(run_pipeline_web_async(job, lesson_request))
    finally:
        loop.close()


async def run_pipeline_web_async(job: JobStatus, lesson_request: dict):
    """Run pipeline for web requests without Telegram."""
    from orchestrate_pipeline import SlideForgeOrchestrator

    jobs[job.job_id].state = JobState.RUNNING

    try:
        brief = lesson_request.get('brief', '')
        teacher_id = lesson_request.get('teacher_id', 'web_user')
        export_format = lesson_request.get('format', 'pptx')
        year_group = lesson_request.get('year_group', 'Year 4')
        subject = lesson_request.get('subject', 'Mathematics')

        orchestrator = SlideForgeOrchestrator(
            output_dir=str(Path(__file__).parent.parent / ".tmp" / "web")
        )

        result = await orchestrator.run_pipeline(
            teacher_id=teacher_id,
            topic=brief,
            year_group=year_group,
            subject=subject,
            scheme_of_work=lesson_request.get('scheme_of_work', 'National Curriculum'),
            framework=lesson_request.get('framework', 'i_do_we_do_you_do'),
            export_format=export_format
        )

        if result.success and result.output_file:
            jobs[job.job_id].state = JobState.COMPLETED
            jobs[job.job_id].completed_at = datetime.utcnow().isoformat()
            jobs[job.job_id].output_file = str(result.output_file)
            jobs[job.job_id].slides_count = result.slides_count
            logger.info(f"Web job {job.job_id} completed")
        else:
            jobs[job.job_id].state = JobState.FAILED
            jobs[job.job_id].error = "; ".join(result.errors) if result.errors else "Unknown error"
            jobs[job.job_id].completed_at = datetime.utcnow().isoformat()
            logger.error(f"Web job {job.job_id} failed: {jobs[job.job_id].error}")

    except Exception as e:
        jobs[job.job_id].state = JobState.FAILED
        jobs[job.job_id].error = str(e)
        jobs[job.job_id].completed_at = datetime.utcnow().isoformat()
        logger.exception(f"Web job {job.job_id} crashed: {e}")


@app.route('/api/download/<job_id>', methods=['GET'])
def api_download(job_id: str):
    """Download generated file."""
    job = jobs.get(job_id)

    if not job:
        return jsonify({'error': 'Job not found'}), 404

    if job.state != JobState.COMPLETED:
        return jsonify({'error': 'Job not completed', 'status': job.state.value}), 400

    if not job.output_file or not Path(job.output_file).exists():
        return jsonify({'error': 'Output file not found'}), 404

    return send_file(
        job.output_file,
        as_attachment=True,
        download_name=Path(job.output_file).name
    )


@app.route('/api/pricing', methods=['GET'])
def api_pricing():
    """Get pricing information for the frontend."""
    return jsonify({
        'plans': [
            {
                'id': 'starter',
                'name': 'Starter Pack',
                'price': 5,
                'currency': 'GBP',
                'tokens': 10,
                'features': ['10 lessons', '1 template', 'Basic formatting']
            },
            {
                'id': 'professional',
                'name': 'Professional',
                'price': 20,
                'currency': 'GBP',
                'tokens': 50,
                'popular': True,
                'features': ['50 lessons', '3 templates', 'Priority processing', 'Follow-on lessons']
            },
            {
                'id': 'school',
                'name': 'School Licence',
                'price': None,
                'currency': 'GBP',
                'tokens': None,
                'contact': True,
                'features': ['Unlimited lessons', 'Department-wide', 'Centralised management', 'Invoice billing']
            }
        ]
    })


@app.route('/api/subjects', methods=['GET'])
def api_subjects():
    """Get supported subjects and year groups."""
    return jsonify({
        'subjects': [
            'Mathematics',
            'English',
            'Science',
            'History',
            'Geography',
            'Computing',
            'Art',
            'Music',
            'PE',
            'PSHE',
            'RE'
        ],
        'year_groups': [
            'Reception',
            'Year 1', 'Year 2', 'Year 3', 'Year 4', 'Year 5', 'Year 6',
            'Year 7', 'Year 8', 'Year 9', 'Year 10', 'Year 11',
            'Year 12', 'Year 13'
        ],
        'schemes': [
            'National Curriculum',
            'White Rose Maths',
            'Twinkl',
            'Oak National Academy',
            'Hamilton Trust'
        ],
        'frameworks': [
            {'id': 'i_do_we_do_you_do', 'name': 'I Do, We Do, You Do'},
            {'id': 'rosenshine', 'name': "Rosenshine's Principles"},
            {'id': 'mastery', 'name': 'Mastery Learning'}
        ]
    })


# ============================================
# OpenCore Tool Endpoints
# ============================================
# These endpoints expose SlideForge tools for OpenCore to call

@app.route('/api/tools/list', methods=['GET'])
def api_tools_list():
    """List available tools for OpenCore."""
    from opencore_tools import TOOL_REGISTRY, get_tool_definitions

    return jsonify({
        'tools': list(TOOL_REGISTRY.keys()),
        'definitions': get_tool_definitions()
    })


@app.route('/api/tools/call', methods=['POST'])
def api_tools_call():
    """
    Universal tool calling endpoint for OpenCore.

    Expected JSON body:
    {
        "tool": "tool_name",
        "parameters": {...}
    }
    """
    from opencore_tools import call_tool

    try:
        data = request.get_json()

        if not data:
            return jsonify({'success': False, 'error': {'code': 'NO_BODY', 'message': 'No JSON body'}}), 400

        tool_name = data.get('tool')
        parameters = data.get('parameters', {})

        if not tool_name:
            return jsonify({'success': False, 'error': {'code': 'NO_TOOL', 'message': 'tool is required'}}), 400

        # Run async tool in sync context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(call_tool(tool_name, **parameters))
        finally:
            loop.close()

        status_code = 200 if result.get('success') else 400
        return jsonify(result), status_code

    except Exception as e:
        logger.exception(f"Tool call error: {e}")
        return jsonify({
            'success': False,
            'error': {'code': 'INTERNAL_ERROR', 'message': str(e)}
        }), 500


@app.route('/api/tools/analyze-template', methods=['POST'])
def api_tools_analyze_template():
    """Analyze a template file."""
    from opencore_tools import analyze_template

    data = request.get_json() or {}

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        result = loop.run_until_complete(analyze_template(
            template_path=data.get('template_path', ''),
            teacher_id=data.get('teacher_id', 'unknown'),
            extract_images=data.get('extract_images', True)
        ))
    finally:
        loop.close()

    return jsonify(result.to_dict()), 200 if result.success else 400


@app.route('/api/tools/generate-content', methods=['POST'])
def api_tools_generate_content():
    """Generate lesson content."""
    from opencore_tools import generate_lesson_content

    data = request.get_json() or {}

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        result = loop.run_until_complete(generate_lesson_content(
            topic=data.get('topic', ''),
            year_group=data.get('year_group', 'Year 4'),
            subject=data.get('subject', 'Mathematics'),
            scheme_of_work=data.get('scheme_of_work', 'National Curriculum'),
            framework=data.get('framework', 'i_do_we_do_you_do'),
            additional_instructions=data.get('additional_instructions', '')
        ))
    finally:
        loop.close()

    return jsonify(result.to_dict()), 200 if result.success else 400


@app.route('/api/tools/build-slides', methods=['POST'])
def api_tools_build_slides():
    """Build slides from template and content."""
    from opencore_tools import build_slides

    data = request.get_json() or {}

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        result = loop.run_until_complete(build_slides(
            template_dna=data.get('template_dna', []),
            lesson_content=data.get('lesson_content', {}),
            output_dir=data.get('output_dir')
        ))
    finally:
        loop.close()

    return jsonify(result.to_dict()), 200 if result.success else 400


@app.route('/api/tools/validate', methods=['POST'])
def api_tools_validate():
    """Validate assembled slides."""
    from opencore_tools import validate_slides

    data = request.get_json() or {}

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        result = loop.run_until_complete(validate_slides(
            slides=data.get('slides', []),
            template_dna=data.get('template_dna'),
            lesson_content=data.get('lesson_content'),
            strict_mode=data.get('strict_mode', False)
        ))
    finally:
        loop.close()

    return jsonify(result.to_dict()), 200 if result.success else 400


@app.route('/api/tools/export', methods=['POST'])
def api_tools_export():
    """Export slides to file."""
    from opencore_tools import export_presentation

    data = request.get_json() or {}

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        result = loop.run_until_complete(export_presentation(
            slides=data.get('slides', []),
            format=data.get('format', 'pptx'),
            template_path=data.get('template_path'),
            filename=data.get('filename'),
            output_dir=data.get('output_dir')
        ))
    finally:
        loop.close()

    return jsonify(result.to_dict()), 200 if result.success else 400


@app.route('/api/tools/parse-brief', methods=['POST'])
def api_tools_parse_brief():
    """Parse a lesson brief from natural language."""
    from opencore_tools import parse_lesson_brief

    data = request.get_json() or {}

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        result = loop.run_until_complete(parse_lesson_brief(
            text=data.get('text', ''),
            voice_file_path=data.get('voice_file_path'),
            teacher_id=data.get('teacher_id')
        ))
    finally:
        loop.close()

    return jsonify(result.to_dict()), 200 if result.success else 400


@app.route('/api/tools/send-message', methods=['POST'])
def api_tools_send_message():
    """Send a message via Telegram."""
    from opencore_tools import send_message

    data = request.get_json() or {}

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        result = loop.run_until_complete(send_message(
            teacher_id=data.get('teacher_id', ''),
            text=data.get('text', ''),
            parse_mode=data.get('parse_mode', 'Markdown')
        ))
    finally:
        loop.close()

    return jsonify(result.to_dict()), 200 if result.success else 400


@app.route('/api/tools/send-file', methods=['POST'])
def api_tools_send_file():
    """Send a file via Telegram."""
    from opencore_tools import send_file

    data = request.get_json() or {}

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        result = loop.run_until_complete(send_file(
            teacher_id=data.get('teacher_id', ''),
            file_path=data.get('file_path', ''),
            caption=data.get('caption', '')
        ))
    finally:
        loop.close()

    return jsonify(result.to_dict()), 200 if result.success else 400


# ============================================
# Ngrok Tunnel for OpenClaw Access
# ============================================

def setup_ngrok_tunnel(port: int) -> str:
    """Create ngrok tunnel and register with Jeff (OpenClaw on VPS)."""
    try:
        from pyngrok import ngrok, conf

        # Configure ngrok (suppress verbose output)
        conf.get_default().log_level = "WARNING"

        # Create tunnel
        public_url = ngrok.connect(port, "http")
        logger.info(f"Ngrok tunnel established: {public_url}")

        # Register with Jeff's bridge on VPS (separate HTTP server, not the WebSocket gateway)
        jeff_config_url = "http://46.225.217.16:5001/config"

        try:
            import requests
            response = requests.post(
                jeff_config_url,
                json={'SLIDEFORGE_URL': str(public_url)},
                timeout=10
            )
            if response.status_code == 200:
                logger.info(f"Registered with Jeff at {jeff_config_url}")
            else:
                logger.warning(f"Jeff registration returned {response.status_code}")
        except Exception as e:
            logger.warning(f"Could not register with Jeff: {e}")
            logger.info("Jeff can manually use this URL to reach SlideForge")

        return str(public_url)

    except ImportError:
        logger.warning("pyngrok not installed. Run: pip install pyngrok")
        logger.warning("Without ngrok, Jeff cannot reach this local server")
        return None
    except Exception as e:
        logger.error(f"Ngrok tunnel failed: {e}")
        return None


# ============================================
# Main
# ============================================

def main():
    """Start the webhook server with ngrok tunnel."""
    port = int(os.getenv('API_PORT', 5000))
    debug = os.getenv('DEBUG', 'false').lower() == 'true'
    openclaw_enabled = os.getenv('OPENCLAW_ENABLED', 'false').lower() == 'true'

    logger.info(f"Starting SlideForge webhook server on port {port}")
    logger.info(f"OpenClaw enabled: {openclaw_enabled}")

    # Setup ngrok tunnel if OpenClaw is enabled
    public_url = None
    if openclaw_enabled:
        public_url = setup_ngrok_tunnel(port)

    print(f"""
╔═══════════════════════════════════════════════════════════╗
║           SlideForge API Server                           ║
╠═══════════════════════════════════════════════════════════╣
║  OpenCore Tool Endpoints:                                 ║
║    GET  /api/tools/list          - List available tools   ║
║    POST /api/tools/call          - Universal tool caller  ║
║    POST /api/tools/analyze-template                       ║
║    POST /api/tools/generate-content                       ║
║    POST /api/tools/build-slides                           ║
║    POST /api/tools/validate                               ║
║    POST /api/tools/export                                 ║
║    POST /api/tools/parse-brief                            ║
║    POST /api/tools/send-message                           ║
║    POST /api/tools/send-file                              ║
╠═══════════════════════════════════════════════════════════╣
║  Legacy Endpoints:                                        ║
║    POST /lesson-request  - Direct OpenClaw webhook        ║
║    POST /api/generate    - Web app generation             ║
║    GET  /health          - Health check                   ║
╠═══════════════════════════════════════════════════════════╣
║  Local:  http://localhost:{port:<5}                          ║
║  Public: {(public_url or 'Not available'):<43} ║
╚═══════════════════════════════════════════════════════════╝
""")

    app.run(host='0.0.0.0', port=port, debug=debug)


if __name__ == '__main__':
    main()
