import ast

from analyzer.parser import PythonParser
from analyzer.structure import StructuralAnalyzer
from analyzer.data_flow import DataFlowAnalyzer
from analyzer.points_to import PointsToAnalyzer
from analyzer.control_flow import ControlFlowAnalyzer
from analyzer.complexity import ComplexityAnalyzer
from analyzer.cfg import ControlFlowGraphAnalyzer
from analyzer.interprocedural import InterproceduralAnalyzer
from analyzer.quality import QualityAnalyzer
from analyzer.object_mutation import ObjectMutationAnalyzer
from analyzer.advanced_data_flow import AdvancedDataFlowAnalyzer
from analyzer.cfg_data_flow import CFGDataFlowAnalyzer
from analyzer.program_slicing import ProgramSlicingAnalyzer
from analyzer.control_dependencies import ControlDependencyAnalyzer

from engine.result_builder import AnalysisResultBuilder


class AnalysisEngine:

    def __init__(self, source_code):

        self.source_code = source_code

        self.tree = None

        self.results = {}

        self.execution_order = []

        self.program_slicing_analyzer = None

    # --------------------------------------------------
    # PARSING
    # --------------------------------------------------

    def parse_source(self):

        parser = PythonParser(self.source_code)

        self.tree = parser.parse()

        if self.tree is None:
            raise SyntaxError("Python source code could not be parsed.")

        self.execution_order.append("parser")

        return self.tree

    # --------------------------------------------------
    # RUN ANALYSIS PIPELINE
    # --------------------------------------------------

    def run(self):

        self.results = {}
        self.execution_order = []

        tree = self.parse_source()

        # 1. Structural Analysis
        self.results["structure"] = StructuralAnalyzer().analyze(tree)
        self.execution_order.append("structure")

        # 2. Basic Data Flow
        self.results["data_flow"] = DataFlowAnalyzer().analyze(tree)
        self.execution_order.append("data_flow")

        # 3. Points-to Analysis
        self.results["points_to"] = PointsToAnalyzer(
            tree,
            self.results["data_flow"]
        ).analyze()
        self.execution_order.append("points_to")

        # 4. Object Mutation Analysis
        self.results["object_mutations"] = ObjectMutationAnalyzer(
            tree,
            self.results["points_to"]
        ).analyze()
        self.execution_order.append("object_mutations")

        # 5. Advanced Data Flow
        self.results["advanced_data_flow"] = AdvancedDataFlowAnalyzer(
            tree,
            self.results["data_flow"],
            self.results["points_to"],
            self.results["object_mutations"]
        ).analyze()
        self.execution_order.append("advanced_data_flow")

        # 6. Interprocedural Analysis
        self.results["interprocedural"] = InterproceduralAnalyzer(
            self.results["data_flow"]
        ).analyze()
        self.execution_order.append("interprocedural")

        # 7. Control Flow Analysis
        self.results["control_flow"] = ControlFlowAnalyzer().analyze(tree)
        self.execution_order.append("control_flow")

        # 8. Complexity Analysis
        self.results["complexity"] = ComplexityAnalyzer().analyze(tree)
        self.execution_order.append("complexity")

        # 9. Control Flow Graph
        self.results["cfg"] = ControlFlowGraphAnalyzer().analyze(tree)
        self.execution_order.append("cfg")

        # 10. CFG-based Data Flow
        self.results["cfg_data_flow"] = CFGDataFlowAnalyzer(
            self.results["cfg"]
        ).analyze()
        self.execution_order.append("cfg_data_flow")

        # 11. Control Dependency Analysis
        self.results["control_dependencies"] = ControlDependencyAnalyzer(
            tree
        ).analyze()
        self.execution_order.append("control_dependencies")

        # 12. Program Slicing

        self.program_slicing_analyzer = ProgramSlicingAnalyzer(
          tree,
        self.results["cfg_data_flow"],
        self.results["object_mutations"],
        self.results["points_to"],
        self.results["control_dependencies"]
    )

        self.results["program_slicing"] = (
        self.program_slicing_analyzer.analyze()
        )
        self.execution_order.append("program_slicing")

        # 13. Code Quality
        self.results["quality"] = QualityAnalyzer(
            self.source_code
        ).analyze()
        self.execution_order.append("quality")

        # Build unified result
        builder = AnalysisResultBuilder(
            source_code=self.source_code,
            tree=tree,
            results=self.results,
            execution_order=self.execution_order
        )

        return builder.build()
