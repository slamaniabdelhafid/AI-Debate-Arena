from dataclasses import dataclass, field
from typing import Literal

Role = Literal["pro", "con", "judge"]

@dataclass
class Turn:
    role: Role
    content: str
    round_num: int

@dataclass
class DebateState:
    topic: str
    side_a: str = "Side A"
    side_b: str = "Side B"
    turns: list = field(default_factory=list)
    round_count: int = 3
    current_round: int = 0
    verdict: str | None = None

    def transcript(self) -> str:
        lines = [f"Debate topic: {self.topic}\n"]
        for t in self.turns:
            label = self.side_a if t.role == "pro" else self.side_b
            lines.append(f"[Round {t.round_num} — {label}]\n{t.content}\n")
        return "\n".join(lines)

    def to_dict(self):
        return {
            "topic": self.topic,
            "side_a": self.side_a,
            "side_b": self.side_b,
            "round_count": self.round_count,
            "current_round": self.current_round,
            "verdict": self.verdict,
            "turns": [
                {"role": t.role, "content": t.content, "round_num": t.round_num}
                for t in self.turns
            ]
        }
