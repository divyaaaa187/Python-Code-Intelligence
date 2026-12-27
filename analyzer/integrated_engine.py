import ast
from datetime import datetime, timezone

from analyzer.parser import PythonParser
from analyzer.structure import StructuralAnalyzer
from analyzer.data_flow import DataFlowAnalyzer
from analyzer.points_to import PointsToAnalyzer
from analyzer.object_mutation import ObjectMutationAnalyzer
from analyzer.advanced_data_flow import AdvancedDataFlowAnalyzer
from analyzer.interprocedural import InterproceduralAnalyzer
from analyzer.control_flow import ControlFlowAnalyzer
from analyzer.complexity import ComplexityAnalyzer
from analyzer.cfg import ControlFlowGraphAnalyzer
from analyzer.cfg_data_flow import CFGDataFlowAnalyzer
from analyzer.control_dependencies import ControlDependencyAnalyzer
from analyzer.program_slicing import ProgramSlicingAnalyzer
from analyzer.quality import QualityAnalyzer


class IntegratedAnalysisEngine:

    def __init__(self):
        self.results = {}
        self.tree = None
        self.source_code = None

    # --------------------------------------------------
    # MAIN ANALYSIS PIPELINE
    # --------------------------------------------------

    def analyze(self, source_code):

        self.source_code = source_code
        self.results = {}

        start_time = datetime.now(timezone.utc)

        # --------------------------------------------------
        # 1. PARSING
        # --------------------------------------------------

        parser = PythonParser(source_code)
        self.tree = parser.parse()

        if self.tree is None:
            return {
                "analysis_status": "failed",
                "error": "Python parsing failed.",
                "analyzers_executed": 0
            }

        self.results["source"] = {
            "code": source_code,
            "lines": len(source_code.splitlines())
        }

        # --------------------------------------------------
        # 2. STRUCTURAL ANALYSIS
        # --------------------------------------------------

        self.results["structure"] = (
            StructuralAnalyzer().analyze(self.tree)
        )

        # --------------------------------------------------
        # 3. DATA FLOW ANALYSIS
        # --------------------------------------------------

        data_flow_results = DataFlowAnalyzer().analyze(
            self.tree
        )

        self.results["data_flow"] = data_flow_results

        # --------------------------------------------------
        # 4. POINTS-TO ANALYSIS
        # --------------------------------------------------

        points_to_results = PointsToAnalyzer(
            self.tree,
            data_flow_results
        ).analyze()

        self.results["points_to"] = points_to_results

        # --------------------------------------------------
        # 5. OBJECT MUTATION ANALYSIS
        # --------------------------------------------------

        object_mutation_results = ObjectMutationAnalyzer(
            self.tree,
            points_to_results
        ).analyze()

        self.results["object_mutations"] = object_mutation_results

        # --------------------------------------------------
        # 6. ADVANCED DATA FLOW ANALYSIS
        # --------------------------------------------------

        advanced_data_flow_results = AdvancedDataFlowAnalyzer(
            self.tree,
            data_flow_results,
            points_to_results,
            object_mutation_results
        ).analyze()

        self.results["advanced_data_flow"] = (
            advanced_data_flow_results
        )

        # --------------------------------------------------
        # 7. INTERPROCEDURAL ANALYSIS
        # --------------------------------------------------

        interprocedural_results = InterproceduralAnalyzer(
            data_flow_results
        ).analyze()

        self.results["interprocedural"] = (
            interprocedural_results
        )

        # --------------------------------------------------
        # 8. CONTROL FLOW ANALYSIS
        # --------------------------------------------------

        self.results["control_flow"] = (
            ControlFlowAnalyzer().analyze(self.tree)
        )

        # --------------------------------------------------
        # 9. COMPLEXITY ANALYSIS
        # --------------------------------------------------

        self.results["complexity"] = (
            ComplexityAnalyzer().analyze(self.tree)
        )

        # --------------------------------------------------
        # 10. CONTROL FLOW GRAPH
        # --------------------------------------------------

        cfg_results = ControlFlowGraphAnalyzer().analyze(
            self.tree
        )

        self.results["cfg"] = cfg_results

        # --------------------------------------------------
        # 11. CFG-BASED DATA FLOW ANALYSIS
        # --------------------------------------------------

        cfg_data_flow_results = CFGDataFlowAnalyzer(
            cfg_results
        ).analyze()

        self.results["cfg_data_flow"] = (
            cfg_data_flow_results
        )

        # --------------------------------------------------
        # 12. CONTROL DEPENDENCY ANALYSIS
        # --------------------------------------------------

        control_dependency_results = ControlDependencyAnalyzer(
            self.tree
        ).analyze()

        self.results["control_dependencies"] = (
            control_dependency_results
        )

        # --------------------------------------------------
        # 13. PROGRAM SLICING
        # --------------------------------------------------

        self.program_slicing_analyzer = ProgramSlicingAnalyzer(
           self.tree,
           cfg_data_flow_results,
           object_mutation_results,
           points_to_results,
           control_dependency_results
        )

        program_slicing_results = (
           self.program_slicing_analyzer.analyze()
        )

        self.results["program_slicing"] = program_slicing_results

        # --------------------------------------------------
        # 14. CODE QUALITY ANALYSIS
        # --------------------------------------------------

        self.results["quality"] = QualityAnalyzer(
            source_code
        ).analyze()

        # --------------------------------------------------
        # ANALYSIS METADATA
        # --------------------------------------------------

        end_time = datetime.now(timezone.utc)

        self.results["metadata"] = {
            "analysis_status": "completed",
            "analyzers_executed": 14,
            "execution_order": [
                "parser",
                "structure",
                "data_flow",
                "points_to",
                "object_mutations",
                "advanced_data_flow",
                "interprocedural",
                "control_flow",
                "complexity",
                "cfg",
                "cfg_data_flow",
                "control_dependencies",
                "program_slicing",
                "quality"
            ],
            "started_at": start_time.isoformat(),
            "completed_at": end_time.isoformat(),
            "duration_seconds": (
                end_time - start_time
            ).total_seconds()
        }

        return self.results

    # --------------------------------------------------
    # ANALYSIS RESULT ACCESS
    # --------------------------------------------------

    def get_result(self, analyzer_name):

        if analyzer_name not in self.results:
            raise KeyError(
                f"No analysis result found for '{analyzer_name}'."
            )

        return self.results[analyzer_name]

    # --------------------------------------------------
    # COMPLETE ANALYSIS SUMMARY
    # --------------------------------------------------

    def get_summary(self):

        if not self.results:
            return {
                "analysis_status": "not_started"
            }

        metadata = self.results.get("metadata", {})

        points_to = self.results.get("points_to", {})
        mutations = self.results.get("object_mutations", {})
        slicing = self.results.get("program_slicing", {})

        return {
            "analysis_status": metadata.get(
                "analysis_status", "incomplete"
            ),
            "analyzers_executed": metadata.get(
                "analyzers_executed", 0
            ),
            "total_objects": len(
                points_to.get("objects", [])
            ),
            "total_mutations": mutations.get(
                "total_mutations", 0
            ),
            "slice_nodes": slicing.get(
                "dependency_graph", {}
            ).get("total_nodes", 0),
            "duration_seconds": metadata.get(
                "duration_seconds", 0
            )
        }