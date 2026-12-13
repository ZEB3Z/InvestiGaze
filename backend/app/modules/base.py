from abc import ABC, abstractmethod

from backend.app.contracts import (
    ModuleName,
    ModuleResult,
    ModuleStatus,
    SanitizedInput,
)


class StubAnalysisModule(ABC):
    version = "0.1.0"
    is_stub = True
    warning = "SIMULATED: analysis module is a foundation stub; no model has run."

    @property
    @abstractmethod
    def name(self) -> ModuleName: ...

    def skip_reason(self, item: SanitizedInput) -> str | None:
        if self.requires_text and not item.text:
            return "No text is available for this module."
        if self.requires_image and item.image_bytes is None:
            return "No image is available for this module."
        if self.requires_source and not item.source_url:
            return "No source URL is available for retrieval."
        return None

    requires_text = False
    requires_image = False
    requires_source = False

    def run(self, item: SanitizedInput) -> ModuleResult:
        del item
        return ModuleResult(
            module=self.name,
            status=ModuleStatus.SKIPPED,
            version=self.version,
            is_stub=True,
            warnings=(self.warning,),
            detail="Not implemented; no score was generated.",
        )
