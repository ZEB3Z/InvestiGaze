from backend.app.contracts import ModuleName
from backend.app.modules.base import StubAnalysisModule


class ConsistencyModule(StubAnalysisModule):
    name = ModuleName.CONSISTENCY
    requires_image = True
