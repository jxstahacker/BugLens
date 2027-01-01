from dataclasses import asdict, dataclass

@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    rule: str
    severity: str
    message: str
    suggestion: str

    def to_dict(self):
        return asdict(self)
