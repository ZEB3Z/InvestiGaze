from backend.app.contracts import ModuleName
from backend.app.modules.base import StubAnalysisModule


class StylometryModule(StubAnalysisModule):
    name = ModuleName.STYLOMETRY
    requires_text = True
