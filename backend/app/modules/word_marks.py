from backend.app.contracts import ModuleName
from backend.app.modules.base import StubAnalysisModule


class WordMarksModule(StubAnalysisModule):
    name = ModuleName.WORD_MARKS
    requires_text = True
