"""Selección, reloj y diagnóstico de los intentos."""

from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import dataclass, field
import json
from pathlib import Path
import random
import sqlite3
import time

from .catalog import AREAS, DATABASE, TOPICS
from .paths import profile_dir


FULL = "Simulacro completo"
SHORT = "Práctica por área"
LETTERS = "ABC"
PREFERENCES = {"timed": True, "hide_clock": False, "theme": "Claro", "size": 100, "brightness": 100}
TOPIC_NAMES = {code: name for code, _, name, _, _ in TOPICS}

EXAM_BLOCKS = (
    ("Sesión 1 · Disciplinar I", 92, 270),
    ("Sesión 2 · Disciplinar II", 51, 150),
    ("Sesión 2 · Lenguaje y Comunicación", 60, 120),
)


@dataclass(frozen=True)
class Question:
    id: str
    topic: str
    area: str
    skill: str
    format: str
    stem: str
    options: tuple[str, str, str]
    explanation: str
    source: str
    url: str
    passage: str | None
    passage_title: str | None
    passage_body: str | None


class Bank:
    def __init__(self, path=DATABASE):
        self.questions = {}
        self.topics = defaultdict(list)
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            for row in db.execute("""
                SELECT q.id, q.topic_code, t.area_code, q.skill, q.format, q.stem, q.answer, q.distractor_one,
                       q.distractor_two, q.explanation, s.title, s.url, p.id, p.title, p.body
                FROM question q JOIN source s ON s.code = q.source_code JOIN topic t ON t.code = q.topic_code
                LEFT JOIN passage p ON p.id = q.passage_id ORDER BY q.id
            """):
                question = Question(*row[:6], tuple(row[6:9]), *row[9:])
                self.questions[question.id] = question
                self.topics[question.topic].append(question)

    def select(self, topic, count, rng):
        questions = self.topics[topic]
        if not questions:
            raise ValueError(f"No hay reactivos para {topic}.")
        if questions[0].passage:
            groups = defaultdict(list)
            for question in questions:
                groups[question.passage].append(question)
            # Los cupos de lectura son múltiplos de tres. Mantiene cada texto con su grupo.
            chosen = rng.sample(list(groups.values()), count // 3)
            rank = {"Identificación": 0, "Interpretación": 1, "Evaluación": 2}
            selection = [q for group in chosen for q in sorted(group, key=lambda q: rank[q.skill])]
        else:
            by_skill = defaultdict(list)
            for question in questions:
                by_skill[question.skill.casefold()].append(question)
            groups = list(by_skill.values())
            for group in groups:
                rng.shuffle(group)
            selection = []
            while groups and len(selection) < count:
                rng.shuffle(groups)
                for group in groups:
                    selection.append(group.pop())
                    if len(selection) == count:
                        break
                groups = [group for group in groups if group]
        if len(selection) != count:
            raise ValueError(f"El banco no cubre el cupo del tema {topic}.")
        return selection

    def new_exam(self, timed, rng=None):
        rng = rng or random.Random()
        first, second, transversal = [], [], []
        # Redondeo por restos mayores para cubrir 92 reactivos y repartir cada subárea entre ambos bloques.
        quotas = {code: quota for code, area, _, quota, _ in TOPICS if area in "1234"}
        first_quotas = {code: quota * 92 // 143 for code, quota in quotas.items()}
        remaining = 92 - sum(first_quotas.values())
        highest = sorted(quotas, key=lambda code: -(quotas[code] * 92 % 143))
        for code in highest[:remaining]:
            first_quotas[code] += 1
        for code, area, _, quota, _ in TOPICS:
            selection = self.select(code, quota, rng)
            if area in ("L", "R"):
                transversal.extend(selection)
            else:
                first.extend(selection[:first_quotas[code]])
                second.extend(selection[first_quotas[code]:])
        rng.shuffle(first)
        rng.shuffle(second)
        timings = [(label, minutes * 60 if timed else None) for label, _, minutes in EXAM_BLOCKS]
        return Attempt.create(FULL, (first, second, transversal), timings, rng)

    def new_practice(self, area=None, topic=None, rng=None):
        rng = rng or random.Random()
        if topic:
            title = TOPIC_NAMES[topic]
            selection = self.select(topic, min(12, len(self.topics[topic])), rng)
        else:
            title = AREAS.get(area, "Todas las áreas")
            selection = []
            for code, group, _, _, _ in TOPICS:
                if area is None or group == area:
                    count = 3 if group == "L" or area else 1
                    selection.extend(self.select(code, count, rng))
            # En práctica mixta conserva las ternas de lectura al agrupar por bloque.
            if area not in (None, "L"):
                rng.shuffle(selection)
        return Attempt.create(SHORT, (selection,), [(title, None)], rng)


@dataclass
class Attempt:
    mode: str
    blocks: list
    items: list
    created: int = field(default_factory=lambda: int(time.time()))
    state: str = "ready"
    block: int = 0
    position: int = 0
    answers: dict = field(default_factory=dict)
    marked: list = field(default_factory=list)
    revealed: list = field(default_factory=list)
    deadline: float | None = None
    frozen: float | None = None
    ended: int | None = None

    @classmethod
    def create(cls, mode, selections, timings, rng):
        items = []
        blocks = []
        for selection, (label, seconds) in zip(selections, timings, strict=True):
            start = len(items)
            for question in selection:
                order = list(range(3))
                rng.shuffle(order)
                items.append((question.id, order))
            blocks.append({"label": label, "start": start, "end": len(items), "seconds": seconds})
        return cls(mode, blocks, items)

    @property
    def current(self):
        return self.blocks[self.block]

    @property
    def pausable(self):
        return self.current["seconds"] is not None

    def remaining(self, now=None):
        now = time.time() if now is None else now
        if self.deadline is not None:
            return max(0, self.deadline - now)
        return self.frozen

    def start_block(self, now=None):
        if self.state not in ("ready", "break"):
            return False
        if self.state == "break":
            self.block += 1
        now = time.time() if now is None else now
        self.position = self.current["start"]
        duration = self.current["seconds"]
        self.deadline = now + duration if duration is not None else None
        self.state = "running"
        return True

    def pause(self, now=None):
        if not self.pausable or not self.can_answer(now):
            return False
        self.frozen = self.remaining(now)
        self.deadline = None
        self.state = "paused"
        return True

    def resume(self, now=None):
        if self.state != "paused":
            return False
        now = time.time() if now is None else now
        self.deadline = now + self.frozen if self.frozen is not None else None
        self.frozen = None
        self.state = "running"
        return True

    def can_answer(self, now=None):
        remaining = self.remaining(now)
        return self.state == "running" and (remaining is None or remaining > 0)

    def select(self, displayed, now=None):
        if not self.can_answer(now) or self.question_id in self.revealed:
            return False
        if displayed not in (0, 1, 2):
            return False
        self.answers[self.question_id] = displayed
        return True

    def skip(self, now=None):
        if not self.can_answer(now) or self.question_id in self.revealed:
            return False
        self.answers.pop(self.question_id, None)
        return True

    @property
    def question_id(self):
        return self.items[self.position][0]

    def go(self, position, now=None):
        if not self.can_answer(now) or not self.current["start"] <= position < self.current["end"]:
            return False
        self.position = position
        return True

    def toggle_mark(self, now=None):
        if not self.can_answer(now):
            return False
        if self.question_id in self.marked:
            self.marked.remove(self.question_id)
        else:
            self.marked.append(self.question_id)
        return True

    def check(self, now=None):
        if not self.can_answer(now) or self.mode != SHORT or self.question_id not in self.answers:
            return False
        if self.question_id not in self.revealed:
            self.revealed.append(self.question_id)
        return True

    def close_block(self, now=None):
        if self.state != "running":
            return False
        self.deadline = self.frozen = None
        if self.block + 1 < len(self.blocks):
            self.state = "break"
        else:
            self.state = "done"
            self.ended = int(time.time() if now is None else now)
        return True

    def status(self, position):
        question_id, order = self.items[position]
        choice = self.answers.get(question_id)
        if choice is None:
            return "Omitida"
        return "Correcta" if order[choice] == 0 else "Errónea"

    def report(self, bank):
        total, by_area, by_topic = Counter(), defaultdict(Counter), defaultdict(Counter)
        for position, (question_id, _) in enumerate(self.items):
            result = self.status(position)
            question = bank.questions[question_id]
            total[result] += 1
            by_area[question.area][result] += 1
            by_topic[question.topic][result] += 1
        return total, by_area, by_topic


class Profile:
    def __init__(self, path=None):
        self.path = path or profile_dir() / "perfil.json"
        self.preferences = dict(PREFERENCES)
        self.active = None
        self.history = []
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return
        except (ValueError, OSError):
            return
        self.preferences.update({k: v for k, v in data.get("preferences", {}).items() if k in PREFERENCES})
        if data.get("active"):
            self.active = Attempt(**data["active"])
        self.history = [Attempt(**entry) for entry in data.get("history", [])]

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps({
            "preferences": self.preferences,
            "active": vars(self.active) if self.active else None,
            "history": [vars(attempt) for attempt in self.history],
        }, ensure_ascii=False), encoding="utf-8")
        temporary.replace(self.path)

    def finish(self):
        attempt = self.active
        if attempt is not None and attempt.state == "done":
            self.history = [attempt, *self.history[:19]]
            self.active = None
            self.save()
        return attempt
