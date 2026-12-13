from backend.app.contracts import ModuleName
from backend.app.modules.base import StubAnalysisModule


class RetrievalModule(StubAnalysisModule):
    name = ModuleName.RETRIEVAL
    requires_source = True
