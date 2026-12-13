from backend.app.contracts import ModuleName
from backend.app.modules.base import StubAnalysisModule


class AttributionModule(StubAnalysisModule):
    name = ModuleName.ATTRIBUTION
    requires_text = True
