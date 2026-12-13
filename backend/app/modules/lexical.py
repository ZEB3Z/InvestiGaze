from backend.app.contracts import ModuleName
from backend.app.modules.base import StubAnalysisModule


class LexicalModule(StubAnalysisModule):
    name = ModuleName.LEXICAL
    requires_text = True
