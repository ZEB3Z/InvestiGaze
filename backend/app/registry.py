from backend.app.contracts import AnalysisModule, ModuleName
from backend.app.modules.attribution import AttributionModule
from backend.app.modules.consistency import ConsistencyModule
from backend.app.modules.contextual import ContextualModule
from backend.app.modules.image_forensics import ImageForensicsModule
from backend.app.modules.lexical import LexicalModule
from backend.app.modules.retrieval import RetrievalModule
from backend.app.modules.stylometry import StylometryModule
from backend.app.modules.word_marks import WordMarksModule


class ModuleRegistry:
    def __init__(self, modules: tuple[AnalysisModule, ...] | None = None) -> None:
        selected = modules or (
            LexicalModule(),
            StylometryModule(),
            ContextualModule(),
            WordMarksModule(),
            AttributionModule(),
            ImageForensicsModule(),
            ConsistencyModule(),
            RetrievalModule(),
        )
        names = [module.name for module in selected]
        if len(names) != len(set(names)):
            raise ValueError("Module registry cannot contain duplicate module names")
        self._modules = tuple(selected)

    def all(self) -> tuple[AnalysisModule, ...]:
        return self._modules

    def by_name(self, name: ModuleName) -> AnalysisModule:
        for module in self._modules:
            if module.name == name:
                return module
        raise KeyError(name)

    def stub_names(self) -> tuple[str, ...]:
        return tuple(f"module.{module.name.value}" for module in self._modules if module.is_stub)
