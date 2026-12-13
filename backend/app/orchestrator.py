from dataclasses import dataclass
from time import perf_counter

from backend.app.contracts import ModuleResult, ModuleStatus, SanitizedInput
from backend.app.modules.fusion import Fuser, FusionOutput, MeanStubFuser
from backend.app.registry import ModuleRegistry


@dataclass(frozen=True)
class OrchestrationOutput:
    modules: tuple[ModuleResult, ...]
    fusion: FusionOutput
    is_simulated: bool
    warnings: tuple[str, ...]


class Orchestrator:
    def __init__(self, registry: ModuleRegistry | None = None, fuser: Fuser | None = None) -> None:
        self.registry = registry or ModuleRegistry()
        self.fuser = fuser or MeanStubFuser()

    def run(self, item: SanitizedInput) -> OrchestrationOutput:
        results: list[ModuleResult] = []
        warnings: list[str] = []
        for module in self.registry.all():
            start = perf_counter()
            try:
                reason = module.skip_reason(item)
                if reason is not None:
                    result = ModuleResult(
                        module=module.name,
                        status=ModuleStatus.SKIPPED,
                        version=module.version,
                        is_stub=module.is_stub,
                        detail=reason,
                        warnings=("SIMULATED: module is registered but did not run.",)
                        if module.is_stub else (),
                    )
                else:
                    result = module.run(item)
                elapsed_ms = (perf_counter() - start) * 1000
                result = result.model_copy(update={"latency_ms": elapsed_ms})
            except Exception as exc:  # One failed module must not fail the request.
                elapsed_ms = (perf_counter() - start) * 1000
                result = ModuleResult(
                    module=module.name,
                    status=ModuleStatus.ERROR,
                    version=module.version,
                    is_stub=module.is_stub,
                    latency_ms=elapsed_ms,
                    detail=type(exc).__name__,
                    warnings=("Module failed; input content was not recorded.",),
                )
            results.append(result)
            warnings.extend(result.warnings)

        module_tuple = tuple(results)
        fusion = self.fuser.fuse(module_tuple)
        is_simulated = self.fuser.is_stub or any(
            result.is_stub and result.status == ModuleStatus.OK for result in module_tuple
        )
        if self.fuser.is_stub:
            warnings.append("SIMULATED: fusion is using the uncalibrated mean placeholder.")
        return OrchestrationOutput(
            modules=module_tuple,
            fusion=fusion,
            is_simulated=is_simulated,
            warnings=tuple(dict.fromkeys(warnings)),
        )
