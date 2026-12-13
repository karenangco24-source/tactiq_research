from enum import Enum
from typing import List, Optional
from pydantic import BaseModel


class CellStatus(str, Enum):
    CORRECT = "correct"        # green: passed both checks
    SUSPICIOUS = "suspicious"  # red: failed a check, needs checking


class Position(BaseModel):
    x: int
    y: int
    width: int
    height: int


class Cell(BaseModel):
    cell_id: int
    line_index: int
    position: Position
    dots: List[int]
    braille: str
    status: CellStatus
    confidence: float
    failed_checks: List[str] = []   # "clarity" and/or "word"
    note: str = ""


class Segment(BaseModel):
    text: str
    flag: str = "ok"                # "ok" or "suspicious"


class TraceItem(BaseModel):
    line: int
    word_index: int
    cell_ids: List[int]
    braille: str
    text: str
    confidence: float
    flag: str
    steps: List[str]


class WordSuggestion(BaseModel):
    line_index: int
    word_index: int
    original: str
    options: List[str]              # possible words
    cell_ids: List[int]             # red cells in this word


class ProcessResponse(BaseModel):
    success: bool
    input_kind: str = "image"
    translated_text: str
    segments: List[Segment] = []
    total_cells: int
    green_cells: int
    red_cells: int
    processing_time: float
    cells: List[Cell] = []
    trace: List[TraceItem] = []
    suggestions: List[WordSuggestion] = []
    annotated_image: Optional[str] = None
    summary: str
    translator: str = ""
    warnings: List[str] = []


class HistoryItem(BaseModel):
    id: int
    filename: str
    created_at: str
    preview: str
    total_cells: int
    red_cells: int