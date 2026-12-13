from backend.app.contracts import ModuleName
from backend.app.modules.base import StubAnalysisModule


class ContextualModule(StubAnalysisModule):
    name = ModuleName.CONTEXTUAL
    requires_text = True
