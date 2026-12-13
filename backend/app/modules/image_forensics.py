from backend.app.contracts import ModuleName
from backend.app.modules.base import StubAnalysisModule


class ImageForensicsModule(StubAnalysisModule):
    name = ModuleName.IMAGE_FORENSICS
    requires_image = True
