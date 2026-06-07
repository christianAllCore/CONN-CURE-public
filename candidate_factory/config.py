from dataclasses import dataclass
import os

@dataclass(frozen=True)
class CandidateFactoryConfig:
    apa_window_moderate_log2: float = float(os.getenv("CONN_CURE_APA_WINDOW_MODERATE", "0.5"))
    apa_window_strong_log2: float = float(os.getenv("CONN_CURE_APA_WINDOW_STRONG", "1.0"))
    max_report_cell_chars: int = int(os.getenv("CONN_CURE_REPORT_CELL_CHARS", "180"))
    checkpoint_ctx_chars: int = int(os.getenv("CONN_CURE_CHECKPOINT_CTX_CHARS", "30000"))
    agent_context_chars: int = int(os.getenv("CONN_CURE_AGENT_CONTEXT_CHARS", "30000"))
    automatic_lab_ready: int = 0
    allow_lab_ready_status: bool = False

CFG = CandidateFactoryConfig()
