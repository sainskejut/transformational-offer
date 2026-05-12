#!/usr/bin/env python3
"""Plain-script CLI for the Transformational Offer agent.

Run it directly with the Python standard library only:

    python offer_agent.py
    python offer_agent.py resume <session_id>
    python offer_agent.py generate <session_id>
    python offer_agent.py export <session_id>
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VERSION = "0.1.0"
SESSION_SCHEMA_VERSION = 1
APP_DIR_NAME = ".transformational-offer"
SESSIONS_DIR_NAME = "sessions"
OUTPUTS_DIR_NAME = "outputs"
ENV_HOME = "TRANSFORMATIONAL_OFFER_HOME"
PROMPT_RELATIVE_PATH = Path("agents") / "offer-extraction-agent.md"
DEFAULT_PHASE = "extract"

PHASE_QUESTIONS: dict[str, list[str]] = {
    "extract": [
        "What skill, knowledge, service, product, or process do you already have?",
        "What personal or client experience proves this can work?",
        "Who is the specific audience?",
        "What is the audience struggling with right now?",
        "What change does the audience deeply want?",
        "What small quick result can you realistically help them get?",
        "What old way have they tried that failed, felt slow, or became too complicated?",
        "What makes your approach different from the common advice in the market?",
        "What would make the audience feel more certain, in control, respected, free, or safe?",
    ],
    "mechanism": [
        "What are the 3-5 steps in your process?",
        "What do you do differently from most people?",
        "What part of the process creates the fastest visible win?",
        "What part of the process removes confusion or risk?",
        "What metaphor, engine, filter, map, lab, system, sprint, or blueprint describes this approach?",
    ],
    "iteration": [
        "What objection appears most often from your audience?",
        "Which part of the offer feels most exciting or easiest to sell?",
        "Which part might your audience ignore or misunderstand?",
        "What small win has already worked for you or your clients?",
        "What proof can we add before the next launch?",
        "What should be removed to make the offer simpler?",
        "What should be renamed to make the mechanism more memorable?",
    ],
}


def script_root() -> Path:
    """Return the directory containing this script and the bundled prompt."""
    return Path(__file__).resolve().parent


def prompt_path() -> Path:
    """Return the path to the existing offer extraction prompt."""
    return script_root() / PROMPT_RELATIVE_PATH


def load_offer_agent_prompt() -> str:
    """Load the full offer extraction agent prompt text."""
    return prompt_path().read_text(encoding="utf-8")


def data_dir(base_dir: Path | None = None) -> Path:
    """Return the local application data directory."""
    if override := os.environ.get(ENV_HOME):
        return Path(override).expanduser()
    return (base_dir or Path.cwd()) / APP_DIR_NAME


def sessions_dir(base_data_dir: Path | None = None) -> Path:
    """Return the directory containing saved session JSON files."""
    return (base_data_dir or data_dir()) / SESSIONS_DIR_NAME


def outputs_dir(base_data_dir: Path | None = None) -> Path:
    """Return the directory containing generated Markdown exports."""
    return (base_data_dir or data_dir()) / OUTPUTS_DIR_NAME


def ensure_app_dirs(base_data_dir: Path | None = None) -> None:
    """Create the local session and output directories."""
    sessions_dir(base_data_dir).mkdir(parents=True, exist_ok=True)
    outputs_dir(base_data_dir).mkdir(parents=True, exist_ok=True)


def session_path(session_id: str, base_data_dir: Path | None = None) -> Path:
    """Return the JSON file path for a session id."""
    return sessions_dir(base_data_dir) / f"{session_id}.json"


def output_path(session_id: str, base_data_dir: Path | None = None) -> Path:
    """Return the Markdown output path for a session id."""
    return outputs_dir(base_data_dir) / f"{session_id}.md"


def utc_now() -> str:
    """Return the current UTC time in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_session_id() -> str:
    """Create a short, unique session id."""
    timestamp = datetime.now(timezone.utc).strftime("offer-%Y%m%d-%H%M%S-")
    return timestamp + uuid.uuid4().hex[:8]


def phase_questions(phase: str) -> list[str]:
    """Return questions for a known phase."""
    key = phase.lower().strip()
    if key not in PHASE_QUESTIONS:
        known = ", ".join(sorted(PHASE_QUESTIONS))
        raise SystemExit(f"Unknown phase '{phase}'. Known phases: {known}.")
    return list(PHASE_QUESTIONS[key])


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(
        prog="python offer_agent.py",
        description="Run the Transformational Offer agent workflow locally with the Python standard library.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=None,
        help="Directory for sessions and outputs (default: .transformational-offer in the current directory).",
    )

    subparsers = parser.add_subparsers(dest="command")

    start_parser = subparsers.add_parser("start", help="Create a new offer extraction session.")
    start_parser.add_argument("--session-id", help="Optional custom session id. A unique id is generated by default.")
    add_answer_flag(start_parser, "Seed an answer, for example: --answer 'extract.1=I sell a workshop'.")
    start_parser.set_defaults(func=start_session)

    resume_parser = subparsers.add_parser("resume", help="Show or update an existing session.")
    resume_parser.add_argument("session_id", help="Session id returned by the start command.")
    add_answer_flag(resume_parser, "Save an answer, for example: --answer 'mechanism.1=Audit, simplify, launch'.")
    resume_parser.add_argument("--show-prompt", action="store_true", help="Print the full bundled agent prompt.")
    resume_parser.set_defaults(func=resume_session)

    generate_parser = subparsers.add_parser("generate", help="Generate a local Markdown draft from saved answers.")
    generate_parser.add_argument("session_id", help="Session id returned by the start command.")
    generate_parser.add_argument("--force", action="store_true", help="Regenerate if the session already has Markdown.")
    generate_parser.set_defaults(func=generate_session)

    export_parser = subparsers.add_parser("export", help="Write generated Markdown to the outputs directory.")
    export_parser.add_argument("session_id", help="Session id returned by the start command.")
    export_parser.add_argument("--output", type=Path, help="Optional output Markdown path.")
    export_parser.set_defaults(func=export_session)

    return parser


def add_answer_flag(parser: argparse.ArgumentParser, help_text: str) -> None:
    """Add repeatable answer flags to a subcommand parser."""
    parser.add_argument(
        "--answer",
        action="append",
        default=[],
        metavar="PHASE.NUMBER=TEXT",
        help=f"{help_text} Can be repeated. If PHASE is omitted, extract is used.",
    )


def start_session(args: argparse.Namespace) -> int:
    """Create a new session file and print the first unanswered questions."""
    ensure_app_dirs(args.data_dir)
    session_id = args.session_id or new_session_id()
    path = session_path(session_id, args.data_dir)
    if path.exists():
        raise SystemExit(f"Session already exists: {session_id}")

    session = {
        "schema_version": SESSION_SCHEMA_VERSION,
        "session_id": session_id,
        "created_at": utc_now(),
        "updated_at": utc_now(),
        "prompt_path": str(prompt_path()),
        "answers": {phase: {} for phase in PHASE_QUESTIONS},
        "generated_markdown": None,
    }
    apply_answers(session, args.answer)
    save_session(session, args.data_dir)

    print(f"Started session: {session_id}")
    print(f"Session file: {path}")
    print_next_questions(session)
    return 0


def resume_session(args: argparse.Namespace) -> int:
    """Load a session, optionally update answers, and print progress."""
    session = load_session(args.session_id, args.data_dir)
    if args.answer:
        apply_answers(session, args.answer)
        save_session(session, args.data_dir)
        print(f"Updated session: {args.session_id}")
    else:
        print(f"Resumed session: {args.session_id}")

    print_session_summary(session)
    print_next_questions(session)

    if args.show_prompt:
        print("\n--- Bundled Agent Prompt ---\n")
        print(load_offer_agent_prompt())
    return 0


def generate_session(args: argparse.Namespace) -> int:
    """Generate and store a deterministic Markdown draft from session answers."""
    session = load_session(args.session_id, args.data_dir)
    if session.get("generated_markdown") and not args.force:
        print("Session already has generated Markdown. Use --force to regenerate.")
        print(session["generated_markdown"])
        return 0

    generated = render_offer_markdown(session)
    session["generated_markdown"] = generated
    save_session(session, args.data_dir)
    print(generated)
    return 0


def export_session(args: argparse.Namespace) -> int:
    """Export generated Markdown to disk."""
    session = load_session(args.session_id, args.data_dir)
    if not session.get("generated_markdown"):
        session["generated_markdown"] = render_offer_markdown(session)
        save_session(session, args.data_dir)

    destination = args.output or output_path(args.session_id, args.data_dir)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(session["generated_markdown"], encoding="utf-8")
    print(f"Exported: {destination}")
    return 0


def load_session(session_id: str, base_data_dir: Path | None) -> dict[str, Any]:
    """Load a saved session by id."""
    path = session_path(session_id, base_data_dir)
    if not path.exists():
        raise SystemExit(f"Session not found: {session_id}")
    return json.loads(path.read_text(encoding="utf-8"))


def save_session(session: dict[str, Any], base_data_dir: Path | None) -> None:
    """Persist a session as pretty-printed JSON."""
    ensure_app_dirs(base_data_dir)
    session["updated_at"] = utc_now()
    path = session_path(session["session_id"], base_data_dir)
    path.write_text(json.dumps(session, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def apply_answers(session: dict[str, Any], answer_args: list[str]) -> None:
    """Apply repeatable PHASE.NUMBER=TEXT answer flags to a session."""
    for raw_answer in answer_args:
        locator, separator, text = raw_answer.partition("=")
        if not separator or not text.strip():
            raise SystemExit(f"Invalid answer '{raw_answer}'. Expected PHASE.NUMBER=TEXT.")

        phase, dot, number = locator.partition(".")
        if not dot:
            phase = DEFAULT_PHASE
            number = locator
        phase = phase.lower().strip()
        questions = phase_questions(phase)

        try:
            index = int(number)
        except ValueError as exc:
            raise SystemExit(f"Invalid question number in '{raw_answer}'.") from exc
        if index < 1 or index > len(questions):
            raise SystemExit(f"Question number {index} is out of range for phase '{phase}'.")

        session.setdefault("answers", {}).setdefault(phase, {})[str(index)] = text.strip()


def print_session_summary(session: dict[str, Any]) -> None:
    """Print concise answer progress by phase."""
    print(f"Prompt: {session.get('prompt_path', prompt_path())}")
    for phase, questions in PHASE_QUESTIONS.items():
        answered = len(session.get("answers", {}).get(phase, {}))
        print(f"{phase}: {answered}/{len(questions)} answered")


def print_next_questions(session: dict[str, Any], limit: int = 5) -> None:
    """Print the next unanswered questions from the extraction flow."""
    print("\nNext questions:")
    printed = 0
    answers = session.get("answers", {})
    for phase, questions in PHASE_QUESTIONS.items():
        phase_answers = answers.get(phase, {})
        for number, question in enumerate(questions, start=1):
            if str(number) not in phase_answers:
                print(f"  {phase}.{number}. {question}")
                printed += 1
                if printed >= limit:
                    print("\nSave answers with: python offer_agent.py resume SESSION_ID --answer 'extract.1=Your answer'")
                    return
    print("  All questions have saved answers. Run generate next.")


def answer(session: dict[str, Any], phase: str, number: int, fallback: str = "[missing]") -> str:
    """Return one saved answer with a fallback marker."""
    return session.get("answers", {}).get(phase, {}).get(str(number), fallback)


def count_missing_answers(session: dict[str, Any]) -> int:
    """Count unanswered questions across all known phases."""
    total = 0
    answers = session.get("answers", {})
    for phase, questions in PHASE_QUESTIONS.items():
        phase_answers = answers.get(phase, {})
        total += sum(1 for number in range(1, len(questions) + 1) if str(number) not in phase_answers)
    return total


def render_offer_markdown(session: dict[str, Any]) -> str:
    """Render a local draft that follows the prompt's final output format.

    This script deliberately does not call a model. It organizes captured answers
    into a first draft and marks missing inputs so the user can keep extracting
    before pasting the prompt/session into a live LLM if desired.
    """
    skill = answer(session, "extract", 1)
    proof = answer(session, "extract", 2)
    audience = answer(session, "extract", 3)
    struggle = answer(session, "extract", 4)
    desired = answer(session, "extract", 5)
    quick_win = answer(session, "extract", 6)
    old_way = answer(session, "extract", 7)
    difference = answer(session, "extract", 8)
    emotional_value = answer(session, "extract", 9)
    process_steps = answer(session, "mechanism", 1)
    mechanism_difference = answer(session, "mechanism", 2, difference)
    fastest_win = answer(session, "mechanism", 3, quick_win)
    risk_removal = answer(session, "mechanism", 4)
    metaphor = answer(session, "mechanism", 5, "Transformation Stack Method")

    missing_count = count_missing_answers(session)
    assumptions = "Yes" if missing_count else "No"

    return f"""# Transformational Offer

---

## 1. Raw Extraction Summary
- Skill / asset: {skill}
- Audience: {audience}
- Current struggle: {struggle}
- Desired transformation: {desired}
- Quick win: {quick_win}
- Old way that failed: {old_way}
- Unique difference: {difference}

## 2. Strategic Reframe
- Surface product: {skill}
- Deeper buyer desire: {desired}
- Emotional value: {emotional_value}
- Identity shift: from struggling with {struggle} to feeling capable of {desired}
- Reframed offer meaning: {quick_win} without relying on {old_way}

## 3. Distinct Mechanism
- Mechanism name: {metaphor}
- Signature promise: Help {audience} get {quick_win} on the way to {desired}
- Why this mechanism is different: {mechanism_difference}
- Step 1: Clarify the audience struggle and desired transformation.
- Step 2: Apply the saved process: {process_steps}
- Step 3: Create the fastest visible win: {fastest_win}
- Step 4: Remove confusion or risk: {risk_removal}
- Step 5: Package proof and next-step support: {proof}

## 4. Offer Stack
1. Core transformation: {desired}
2. Vehicle: {skill}
3. Speed: {quick_win}
4. Simplicity: replace {old_way} with {metaphor}
5. Support: guided implementation, feedback, templates, or examples to make progress safer
6. Proof: {proof}
7. Scarcity: add a real limit such as seats, cohort timing, review bandwidth, or a deadline

## 5. Launch Angle
- Big idea: {audience} can achieve {desired} through {metaphor}.
- Enemy / old way: {old_way}
- New opportunity: {difference}
- Belief shift required: the buyer must believe {quick_win} is possible for them now.
- Main hook: Stop {old_way}; start building {desired} with {metaphor}.

## 6. PLC Sequence
### PLC1 — Opportunity
Reveal why {old_way} is no longer the best path and introduce {metaphor} as the new opportunity.

### PLC2 — Transformation
Show the before-to-after journey from {struggle} to {desired}, including the quick win: {quick_win}.

### PLC3 — Ownership
Address objections, show the implementation path, and explain how {risk_removal} makes the method safer to try.

### PLC4 — Enrollment
Invite {audience} into the offer, summarize the stack, state who it is for, who it is not for, and add real scarcity.

## 7. Sales Message
- One-liner: I help {audience} go from {struggle} to {desired} using {metaphor}.
- Headline: Get {quick_win} Without {old_way}
- Subheadline: A simpler path for {audience} who want {desired} with more {emotional_value}.
- CTA: Start the {metaphor}.

## 8. Iteration Questions
- {answer(session, "iteration", 1, "What objection appears most often from your audience?")}
- {answer(session, "iteration", 5, "What proof can we add before the next launch?")}
- {answer(session, "iteration", 7, "What should be renamed to make the mechanism more memorable?")}

---

Draft assumptions used: {assumptions}. Missing saved answers: {missing_count}.
"""


def main(argv: list[str] | None = None) -> int:
    """Run the CLI.

    With no subcommand, create a new session so `python offer_agent.py` is a
    useful first-run command rather than only printing help.
    """
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        args.func = start_session
        args.session_id = None
        args.answer = []
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
